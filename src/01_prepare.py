"""Stage 1: clean the raw flights table and save it as Parquet partitioned by month."""
import os
import time

from pyspark.sql import functions as F

from common import PARQUET, spark

t0 = time.time()
s = spark("prepare")
raw = s.read.parquet(os.path.join(PARQUET, "flights_raw.parquet"))

ints = ["YEAR", "MONTH", "DAY", "DAY_OF_WEEK", "FLIGHT_NUMBER", "SCHEDULED_DEPARTURE",
        "DEPARTURE_DELAY", "SCHEDULED_TIME", "DISTANCE", "SCHEDULED_ARRIVAL", "ARRIVAL_DELAY",
        "DIVERTED", "CANCELLED", "AIR_SYSTEM_DELAY", "SECURITY_DELAY", "AIRLINE_DELAY",
        "LATE_AIRCRAFT_DELAY", "WEATHER_DELAY"]
df = raw.select(*[F.col(c).cast("int").alias(c) for c in ints],
                F.col("AIRLINE"), F.col("TAIL_NUMBER"),
                F.col("ORIGIN_AIRPORT").alias("ORIGIN"),
                F.col("DESTINATION_AIRPORT").alias("DEST"))

total = df.count()
numeric = df.filter(F.col("ORIGIN").rlike("^[0-9]+$") | F.col("DEST").rlike("^[0-9]+$"))
n_numeric = numeric.count()
months_numeric = [r[0] for r in numeric.select("MONTH").distinct().collect()]

clean = (df.filter(~(F.col("ORIGIN").rlike("^[0-9]+$") | F.col("DEST").rlike("^[0-9]+$")))
         .withColumn("DEP_HOUR", (F.col("SCHEDULED_DEPARTURE") / 100).cast("int") % 24)
         .withColumn("FL_DATE", F.make_date("YEAR", "MONTH", "DAY"))
         .withColumn("DEP_TS", F.to_timestamp(F.concat_ws(" ", F.col("FL_DATE").cast("string"),
                     F.lpad(F.col("DEP_HOUR").cast("string"), 2, "0")), "yyyy-MM-dd HH"))
         .withColumn("DELAYED", F.when(F.col("ARRIVAL_DELAY") >= 15, 1).otherwise(0)))

clean.write.mode("overwrite").partitionBy("MONTH").parquet(os.path.join(PARQUET, "flights"))
kept = s.read.parquet(os.path.join(PARQUET, "flights"))
n_kept = kept.count()
n_flown = kept.filter("CANCELLED = 0 AND DIVERTED = 0").count()
n_delayed = kept.filter("CANCELLED = 0 AND DIVERTED = 0 AND DELAYED = 1").count()

print(f"rows in flights.csv: {total:,}")
print(f"rows with numeric airport IDs: {n_numeric:,} in months {sorted(months_numeric)}")
print(f"rows kept: {n_kept:,}")
print(f"completed (not cancelled/diverted): {n_flown:,}")
print(f"arrived 15+ min late: {n_delayed:,} ({n_delayed / n_flown:.1%})")
print(f"time: {time.time() - t0:.0f}s")
