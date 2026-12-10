"""Stage 4b: delay spread along aircraft rotations.

Each aircraft (tail number) is followed from one leg to its next leg on the
same day, when the next leg departs from the airport the previous leg landed at.
This measures how much arrival delay is carried into the next departure.
"""
import os

from pyspark.sql import Window
from pyspark.sql import functions as F

from common import OUT, PARQUET, spark

s = spark("rotation")
f = (s.read.parquet(os.path.join(PARQUET, "flights")).filter("CANCELLED = 0 AND DIVERTED = 0")
     .filter(F.col("TAIL_NUMBER").isNotNull()))
w = Window.partitionBy("TAIL_NUMBER", "FL_DATE").orderBy("SCHEDULED_DEPARTURE")
legs = (f.select("TAIL_NUMBER", "FL_DATE", "SCHEDULED_DEPARTURE", "ORIGIN", "DEST", "DEPARTURE_DELAY", "ARRIVAL_DELAY")
        .withColumn("prev_dest", F.lag("DEST").over(w))
        .withColumn("prev_arr_delay", F.lag("ARRIVAL_DELAY").over(w))
        .filter("prev_dest = ORIGIN AND prev_arr_delay IS NOT NULL").cache())

stats = legs.agg(F.count("*").alias("pairs"), F.corr("prev_arr_delay", "DEPARTURE_DELAY").alias("corr")).first()
cond = (legs.withColumn("in_late", F.col("prev_arr_delay") >= 15).groupBy("in_late")
        .agg(F.count("*").alias("legs"), F.avg((F.col("DEPARTURE_DELAY") >= 15).cast("int")).alias("p_dep_late"),
             F.avg("DEPARTURE_DELAY").alias("avg_dep_delay")).toPandas().round(4))
late = legs.filter("prev_arr_delay >= 15")
carry = late.agg((F.sum(F.least(F.greatest("DEPARTURE_DELAY", F.lit(0)), "prev_arr_delay")) /
                  F.sum("prev_arr_delay")).alias("carried")).first()["carried"]
by_ap = (late.groupBy("ORIGIN").agg(F.count("*").alias("late_inbound_legs"),
         F.avg("prev_arr_delay").alias("avg_inbound_delay"), F.avg("DEPARTURE_DELAY").alias("avg_next_dep_delay"),
         F.avg((F.col("DEPARTURE_DELAY") >= 15).cast("int")).alias("p_next_dep_late"))
         .filter("late_inbound_legs >= 2000").toPandas().round(3)
         .sort_values("p_next_dep_late", ascending=False))
by_ap.to_csv(os.path.join(OUT, "rotation_spread_by_airport.csv"), index=False)
cond.to_csv(os.path.join(OUT, "rotation_conditional.csv"), index=False)

print(f"same-day aircraft connections: {stats.pairs:,}; corr(inbound arrival delay, next departure delay) = {stats.corr:.3f}")
print(cond.to_string(index=False))
print(f"share of inbound delay minutes carried into the next departure (late inbound legs): {carry:.1%}")
print("\nairports most likely to pass a late inbound aircraft on (>=2000 late inbound legs):")
print(by_ap.head(8).to_string(index=False))
print("\nleast likely:")
print(by_ap.tail(5).to_string(index=False))
