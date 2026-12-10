"""Shared Spark session and paths for the Airline Network Analysis project."""
import glob
import os

# The workspace hostname does not resolve; bind Spark to localhost.
os.environ.setdefault("SPARK_LOCAL_HOSTNAME", "localhost")
os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")

from pyspark.sql import SparkSession

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
# Spark writes slowly to the shared Windows folder, so its working data lives on the
# workspace disk; finished results go to OUT in the project folder.
PARQUET = os.environ.get("AIRLINE_PARQUET", os.path.expanduser("~/work/parquet"))
OUT = os.path.join(ROOT, "output")


def spark(app="airline-network", graphframes=False):
    b = (SparkSession.builder.appName(app)
         .master("local[4]")
         .config("spark.driver.memory", "2g")
         .config("spark.sql.shuffle.partitions", "16")
         .config("spark.ui.enabled", "false")
         .config("spark.ui.showConsoleProgress", "false")
         .config("spark.local.dir", os.path.expanduser("~/spark-tmp")))
    if graphframes:
        jars = glob.glob(os.path.join(ROOT, "graphframes*.jar"))
        if not jars:
            raise SystemExit("GraphFrames jar not found in project folder")
        b = b.config("spark.jars", jars[0])
    s = b.getOrCreate()
    s.sparkContext.setLogLevel("ERROR")
    if graphframes:
        s.sparkContext.addPyFile(jars[0])
    s.sparkContext.setCheckpointDir(os.path.expanduser("~/spark-ckpt"))
    return s
