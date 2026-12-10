"""Stage 0: fast one-pass conversion of flights.csv to Parquet with pyarrow.

Spark's CSV reader is too slow for the workspace's 3-minute command limit,
so the raw CSV is converted once here and Spark reads Parquet from then on.
"""
import os
import time

import pyarrow as pa
import pyarrow.csv as pv
import pyarrow.parquet as pq

from common import DATA, PARQUET

t0 = time.time()
cols = ["YEAR", "MONTH", "DAY", "DAY_OF_WEEK", "AIRLINE", "FLIGHT_NUMBER", "TAIL_NUMBER",
        "ORIGIN_AIRPORT", "DESTINATION_AIRPORT", "SCHEDULED_DEPARTURE", "DEPARTURE_DELAY",
        "SCHEDULED_TIME", "DISTANCE", "SCHEDULED_ARRIVAL", "ARRIVAL_DELAY", "DIVERTED",
        "CANCELLED", "AIR_SYSTEM_DELAY", "SECURITY_DELAY", "AIRLINE_DELAY",
        "LATE_AIRCRAFT_DELAY", "WEATHER_DELAY"]
types = {c: pa.string() for c in ["AIRLINE", "TAIL_NUMBER", "ORIGIN_AIRPORT", "DESTINATION_AIRPORT"]}
types.update({c: pa.int32() for c in cols if c not in types})
table = pv.read_csv(os.path.join(DATA, "flights.csv"),
                    convert_options=pv.ConvertOptions(include_columns=cols, column_types=types))
os.makedirs(PARQUET, exist_ok=True)
pq.write_table(table, os.path.join(PARQUET, "flights_raw.parquet"), row_group_size=500_000)
print(f"rows: {table.num_rows:,}, columns: {table.num_columns}, time: {time.time() - t0:.0f}s")
