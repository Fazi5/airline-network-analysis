"""Stage 6a: time GraphFrames algorithms on graphs of growing size.

Usage: python3 08_spark_benchmark.py <N>  (N = busiest airports kept; 0 = all)
Each algorithm runs 3 times; the median time is recorded. Load time = building
the vertex and edge DataFrames for the subgraph and caching them.
"""
import os
import statistics
import sys
import time

import pandas as pd
from pyspark.sql import functions as F

from common import OUT, PARQUET, spark

N = int(sys.argv[1])
s = spark(f"bench-{N}", graphframes=True)
from graphframes import GraphFrame  # noqa: E402

t = time.time()
v = s.read.parquet(os.path.join(PARQUET, "vertices"))
e = s.read.parquet(os.path.join(PARQUET, "edges"))
if N:
    keep = e.groupBy(F.col("src").alias("id")).agg(F.sum("flights").alias("n")).orderBy(F.desc("n")).limit(N)
    v = v.join(keep.select("id"), "id")
    e = e.join(keep.select(F.col("id").alias("src")), "src").join(keep.select(F.col("id").alias("dst")), "dst")
v = v.cache(); e = e.cache()
nv, ne = v.count(), e.count()
load = time.time() - t
g = GraphFrame(v, e)

algos = {
    # Each run sums a real output column so Spark cannot skip the computation.
    "pagerank": lambda: g.pageRank(resetProbability=0.15, maxIter=20).vertices.agg(F.sum("pagerank")).first(),
    "shortest_paths": lambda: g.shortestPaths(landmarks=["ATL", "ORD", "DFW", "DEN", "LAX"])
        .agg(F.sum(F.size(F.map_keys("distances")))).first(),
    "label_propagation": lambda: g.labelPropagation(maxIter=10).agg(F.countDistinct("label")).first(),
    "triangle_count": lambda: g.triangleCount().agg(F.sum("count")).first(),
    "connected_components": lambda: g.connectedComponents(algorithm="graphx").agg(F.countDistinct("component")).first(),
}
rows = [{"engine": "Spark GraphFrames", "airports": nv, "routes": ne, "algorithm": "load", "seconds": round(load, 2)}]
for name, fn in algos.items():
    ts = []
    for _ in range(3):
        t = time.time(); fn(); ts.append(time.time() - t)
    rows.append({"engine": "Spark GraphFrames", "airports": nv, "routes": ne, "algorithm": name,
                 "seconds": round(statistics.median(ts), 2)})
df = pd.DataFrame(rows)
path = os.path.join(OUT, "benchmark_spark.csv")
old = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame()
if len(old):
    old = old[old.airports != nv]
pd.concat([old, df]).sort_values(["airports", "algorithm"]).to_csv(path, index=False)
print(df.to_string(index=False))
