"""Stage 4: how delays spread between airports.

1. Airport-hour panel of average departure delay, minus the national average for
   that hour, so nationwide effects (time of day, big weather days) are removed.
2. For airport pairs among the 40 busiest airports, correlate the origin's excess
   delay at hour t with the destination's excess delay at hour t+2. Pairs with a
   direct route are compared with pairs without one.
3. Share of each airport's delay minutes coded as late-arriving aircraft.
Results show association, not proven cause.
"""
import os

from pyspark.sql import functions as F

from common import OUT, PARQUET, spark

LAG = 2
s = spark("delay-spread")
f = s.read.parquet(os.path.join(PARQUET, "flights")).filter("CANCELLED = 0 AND DIVERTED = 0")
edges = s.read.parquet(os.path.join(PARQUET, "edges"))

top = [r.ORIGIN for r in f.groupBy("ORIGIN").count().orderBy(F.desc("count")).limit(40).collect()]
panel = (f.filter(F.col("ORIGIN").isin(top)).groupBy("ORIGIN", "DEP_TS")
         .agg(F.avg("DEPARTURE_DELAY").alias("d"), F.count("*").alias("n")).filter("n >= 3"))
national = panel.groupBy("DEP_TS").agg(F.avg("d").alias("nat"))
panel = panel.join(national, "DEP_TS").withColumn("x", F.col("d") - F.col("nat")).select("ORIGIN", "DEP_TS", "x").cache()

a = panel.select(F.col("ORIGIN").alias("o"), F.col("DEP_TS").alias("t"), F.col("x").alias("xo"))
b = panel.select(F.col("ORIGIN").alias("dd"), (F.col("DEP_TS") - F.expr(f"INTERVAL {LAG} HOURS")).alias("t"),
                 F.col("x").alias("xd"))
pairs = (a.join(b, "t").filter("o != dd").groupBy("o", "dd")
         .agg(F.corr("xo", "xd").alias("corr"), F.count("*").alias("hours")))
direct = edges.select(F.col("src").alias("o"), F.col("dst").alias("dd"), "flights").filter("flights >= 365")
pairs = pairs.join(direct, ["o", "dd"], "left").withColumn("direct", F.col("flights").isNotNull()).toPandas()
pairs.to_csv(os.path.join(OUT, "delay_spread_pairs.csv"), index=False)

summary = pairs.groupby("direct")["corr"].agg(["count", "mean", "median"]).round(4)
hub = (pairs[pairs.direct].groupby("o")["corr"].agg(["mean", "count"]).round(4)
       .sort_values("mean", ascending=False).rename(columns={"mean": "avg_corr_to_destinations", "count": "routes"}))
hub.to_csv(os.path.join(OUT, "delay_spread_by_hub.csv"))

causes = ["AIR_SYSTEM_DELAY", "SECURITY_DELAY", "AIRLINE_DELAY", "LATE_AIRCRAFT_DELAY", "WEATHER_DELAY"]
la = (f.filter(F.col("ORIGIN").isin(top)).filter("DELAYED = 1").groupBy("ORIGIN")
      .agg(*[F.sum(c).alias(c) for c in causes]).toPandas().set_index("ORIGIN"))
share = la.div(la.sum(axis=1), axis=0).round(4).sort_values("LATE_AIRCRAFT_DELAY", ascending=False)
share.to_csv(os.path.join(OUT, "delay_causes_by_airport.csv"))
tot = la.sum()

print(f"top-40 airports, lag {LAG} h: excess-delay correlation, direct route vs no direct route")
print(summary.to_string())
print("\nhubs whose delays track most with their destinations 2 h later:")
print(hub.head(8).to_string())
print("\nshare of delay minutes by cause (top-40 airports, delayed arrivals):")
print((tot / tot.sum()).round(3).to_string())
print("\nhighest late-aircraft share:", share.LATE_AIRCRAFT_DELAY.head(5).to_dict())
