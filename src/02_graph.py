"""Stage 2-3: build the airport route graph and run graph analytics with GraphFrames."""
import os
import time

from pyspark.sql import functions as F

from common import DATA, OUT, PARQUET, spark

s = spark("graph", graphframes=True)
from graphframes import GraphFrame  # noqa: E402  (available once the jar is added)

flights = s.read.parquet(os.path.join(PARQUET, "flights"))
flown = flights.filter("CANCELLED = 0 AND DIVERTED = 0")
airports = s.read.csv(os.path.join(DATA, "airports.csv"), header=True, inferSchema=True)

# Edges: one row per origin-destination route.
edges = (flights.groupBy(F.col("ORIGIN").alias("src"), F.col("DEST").alias("dst"))
         .agg(F.count("*").alias("flights"), F.avg("DISTANCE").alias("distance"))
         .join(flown.groupBy(F.col("ORIGIN").alias("src"), F.col("DEST").alias("dst"))
               .agg(F.round(F.avg("DEPARTURE_DELAY"), 2).alias("avg_dep_delay"),
                    F.round(F.avg("ARRIVAL_DELAY"), 2).alias("avg_arr_delay"),
                    F.round(F.avg("DELAYED"), 4).alias("delay_rate")), ["src", "dst"], "left"))

used = edges.select(F.col("src").alias("id")).union(edges.select(F.col("dst").alias("id"))).distinct()
vertices = (used.join(airports.withColumnRenamed("IATA_CODE", "id"), "id", "left")
            .select("id", F.col("AIRPORT").alias("name"), F.col("CITY").alias("city"),
                    F.col("STATE").alias("state"), F.col("LATITUDE").alias("lat"),
                    F.col("LONGITUDE").alias("lon")))
vertices.write.mode("overwrite").parquet(os.path.join(PARQUET, "vertices"))
edges.write.mode("overwrite").parquet(os.path.join(PARQUET, "edges"))
vertices = s.read.parquet(os.path.join(PARQUET, "vertices")).cache()
edges = s.read.parquet(os.path.join(PARQUET, "edges")).cache()
print(f"graph: {vertices.count()} airports, {edges.count()} routes")

g = GraphFrame(vertices, edges)
timings = {}

def timed(name, fn):
    t = time.time(); r = fn(); timings[name] = round(time.time() - t, 2); return r

pr = timed("pagerank", lambda: g.pageRank(resetProbability=0.15, maxIter=20).vertices
           .select("id", F.round("pagerank", 4).alias("pagerank")).toPandas())
indeg = g.inDegrees.toPandas()
outdeg = g.outDegrees.toPandas()
traffic = (edges.groupBy(F.col("src").alias("id")).agg(F.sum("flights").alias("departures"))).toPandas()
hubs = ["ATL", "ORD", "DFW", "DEN", "LAX"]
sp = timed("shortest_paths", lambda: g.shortestPaths(landmarks=hubs).toPandas())
lpa = timed("label_propagation", lambda: g.labelPropagation(maxIter=10).select("id", "label").toPandas())
cc = timed("connected_components", lambda: g.connectedComponents().select("id", "component").toPandas())
scc = timed("strongly_connected", lambda: g.stronglyConnectedComponents(maxIter=10).select("id", "component").toPandas())
tri = timed("triangle_count", lambda: g.triangleCount().select("id", "count").toPandas())

v = vertices.toPandas()
res = (v.merge(pr, on="id").merge(indeg, on="id", how="left").merge(outdeg, on="id", how="left")
        .merge(traffic, on="id", how="left").merge(lpa, on="id").merge(tri.rename(columns={"count": "triangles"}), on="id")
        .merge(cc.rename(columns={"component": "cc"}), on="id").merge(scc.rename(columns={"component": "scc"}), on="id"))
for h in hubs:
    res[f"hops_to_{h}"] = sp.set_index("id")["distances"].map(lambda d: d.get(h)).reindex(res["id"]).values
res = res.sort_values("pagerank", ascending=False)
os.makedirs(OUT, exist_ok=True)
res.to_csv(os.path.join(OUT, "airport_metrics.csv"), index=False)

import pandas as pd  # noqa: E402
pd.Series(timings).rename("seconds").to_csv(os.path.join(OUT, "spark_graph_timings_full.csv"))

print("\nTop 15 airports by PageRank:")
print(res[["id", "name", "pagerank", "inDegree", "outDegree", "departures"]].head(15).to_string(index=False))
print(f"\nconnected components: {res.cc.nunique()}, strongly connected: {res.scc.nunique()}")
sizes = res.groupby("label").size().sort_values(ascending=False)
print(f"label-propagation communities: {len(sizes)}; largest sizes: {sizes.head(8).tolist()}")
print("timings (s):", timings)
