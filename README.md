# Airline Network and Delay Analysis with Spark and Neo4j

**Live site with the interactive map:** https://fazi5.github.io/airline-network-analysis/

The 2015 US domestic flight network (5.8 million flights) analysed as a graph of 322 airports and 4,693 routes.
The project finds the most central airports and the regional communities, measures how delays spread,
predicts late arrivals with Spark MLlib, and compares Spark GraphFrames with Neo4j Graph Data Science.

Big Data Analytics (CS323) semester project, BSCS-VII-B, Air University, Islamabad. Faizan Mahdi (231594).

## Contents

1. [Look at the results without running anything](#1-look-at-the-results-without-running-anything)
2. [Requirements](#2-requirements)
3. [Setup](#3-setup)
4. [Run the Spark analysis](#4-run-the-spark-analysis)
5. [Run the Neo4j comparison](#5-run-the-neo4j-comparison)
6. [What each script does](#6-what-each-script-does)
7. [Output files](#7-output-files)
8. [Key results](#8-key-results)
9. [Troubleshooting](#9-troubleshooting)
10. [Limitations](#10-limitations)

## 1. Look at the results without running anything

Everything in `output/` was produced by the scripts in `src/`, so the results can be checked without re-running them.

- **Interactive map:** open the [live site](https://fazi5.github.io/airline-network-analysis/), or open `output/airline_network_map.html` in a browser.
- **Presentation:** `Airline_Network_Analysis_Presentation.pptx` (13 slides with speaker notes).
- **Numbers:** the CSV files in `output/` and `output/spark_vs_neo4j_summary.txt`.
- **Charts:** `output/figures/`.

## 2. Requirements

| What | Version used | Notes |
| --- | --- | --- |
| Operating system | Ubuntu 22.04 (Linux) | Any Linux, macOS, or Windows with WSL works. Plain Windows needs extra Hadoop setup for Spark, so use WSL or a Linux VM there (see Troubleshooting). |
| Python | 3.10 | 3.9 to 3.11 work with PySpark 3.5 |
| Java | OpenJDK 11 | Java 8, 11 or 17 work with Spark 3.5. Check with `java -version`. |
| Memory | 4 GB free for Spark | Spark uses 2 GB by default; change it with `AIRLINE_SPARK_MEMORY` |
| Disk | about 2 GB free | 800 MB for the data, the rest for Spark's working files |
| Neo4j (optional, section 5) | Neo4j Desktop 2.3.3, Neo4j 2026.11.0, Graph Data Science 2026.11.0 | Only needed to redo the Neo4j comparison |

Python packages are listed in `requirements.txt`: PySpark 3.5.3, pyarrow, pandas, networkx, scipy, matplotlib, folium and the neo4j driver.

## 3. Setup

**1. Get the code**

```bash
git clone https://github.com/Fazi5/airline-network-analysis.git
cd airline-network-analysis
```

**2. Install Java and the Python packages**

```bash
sudo apt install openjdk-11-jdk          # Ubuntu; skip if `java -version` already works
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

**3. Download the data** (not in this repository; GitHub does not accept files this large)

Download [2015 Flight Delays and Cancellations](https://www.kaggle.com/datasets/usdot/flight-delays) from Kaggle
(a free Kaggle account is needed) and extract `flights.csv`, `airports.csv` and `airlines.csv` into `data/`:

```
data/
  airlines.csv
  airports.csv
  flights.csv      (592 MB)
```

**4. Download the GraphFrames library** into the project's top folder (next to this README):

```bash
wget https://repos.spark-packages.org/graphframes/graphframes/0.8.3-spark3.5-s_2.12/graphframes-0.8.3-spark3.5-s_2.12.jar
```

Or open that link in a browser and save the file there. The scripts find any `graphframes*.jar` in the top folder.

## 4. Run the Spark analysis

Run every stage in order with one command:

```bash
bash src/run_all.sh
```

It takes about 15 minutes on a 4-core machine. Each stage prints its results and saves them to `output/logs/<stage>.txt`
(the logs are created on your machine and are not part of the repository).
The script stops at the first stage that fails.

To run one stage on its own, run it from `src/`, for example:

```bash
cd src
python3 02_graph.py
python3 07_train.py rf graph      # model: lr | rf | gbt; features: base | graph
python3 08_spark_benchmark.py 50  # number of busiest airports to keep; 0 = all
```

Stages depend on earlier ones: run `00` and `01` first, then `02` before any later stage.

**Settings** (optional environment variables):

| Variable | Default | What it does |
| --- | --- | --- |
| `AIRLINE_PARQUET` | `~/work/parquet` | Where Spark keeps its working data (cleaned flights, graph, model features). Use a fast local disk. |
| `AIRLINE_SPARK_MEMORY` | `2g` | Spark driver memory. Lower it (for example `1g`) on a machine with little RAM. |

## 5. Run the Neo4j comparison

The Neo4j results are already in `neo4j/` (`benchmark_neo4j.csv`, `neo4j_results.csv`), so `11_compare.py` works without Neo4j.
To produce them yourself:

**1. Install Neo4j and the Graph Data Science plugin**

1. Install [Neo4j Desktop](https://neo4j.com/download/) (free).
2. Create a local instance (any 5.x or 2025+ version), set a password, and start it.
3. In the instance's **Plugins** tab, install **Graph Data Science**, then **restart** the instance. The plugin only loads after a restart.

**2. Run the script**

- **Windows:** double-click `neo4j\run_neo4j.bat` and type the database password when asked.
  It finds Miniconda, Anaconda or `python` on the PATH, and installs `neo4j` and `pandas` if needed.
- **Linux or macOS:**

  ```bash
  cd neo4j
  NEO4J_PASSWORD='your-password' python3 run_neo4j.py
  ```

  `NEO4J_URI` (default `bolt://localhost:7687`) and `NEO4J_USER` (default `neo4j`) can be set the same way.

The script loads `airports.csv` and `routes.csv` into Neo4j, runs PageRank, shortest paths, label propagation,
Louvain, triangle count and connected components three times each on graphs of 50, 150 and 322 airports, and writes
`benchmark_neo4j.csv` and `neo4j_results.csv`, and a log, `run_neo4j_log.txt`. **It deletes everything else in that database first**,
so use a database made for this project.

**3. Compare with Spark**

```bash
cd src && python3 11_compare.py
```

## 6. What each script does

| Script | Stage | Main outputs |
| --- | --- | --- |
| `common.py` | Shared Spark session, paths and settings | |
| `00_csv_to_parquet.py` | Converts `flights.csv` to Parquet in one pass with pyarrow (faster than Spark's CSV reader) | working data |
| `01_prepare.py` | Cleans the data: drops October (numeric airport IDs), adds hour, date, timestamp and the late label (arrival delay of 15+ minutes) | working data |
| `02_graph.py` | Builds the route graph; PageRank, degrees, shortest paths to 5 hubs, label propagation, connected components, triangle count | `airport_metrics.csv` |
| `03_communities.py` | Label propagation on a backbone graph; weighted Louvain (networkx) | `communities.csv` |
| `04_delay_spread.py` | Airport-to-airport delay correlation (2-hour lag); delay causes | `delay_spread_*.csv`, `delay_causes_by_airport.csv` |
| `05_aircraft_rotation.py` | Delay carried from one flight to the same aircraft's next flight | `rotation_*.csv` |
| `06_features.py` | Model features and the time-based split (train Jan-Aug, test Sep, Nov, Dec) | working data |
| `07_train.py` | Trains and tests one model: logistic regression, random forest or gradient-boosted trees, with or without graph features | `models/*.json` |
| `08_spark_benchmark.py` | GraphFrames timings on 50, 150 and 322 airports | `benchmark_spark.csv` |
| `09_export_neo4j.py` | Exports the graph as CSV for Neo4j | `neo4j/airports.csv`, `neo4j/routes.csv` |
| `10_visualise.py` | Interactive map and charts | `airline_network_map.html`, `figures/`, `model_results.csv` |
| `11_compare.py` | Spark vs Neo4j: do the results agree, and how fast is each | `benchmark_comparison.csv`, `spark_vs_neo4j_summary.txt`, `figures/spark_vs_neo4j.png` |
| `12_static_map.py` | Static network map for reports and slides | `figures/network_map.png` |
| `run_all.sh` | Runs every stage in order and saves the logs | `logs/` |

## 7. Output files

| Path | Contents |
| --- | --- |
| `output/airport_metrics.csv` | Every airport: PageRank, routes in and out, departures, triangles, hops to ATL, ORD, DFW, DEN, LAX |
| `output/communities.csv` | Every airport's label-propagation and Louvain community |
| `output/rotation_conditional.csv`, `output/rotation_spread_by_airport.csv` | Delay carried along aircraft rotations, overall and by airport |
| `output/delay_causes_by_airport.csv` | Share of delay minutes by cause, 40 busiest airports |
| `output/delay_spread_pairs.csv`, `output/delay_spread_by_hub.csv` | Airport-to-airport delay correlations |
| `output/model_results.csv`, `output/models/` | Model metrics (AUC, precision, recall, F1) and feature importances |
| `output/benchmark_spark.csv`, `output/benchmark_comparison.csv` | Run times, Spark and Neo4j |
| `output/spark_vs_neo4j_summary.txt` | Whether Spark and Neo4j give the same answers |
| `output/airline_network_map.html` | Interactive map (open in a browser) |
| `output/figures/` | Charts (PNG) |
| `output/logs/` (created when you run) | Printed results of every stage |
| `neo4j/` | Graph exported for Neo4j, the Neo4j script, and its results |
| `docs/` | The GitHub Pages site (`index.html` and `map.html`) |

## 8. Key results

- **Data:** 5,819,079 flights; 486,165 October rows dropped (numeric airport IDs); 5,231,130 completed flights kept, 19.2% arrived 15+ minutes late.
- **Graph:** 322 airports, 4,693 directed routes, one connected component. Every airport is at most 3 flights from ATL, ORD, DFW or DEN.
- **Most central airports (PageRank):** ATL 12.14, ORD 11.46, DFW 11.29, DEN 9.63, MSP 8.25.
- **Communities:** weighted Louvain finds 4 regional communities (modularity 0.278): West (DEN, SLC, SFO, LAX),
  East and Southeast (ATL, EWR, MCO, LGA), Midwest (ORD, MSP, DTW), South-Central (DFW, IAH, DAL, HOU).
  Label propagation finds only 1, because nearly every airport is 1-2 hops from a hub.
- **Delays travel with aircraft:** after a 15+ minute late arrival, the same aircraft's next departure is late 72.8% of the time,
  against 10.4% after an on-time arrival; 71.3% of inbound delay minutes are passed on. Big hubs absorb more
  (DFW 59.9%, MSP 57.5%) than point-to-point airports (PBI 88.9%, TPA 86.8%).
- **Delay causes (40 busiest airports):** late-arriving aircraft 39.4% of delay minutes, airline 32.9%, air system 22.3%, weather 5.3%.
- **Between airports** the signal is weak: correlation +0.001 for pairs with a direct route, -0.031 without one.
- **Prediction:** best AUC 0.660 (random forest with graph features) against 0.655 without them. Graph features add
  0.005-0.008 AUC to tree models and nothing to logistic regression.
- **Spark vs Neo4j:** the same answers (PageRank Spearman 1.000, identical shortest paths and triangle counts, the same 4 Louvain
  communities). Neo4j GDS is 5.7-22.7 times faster per algorithm on this small graph (PageRank 0.157 s against 1.82 s), because
  Spark's fixed job overhead dominates at this size.

## 9. Troubleshooting

| Problem | Fix |
| --- | --- |
| `JAVA_GATEWAY_EXITED` when Spark starts | Java is missing or the wrong version: check `java -version` (8, 11 or 17). `common.py` already binds Spark to `localhost`, which fixes the same error on machines whose hostname does not resolve. |
| `GraphFrames jar not found in project folder` | Download the jar into the top folder (Setup, step 4). |
| `java.lang.OutOfMemoryError` or a very slow stage | Close other programs, or lower memory: `AIRLINE_SPARK_MEMORY=1g bash src/run_all.sh`. |
| Spark fails on plain Windows with `winutils` or `HADOOP_HOME` errors | Spark on Windows needs Hadoop's `winutils.exe`. Easier: run the project in WSL (`wsl --install`) or a Linux VM. |
| `FileNotFoundError` for `flights.csv` | The data is not in `data/` (Setup, step 3). |
| A later stage fails with a missing Parquet path | Run the earlier stages first (`00`, `01`, `02`), with the same `AIRLINE_PARQUET` setting. |
| Neo4j: `Unknown function 'gds.version'` | The Graph Data Science plugin is not loaded: install it and restart the instance. |
| Neo4j: `Couldn't connect to localhost:7687` | The database is not running. Start it in Neo4j Desktop. |
| Neo4j stops by itself a minute or two after starting | The computer is short of memory. In the instance's settings (`conf/neo4j.conf`) set `server.memory.heap.max_size=512m` and `server.memory.pagecache.size=128m`, then restart. This graph needs far less than the defaults. |

## 10. Limitations

- October 2015 is excluded: its airports are coded as numeric IDs, which need the BTS airport lookup table to map.
- Delay-spread results show association, not proven cause.
- Models are trained on a 25% sample of January-August and tested on a 25% sample of September, November and December.
- The Spark vs Neo4j timings come from one PC and a small graph; they do not show how either engine scales to millions of vertices.

## Data source and credits

US Department of Transportation, Bureau of Transportation Statistics: *2015 Flight Delays and Cancellations*,
published on [Kaggle](https://www.kaggle.com/datasets/usdot/flight-delays). Built with Apache Spark, GraphFrames,
Neo4j Graph Data Science, networkx, pandas, Matplotlib and Folium.
