"""Stage 3b: communities.

Label propagation on the full route graph returns one community (every airport
reaches a hub in one or two hops). So it is run on a backbone that keeps each
airport's two busiest outgoing routes, and checked against weighted Louvain
(networkx) on the full graph.
"""
import os
import time

import networkx as nx
import pandas as pd
from pyspark.sql import Window
from pyspark.sql import functions as F

from common import OUT, PARQUET, spark

s = spark("communities", graphframes=True)
from graphframes import GraphFrame  # noqa: E402

v = s.read.parquet(os.path.join(PARQUET, "vertices"))
e = s.read.parquet(os.path.join(PARQUET, "edges"))

w = Window.partitionBy("src").orderBy(F.desc("flights"))
backbone = e.withColumn("rank", F.row_number().over(w)).filter("rank <= 2").drop("rank")
t = time.time()
lpa = GraphFrame(v, backbone).labelPropagation(maxIter=10).select("id", "label").toPandas()
lpa_time = time.time() - t

ep = e.select("src", "dst", "flights").toPandas()
G = nx.Graph()
for r in ep.itertuples():
    wgt = G[r.src][r.dst]["weight"] + r.flights if G.has_edge(r.src, r.dst) else r.flights
    G.add_edge(r.src, r.dst, weight=wgt)
louv = nx.community.louvain_communities(G, weight="weight", seed=42)
mod_louv = nx.community.modularity(G, louv, weight="weight")
lpa_groups = [set(g.id) for _, g in lpa.groupby("label")]
mod_lpa = nx.community.modularity(G, lpa_groups, weight="weight")

louv_map = {a: i for i, c in enumerate(sorted(louv, key=len, reverse=True)) for a in c}
lpa_rank = {lab: i for i, lab in enumerate(lpa.label.value_counts().index)}
out = lpa.assign(lpa_community=lpa.label.map(lpa_rank)).drop(columns="label")
out["louvain_community"] = out.id.map(louv_map)
out.to_csv(os.path.join(OUT, "communities.csv"), index=False)

m = pd.read_csv(os.path.join(OUT, "airport_metrics.csv"))[["id", "pagerank", "state"]].merge(out, on="id")
print(f"backbone: {backbone.count()} routes; LPA communities: {out.lpa_community.nunique()} "
      f"(sizes {out.lpa_community.value_counts().head(8).tolist()}), modularity {mod_lpa:.3f}, {lpa_time:.1f}s")
print(f"Louvain communities: {len(louv)} (sizes {sorted(map(len, louv), reverse=True)[:8]}), modularity {mod_louv:.3f}")
for c, g in m.sort_values("pagerank", ascending=False).groupby("louvain_community"):
    print(f"  Louvain {c}: {len(g)} airports, top: {', '.join(g.id.head(6))}; states: {', '.join(g.state.value_counts().index[:5])}")
