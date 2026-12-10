"""Run the Neo4j side of the Spark vs Neo4j comparison on your own PC.

Needs: Neo4j Desktop (or Neo4j Server) 5.x running, with the Graph Data Science
plugin installed, and Python with:  pip install neo4j pandas
Run from this folder:
    python run_neo4j.py
It asks for the database password, loads airports.csv and routes.csv, runs each
algorithm 3 times on graphs of 50, 150 and all airports, and writes
benchmark_neo4j.csv and neo4j_results.csv here.
"""
import getpass
import os
import statistics
import time

import pandas as pd
from neo4j import GraphDatabase

HERE = os.path.dirname(os.path.abspath(__file__))
URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
USER = os.environ.get("NEO4J_USER", "neo4j")
PWD = os.environ.get("NEO4J_PASSWORD") or getpass.getpass("Neo4j password: ")
HUBS = ["ATL", "ORD", "DFW", "DEN", "LAX"]
LOG = open(os.path.join(HERE, "run_neo4j_log.txt"), "w", encoding="utf-8")
_print = print


def print(*a, **k):  # noqa: A001  - echo to the screen and to the log file
    _print(*a, **k)
    _print(*a, **{**k, "file": LOG, "flush": True})

air = pd.read_csv(os.path.join(HERE, "airports.csv")).where(lambda d: d.notna(), None)
routes = pd.read_csv(os.path.join(HERE, "routes.csv"))
driver = GraphDatabase.driver(URI, auth=(USER, PWD))


def run(q, **p):
    with driver.session() as s:
        return s.run(q, **p).data()


def timed(fn, reps=3):
    ts = []
    for _ in range(reps):
        t = time.time(); out = fn(); ts.append(time.time() - t)
    return round(statistics.median(ts), 3), out


print("GDS version:", run("RETURN gds.version() AS v")[0]["v"])
run("MATCH (n) DETACH DELETE n")
run("CREATE CONSTRAINT airport_id IF NOT EXISTS FOR (a:Airport) REQUIRE a.id IS UNIQUE")
t = time.time()
run("UNWIND $rows AS r CREATE (a:Airport) SET a = r", rows=air.to_dict("records"))
for i in range(0, len(routes), 2000):
    run("UNWIND $rows AS r MATCH (a:Airport {id: r.src}), (b:Airport {id: r.dst}) "
        "CREATE (a)-[:ROUTE {flights: r.flights, distance: r.distance, "
        "avg_dep_delay: r.avg_dep_delay, avg_arr_delay: r.avg_arr_delay}]->(b)",
        rows=routes.iloc[i:i + 2000].to_dict("records"))
import_s = time.time() - t
print(f"imported {len(air)} airports and {len(routes)} routes in {import_s:.1f}s")

rows, results = [], None
for n in [50, 150, len(air)]:
    for g in ["d", "u"]:
        run("CALL gds.graph.drop($g, false)", g=g)
    proj = """MATCH (a:Airport)-[r:ROUTE]->(b:Airport) WHERE a.rank <= $n AND b.rank <= $n
              RETURN gds.graph.project($g, a, b, {relationshipProperties: r {.flights}}%s)"""

    def load():
        for g in ["d", "u"]:
            run("CALL gds.graph.drop($g, false)", g=g)
        run(proj % "", n=n, g="d")
        run(proj % ", {undirectedRelationshipTypes: ['*']}", n=n, g="u")
    load_s, _ = timed(load)
    nv = run("CALL gds.graph.list('d') YIELD nodeCount RETURN nodeCount")[0]["nodeCount"]
    ne = run("CALL gds.graph.list('d') YIELD relationshipCount RETURN relationshipCount")[0]["relationshipCount"]
    algos = {
        "pagerank": lambda: run("CALL gds.pageRank.stream('d', {maxIterations: 20, dampingFactor: 0.85}) "
                                "YIELD nodeId, score RETURN gds.util.asNode(nodeId).id AS id, score"),
        "shortest_paths": lambda: run("UNWIND $hubs AS hub MATCH (h:Airport {id: hub}), (a:Airport) "
                                      "WHERE a.rank <= $n AND h.rank <= $n AND a <> h "
                                      "MATCH p = shortestPath((a)-[:ROUTE*..6]->(h)) "
                                      "WHERE all(x IN nodes(p) WHERE x.rank <= $n) "
                                      "RETURN a.id AS id, hub, length(p) AS hops", hubs=HUBS, n=n),
        "label_propagation": lambda: run("CALL gds.labelPropagation.stream('u', {maxIterations: 10}) "
                                         "YIELD nodeId, communityId RETURN gds.util.asNode(nodeId).id AS id, communityId"),
        "louvain": lambda: run("CALL gds.louvain.stream('u', {relationshipWeightProperty: 'flights'}) "
                               "YIELD nodeId, communityId RETURN gds.util.asNode(nodeId).id AS id, communityId"),
        "triangle_count": lambda: run("CALL gds.triangleCount.stream('u') YIELD nodeId, triangleCount "
                                      "RETURN gds.util.asNode(nodeId).id AS id, triangleCount"),
        "connected_components": lambda: run("CALL gds.wcc.stream('d') YIELD nodeId, componentId "
                                            "RETURN gds.util.asNode(nodeId).id AS id, componentId"),
    }
    rows.append({"engine": "Neo4j GDS", "airports": nv, "routes": ne, "algorithm": "load", "seconds": load_s})
    out = {}
    for name, fn in algos.items():
        s, out[name] = timed(fn)
        rows.append({"engine": "Neo4j GDS", "airports": nv, "routes": ne, "algorithm": name, "seconds": s})
        print(f"{nv} airports  {name:22s} {s:.3f}s")
    if n == len(air):
        mod = run("CALL gds.louvain.stats('u', {relationshipWeightProperty: 'flights'}) YIELD modularity, communityCount "
                  "RETURN modularity, communityCount")[0]
        print("Louvain (full graph):", mod)
        r = pd.DataFrame(out["pagerank"]).rename(columns={"score": "neo4j_pagerank"})
        r = r.merge(pd.DataFrame(out["louvain"]).rename(columns={"communityId": "neo4j_louvain"}), on="id")
        r = r.merge(pd.DataFrame(out["label_propagation"]).rename(columns={"communityId": "neo4j_lpa"}), on="id")
        r = r.merge(pd.DataFrame(out["triangle_count"]).rename(columns={"triangleCount": "neo4j_triangles"}), on="id")
        sp = pd.DataFrame(out["shortest_paths"]).pivot(index="id", columns="hub", values="hops").add_prefix("neo4j_hops_to_")
        results = r.merge(sp, left_on="id", right_index=True, how="left")
        results["neo4j_louvain_modularity"] = mod["modularity"]

pd.DataFrame(rows).to_csv(os.path.join(HERE, "benchmark_neo4j.csv"), index=False)
results.to_csv(os.path.join(HERE, "neo4j_results.csv"), index=False)
print("\nimport time (s):", round(import_s, 2))
print("wrote benchmark_neo4j.csv and neo4j_results.csv")
driver.close()
