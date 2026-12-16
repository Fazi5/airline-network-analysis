#!/usr/bin/env bash
# Runs every stage of the project in order and saves a clean log of each one
# to output/logs/. Run from anywhere:  bash src/run_all.sh
# Each stage takes under 3 minutes on a 4-core machine (the whole run about 15).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p ../output/logs

# Hide Spark/Java start-up noise so the logs only hold results.
NOISE='JAVA_TOOL|UnknownHost|StatusLogger|StatusConsole|^\s+\.\.\.|^\s+at |WARN|setLogLevel|Setting default|NativeCodeLoader|^\s*$'
run() {  # run <log name> <script> [args...]
  local name=$1; shift
  echo "== $name"
  python3 "$@" 2>&1 | { grep -v -E "$NOISE" || true; } | tee "../output/logs/$name.txt"
}

run 00_csv_to_parquet   00_csv_to_parquet.py
run 01_prepare          01_prepare.py
run 02_graph            02_graph.py
run 03_communities      03_communities.py
run 04_delay_spread     04_delay_spread.py
run 05_rotation         05_aircraft_rotation.py
run 06_features         06_features.py
for m in lr rf gbt; do for f in base graph; do run "07_${m}_${f}" 07_train.py "$m" "$f"; done; done
for n in 50 150 0; do run "08_bench_${n}" 08_spark_benchmark.py "$n"; done
run 09_export_neo4j     09_export_neo4j.py
run 10_visualise        10_visualise.py
# 11 compares with the Neo4j results in neo4j/ (included in the repo; re-create them
# with neo4j/run_neo4j.py if you want your own Neo4j timings).
run 11_compare          11_compare.py
run 12_static_map       12_static_map.py
echo "Done. Results are in output/, logs in output/logs/."
