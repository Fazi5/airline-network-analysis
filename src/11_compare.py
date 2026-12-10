"""Stage 6c: compare Spark GraphFrames results and timings with Neo4j GDS.

Reads output/ (Spark) and neo4j/ (written by run_neo4j.py on Windows).
Timings come from different machines' runtimes (Spark in the Linux workspace,
Neo4j on Windows), both on the same PC.
"""
import os

import matplotlib
import pandas as pd
from scipy.stats import spearmanr

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from common import OUT, ROOT  # noqa: E402

spark = pd.read_csv(os.path.join(OUT, "airport_metrics.csv")).merge(pd.read_csv(os.path.join(OUT, "communities.csv")), on="id")
neo = pd.read_csv(os.path.join(ROOT, "neo4j", "neo4j_results.csv"))
m = spark.merge(neo, on="id")
lines = [f"airports compared: {len(m)}"]

rho = spearmanr(m.pagerank, m.neo4j_pagerank).statistic
top_s = set(m.nlargest(20, "pagerank").id); top_n = set(m.nlargest(20, "neo4j_pagerank").id)
lines.append(f"PageRank: Spearman rank correlation {rho:.4f}; top-20 overlap {len(top_s & top_n)}/20")
lines.append(f"  Spark top 5: {', '.join(m.nlargest(5, 'pagerank').id)} | Neo4j top 5: {', '.join(m.nlargest(5, 'neo4j_pagerank').id)}")
lines.append(f"Triangle count: identical for {(m.triangles == m.neo4j_triangles).sum()}/{len(m)} airports")
for h in ["ATL", "ORD", "DFW", "DEN", "LAX"]:
    a, b = m[f"hops_to_{h}"], m[f"neo4j_hops_to_{h}"]
    both = a.notna() & b.notna() & (m.id != h)
    lines.append(f"Hops to {h}: identical for {(a[both] == b[both]).sum()}/{both.sum()} airports")
ct = pd.crosstab(m.louvain_community, m.neo4j_louvain)
agree = ct.max(axis=1).sum()
lines.append(f"Louvain: networkx 4 communities vs Neo4j {m.neo4j_louvain.nunique()}; "
             f"{agree}/{len(m)} airports fall in matching communities; Neo4j modularity {m.neo4j_louvain_modularity.iloc[0]:.3f}")
lines.append(f"Label propagation (Neo4j, full graph): {m.neo4j_lpa.nunique()} communities "
             f"(Spark GraphFrames on full graph: 1)")

bs = pd.read_csv(os.path.join(OUT, "benchmark_spark.csv"))
bn = pd.read_csv(os.path.join(ROOT, "neo4j", "benchmark_neo4j.csv"))
b = pd.concat([bs, bn])
tab = b.pivot_table(index=["algorithm", "airports"], columns="engine", values="seconds").round(3)
tab["Spark / Neo4j"] = (tab["Spark GraphFrames"] / tab["Neo4j GDS"]).round(1)
tab.to_csv(os.path.join(OUT, "benchmark_comparison.csv"))
lines.append("\n" + tab.to_string())

full = b[(b.airports == b.airports.max()) & (b.algorithm.isin(["pagerank", "shortest_paths", "label_propagation", "triangle_count", "connected_components"]))]
p = full.pivot(index="algorithm", columns="engine", values="seconds")
ax = p.plot.bar(figsize=(7, 3.8), rot=15, color={"Spark GraphFrames": "#e8710a", "Neo4j GDS": "#1a73e8"}, logy=True)
ax.set_ylabel("Median seconds, log scale"); ax.set_xlabel("")
ax.set_title("Neo4j GDS runs each algorithm 6-23x faster on the full graph")
ax.legend(frameon=False); plt.tight_layout()
plt.savefig(os.path.join(OUT, "figures", "spark_vs_neo4j.png"), dpi=160)
open(os.path.join(OUT, "spark_vs_neo4j_summary.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
