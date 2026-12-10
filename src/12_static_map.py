"""Static network map (PNG) for the report and slides: airports by PageRank and community."""
import os

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from common import OUT, PARQUET  # noqa: E402

m = pd.read_csv(os.path.join(OUT, "airport_metrics.csv")).merge(pd.read_csv(os.path.join(OUT, "communities.csv")), on="id")
e = pd.read_parquet(os.path.join(PARQUET, "edges"))
names = {0: "West", 1: "East and Southeast", 2: "Midwest", 3: "South-Central"}
colours = {0: "#1f77b4", 1: "#d62728", 2: "#2ca02c", 3: "#ff7f0e"}
# Lower 48 states only, so the map stays readable (Alaska, Hawaii and territories left out).
pts = m.dropna(subset=["lat", "lon"])
pts = pts[(pts.lon > -126) & (pts.lon < -66) & (pts.lat > 24) & (pts.lat < 50)].set_index("id")
busy = e[(e.flights >= 2500) & e.src.isin(pts.index) & e.dst.isin(pts.index) & (e.src < e.dst)]
fig, ax = plt.subplots(figsize=(11, 6.2))
for r in busy.itertuples():
    a, b = pts.loc[r.src], pts.loc[r.dst]
    ax.plot([a.lon, b.lon], [a.lat, b.lat], color="#9aa5b1", lw=0.35, alpha=0.5, zorder=1)
ax.scatter(pts.lon, pts.lat, s=6 + pts.pagerank * 28, c=[colours[c] for c in pts.louvain_community],
           alpha=0.85, edgecolors="white", linewidths=0.4, zorder=2)
for code in ["ATL", "ORD", "DFW", "DEN", "MSP", "IAH", "DTW", "SLC", "SFO", "LAX", "SEA", "JFK", "MCO", "PHX"]:
    r = pts.loc[code]
    ax.annotate(code, (r.lon, r.lat), xytext=(5, 4), textcoords="offset points", fontsize=8.5, fontweight="bold", zorder=3)
ax.legend(handles=[Line2D([], [], marker="o", ls="", color=colours[k], label=v, markersize=8) for k, v in names.items()],
          title="Louvain community", loc="lower left", frameon=False, fontsize=9)
ax.set_title("US flight network, 2015: airports sized by PageRank, coloured by community", fontsize=12)
ax.set_axis_off(); ax.set_aspect(1.25)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "figures", "network_map.png"), dpi=170); plt.close(fig)
print("saved network_map.png;", len(pts), "airports,", len(busy), "routes drawn")
