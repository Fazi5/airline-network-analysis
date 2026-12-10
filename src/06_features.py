"""Stage 5a: build model features and a time-based train/test split.

Train: January-August 2015. Test: September, November, December 2015
(October is excluded, see stage 1). A 25% random sample of each is used so
every model trains within the workspace's limits.
Recent-delay features use the previous day only, so nothing from the flight's
own day leaks into the prediction.
"""
import os

import pandas as pd
from pyspark.sql import functions as F

from common import OUT, PARQUET, spark

s = spark("features")
f = s.read.parquet(os.path.join(PARQUET, "flights")).filter("CANCELLED = 0 AND DIVERTED = 0")

daily = f.groupBy("ORIGIN", "FL_DATE").agg(F.avg("DEPARTURE_DELAY").alias("dly"))
prev_o = daily.select(F.col("ORIGIN"), F.date_add("FL_DATE", 1).alias("FL_DATE"), F.col("dly").alias("origin_prev_day_delay"))
prev_d = daily.select(F.col("ORIGIN").alias("DEST"), F.date_add("FL_DATE", 1).alias("FL_DATE"), F.col("dly").alias("dest_prev_day_delay"))

m = pd.read_csv(os.path.join(OUT, "airport_metrics.csv"))[["id", "pagerank", "inDegree", "outDegree", "triangles"]]
c = pd.read_csv(os.path.join(OUT, "communities.csv"))[["id", "louvain_community"]]
g = s.createDataFrame(m.merge(c, on="id"))
go = g.select(F.col("id").alias("ORIGIN"), *[F.col(x).alias("o_" + x) for x in g.columns if x != "id"])
gd = g.select(F.col("id").alias("DEST"), *[F.col(x).alias("d_" + x) for x in g.columns if x != "id"])

df = (f.select("MONTH", "DAY_OF_WEEK", "DEP_HOUR", "AIRLINE", "DISTANCE", "ORIGIN", "DEST", "FL_DATE", "DELAYED")
      .join(prev_o, ["ORIGIN", "FL_DATE"], "left").join(prev_d, ["DEST", "FL_DATE"], "left")
      .join(go, "ORIGIN", "left").join(gd, "DEST", "left").fillna(0.0))
train = df.filter("MONTH <= 8").sample(fraction=0.25, seed=7)
test = df.filter("MONTH >= 9").sample(fraction=0.25, seed=7)
train.write.mode("overwrite").parquet(os.path.join(PARQUET, "train"))
test.write.mode("overwrite").parquet(os.path.join(PARQUET, "test"))
tr = s.read.parquet(os.path.join(PARQUET, "train")); te = s.read.parquet(os.path.join(PARQUET, "test"))
print("train rows:", f"{tr.count():,}", "delayed share:", round(tr.agg(F.avg("DELAYED")).first()[0], 4))
print("test rows:", f"{te.count():,}", "delayed share:", round(te.agg(F.avg("DELAYED")).first()[0], 4))
