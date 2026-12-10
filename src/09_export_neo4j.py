"""Stage 6b: export the route graph as CSV for Neo4j (airports ranked by departures)."""
import os

import pandas as pd

from common import OUT, PARQUET, ROOT

v = pd.read_parquet(os.path.join(PARQUET, "vertices"))
e = pd.read_parquet(os.path.join(PARQUET, "edges"))
rank = e.groupby("src").flights.sum().rank(ascending=False, method="first").astype(int)
v["rank"] = v.id.map(rank).fillna(len(v)).astype(int)
d = os.path.join(ROOT, "neo4j")
v[["id", "name", "city", "state", "lat", "lon", "rank"]].to_csv(os.path.join(d, "airports.csv"), index=False)
e[["src", "dst", "flights", "distance", "avg_dep_delay", "avg_arr_delay"]].to_csv(os.path.join(d, "routes.csv"), index=False)
print(len(v), "airports,", len(e), "routes written to neo4j/")
