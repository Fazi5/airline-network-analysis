#!/usr/bin/env bash
# Runs every Spark stage in order. Each stage finishes in under 3 minutes.
set -e
cd "$(dirname "$0")"
python3 00_csv_to_parquet.py
python3 01_prepare.py
python3 02_graph.py
python3 03_communities.py
python3 04_delay_spread.py
python3 05_aircraft_rotation.py
python3 06_features.py
for m in lr rf gbt; do for f in base graph; do python3 07_train.py $m $f; done; done
for n in 50 150 0; do python3 08_spark_benchmark.py $n; done
python3 09_export_neo4j.py
python3 10_visualise.py
python3 11_compare.py  # after running neo4j/run_neo4j.bat on Windows
python3 12_static_map.py
