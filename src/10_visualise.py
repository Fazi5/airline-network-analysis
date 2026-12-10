"""Stage 7: interactive Folium map and static charts for the report."""
import glob
import json
import os

import folium
import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from common import OUT, PARQUET  # noqa: E402

FIG = os.path.join(OUT, "figures"); os.makedirs(FIG, exist_ok=True)
m = pd.read_csv(os.path.join(OUT, "airport_metrics.csv")).merge(pd.read_csv(os.path.join(OUT, "communities.csv")), on="id")
e = pd.read_parquet(os.path.join(PARQUET, "edges"))
names = {0: "West", 1: "East and Southeast", 2: "Midwest", 3: "South-Central"}
colours = {0: "#1f77b4", 1: "#d62728", 2: "#2ca02c", 3: "#ff7f0e"}

# ---- map ----
fmap = folium.Map(location=[39, -98], zoom_start=4, tiles="OpenStreetMap")
pos = m.dropna(subset=["lat", "lon"]).set_index("id")[["lat", "lon"]]
busy = e[(e.flights >= 2500) & e.src.isin(pos.index) & e.dst.isin(pos.index) & (e.src < e.dst)]
routes = folium.FeatureGroup(name="Busiest routes (2,500+ flights), shaded by average arrival delay")
for r in busy.itertuples():
    col = "#2ca02c" if r.avg_arr_delay < 0 else "#ffbf00" if r.avg_arr_delay < 8 else "#d62728"
    folium.PolyLine([pos.loc[r.src].tolist(), pos.loc[r.dst].tolist()], color=col, weight=1.2, opacity=0.45,
                    tooltip=f"{r.src}-{r.dst}: {r.flights:,} flights, avg arrival delay {r.avg_arr_delay:.1f} min").add_to(routes)
routes.add_to(fmap)
pts = folium.FeatureGroup(name="Airports sized by PageRank, coloured by Louvain community")
for r in m.dropna(subset=["lat", "lon"]).itertuples():
    folium.CircleMarker([r.lat, r.lon], radius=2 + 1.6 * r.pagerank, color=colours[r.louvain_community], fill=True,
                        fill_opacity=0.75, weight=1,
                        tooltip=(f"<b>{r.id}</b> {r.name}<br>Community: {names[r.louvain_community]}<br>"
                                 f"PageRank {r.pagerank:.2f} · {int(r.departures):,} departures<br>"
                                 f"Routes in/out: {int(r.inDegree)}/{int(r.outDegree)}")).add_to(pts)
pts.add_to(fmap)
folium.LayerControl(collapsed=False).add_to(fmap)
legend = ("<div style='position:fixed;bottom:24px;left:24px;z-index:9999;background:white;padding:8px 12px;"
          "border:1px solid #999;font:12px sans-serif'><b>US airline network, 2015</b><br>"
          + "".join(f"<span style='color:{colours[k]}'>&#9679;</span> {v}<br>" for k, v in names.items())
          + "Routes: <span style='color:#2ca02c'>early</span> · <span style='color:#ffbf00'>0-8 min late</span> · "
          "<span style='color:#d62728'>8+ min late</span></div>")
fmap.get_root().html.add_child(folium.Element(legend))
fmap.save(os.path.join(OUT, "airline_network_map.html"))

# ---- charts ----
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
top = m.sort_values("pagerank", ascending=False).head(15).iloc[::-1]
fig, ax = plt.subplots(figsize=(7, 4.8))
ax.barh(top.id, top.pagerank, color=[colours[c] for c in top.louvain_community])
ax.set_xlabel("PageRank (GraphFrames)"); ax.set_title("ATL, ORD and DFW are the most central airports")
from matplotlib.patches import Patch  # noqa: E402
ax.legend(handles=[Patch(color=colours[k], label=v) for k, v in names.items()], title="Louvain community",
          frameon=False, loc="lower right")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "top_pagerank.png"), dpi=160); plt.close(fig)

res = pd.DataFrame([json.load(open(p)) for p in glob.glob(os.path.join(OUT, "models", "*.json"))])
res.drop(columns=[c for c in ["top_features"] if c in res]).to_csv(os.path.join(OUT, "model_results.csv"), index=False)
piv = res.pivot(index="model", columns="features", values="auc").loc[["lr", "rf", "gbt"]]
fig, ax = plt.subplots(figsize=(6, 3.8))
x = range(len(piv)); w = 0.38
ax.bar([i - w / 2 for i in x], piv["base"], w, label="Flight features", color="#9aa5b1")
ax.bar([i + w / 2 for i in x], piv["graph"], w, label="+ graph features", color="#1f77b4")
for i, (b, g) in enumerate(zip(piv["base"], piv["graph"])):
    ax.text(i - w / 2, b + 0.002, f"{b:.3f}", ha="center", fontsize=8); ax.text(i + w / 2, g + 0.002, f"{g:.3f}", ha="center", fontsize=8)
ax.set_xticks(list(x)); ax.set_xticklabels(["Logistic regression", "Random forest", "Gradient-boosted trees"])
ax.set_ylim(0.6, 0.68); ax.set_ylabel("AUC-ROC on Sep, Nov, Dec 2015"); ax.legend(frameon=False)
ax.set_title("Graph features add a little for tree models")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "model_auc.png"), dpi=160); plt.close(fig)

rot = pd.read_csv(os.path.join(OUT, "rotation_conditional.csv")).sort_values("in_late")
fig, ax = plt.subplots(figsize=(5.5, 3.4))
ax.bar(["Previous leg on time", "Previous leg 15+ min late"], rot.p_dep_late * 100, color=["#9aa5b1", "#d62728"])
for i, v in enumerate(rot.p_dep_late * 100):
    ax.text(i, v + 1.5, f"{v:.1f}%", ha="center")
ax.set_ylabel("Next departure 15+ min late (%)"); ax.set_ylim(0, 85)
ax.set_title("A late aircraft usually leaves late again")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "rotation_spread.png"), dpi=160); plt.close(fig)

b = pd.read_csv(os.path.join(OUT, "benchmark_spark.csv"))
b = b[b.algorithm != "load"].pivot(index="algorithm", columns="airports", values="seconds")
ax = b.plot.bar(figsize=(7, 3.8), rot=20, color=["#c6dbef", "#6baed6", "#08519c"])
ax.set_ylabel("Median seconds (3 runs)"); ax.set_xlabel(""); ax.legend(title="Airports", frameon=False)
ax.set_title("GraphFrames run time barely changes with graph size")
plt.tight_layout(); plt.savefig(os.path.join(FIG, "spark_benchmark.png"), dpi=160); plt.close()
print("map + figures:", sorted(os.listdir(FIG)))
