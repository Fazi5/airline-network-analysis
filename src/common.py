"""Shared Spark session and paths for the Airline Network Analysis project."""
import glob
import os

# Bind Spark to localhost. This avoids start-up failures on machines whose
# hostname does not resolve (Spark then fails with JAVA_GATEWAY_EXITED).
os.environ.setdefault("SPARK_LOCAL_HOSTNAME", "localhost")
os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")

from pyspark.sql import SparkSession

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
# Spark's working data (cleaned Parquet, graph, model features) goes to a local
# disk folder, ~/work/parquet by default; set AIRLINE_PARQUET to move it. Only
# the finished results go to output/ in the project folder.
PARQUET = os.environ.get("AIRLINE_PARQUET", os.path.expanduser("~/work/parquet"))
OUT = os.path.join(ROOT, "output")


def spark(app="airline-network", graphframes=False):
    b = (SparkSession.builder.appName(app)
         .master("local[4]")
         .config("spark.driver.memory", os.environ.get("AIRLINE_SPARK_MEMORY", "2g"))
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
