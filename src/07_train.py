"""Stage 5b: train one delay classifier and evaluate it on the test months.

Usage: python3 07_train.py <lr|rf|gbt> <base|graph>
base  = flight features only; graph = flight features + graph features.
"""
import json
import os
import sys
import time

from pyspark.ml import Pipeline
from pyspark.ml.classification import GBTClassifier, LogisticRegression, RandomForestClassifier
from pyspark.ml.evaluation import BinaryClassificationEvaluator
from pyspark.ml.feature import OneHotEncoder, StringIndexer, VectorAssembler
from pyspark.sql import functions as F

from common import OUT, PARQUET, spark

model_name, fset = sys.argv[1], sys.argv[2]
s = spark(f"train-{model_name}-{fset}")
tr = s.read.parquet(os.path.join(PARQUET, "train"))
te = s.read.parquet(os.path.join(PARQUET, "test"))

pos = tr.agg(F.avg("DELAYED")).first()[0]
weight = F.when(F.col("DELAYED") == 1, 0.5 / pos).otherwise(0.5 / (1 - pos))
tr = tr.withColumn("w", weight)

cats = ["AIRLINE"] + (["o_louvain_community", "d_louvain_community"] if fset == "graph" else [])
nums = ["DAY_OF_WEEK", "DEP_HOUR", "MONTH", "DISTANCE", "origin_prev_day_delay", "dest_prev_day_delay"]
if fset == "graph":
    nums += ["o_pagerank", "o_inDegree", "o_outDegree", "o_triangles", "d_pagerank", "d_inDegree", "d_outDegree", "d_triangles"]
idx = [StringIndexer(inputCol=c, outputCol=c + "_i", handleInvalid="keep") for c in cats]
ohe = OneHotEncoder(inputCols=[c + "_i" for c in cats], outputCols=[c + "_v" for c in cats])
vec = VectorAssembler(inputCols=nums + [c + "_v" for c in cats], outputCol="features")
clf = {"lr": LogisticRegression(labelCol="DELAYED", weightCol="w", maxIter=30, regParam=0.01),
       "rf": RandomForestClassifier(labelCol="DELAYED", weightCol="w", numTrees=40, maxDepth=10, seed=7),
       "gbt": GBTClassifier(labelCol="DELAYED", weightCol="w", maxIter=30, maxDepth=6, seed=7)}[model_name]

t = time.time()
model = Pipeline(stages=idx + [ohe, vec, clf]).fit(tr)
train_s = time.time() - t
p = model.transform(te).select("DELAYED", "rawPrediction", "prediction").cache()
auc = BinaryClassificationEvaluator(labelCol="DELAYED", metricName="areaUnderROC").evaluate(p)
c = p.groupBy().agg(F.sum(((F.col("prediction") == 1) & (F.col("DELAYED") == 1)).cast("int")).alias("tp"),
                    F.sum(((F.col("prediction") == 1) & (F.col("DELAYED") == 0)).cast("int")).alias("fp"),
                    F.sum(((F.col("prediction") == 0) & (F.col("DELAYED") == 1)).cast("int")).alias("fn"),
                    F.count("*").alias("n")).first()
prec = c.tp / (c.tp + c.fp) if c.tp + c.fp else 0.0
rec = c.tp / (c.tp + c.fn) if c.tp + c.fn else 0.0
f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
res = {"model": model_name, "features": fset, "auc": round(auc, 4), "precision": round(prec, 4),
       "recall": round(rec, 4), "f1": round(f1, 4), "train_seconds": round(train_s, 1), "test_rows": c.n}
if model_name in ("rf", "gbt"):
    names = vec.getInputCols()
    imp = model.stages[-1].featureImportances.toArray()
    attrs = model.stages[-2].getOutputCol()
    meta = model.transform(te.limit(1)).schema["features"].metadata["ml_attr"]["attrs"]
    flat = sorted([a for k in meta for a in meta[k]], key=lambda a: a["idx"])
    top = sorted(zip([a["name"] for a in flat], imp), key=lambda x: -x[1])[:10]
    res["top_features"] = [[n, round(float(v), 4)] for n, v in top]
os.makedirs(os.path.join(OUT, "models"), exist_ok=True)
json.dump(res, open(os.path.join(OUT, "models", f"{model_name}_{fset}.json"), "w"), indent=1)
print(json.dumps(res))
