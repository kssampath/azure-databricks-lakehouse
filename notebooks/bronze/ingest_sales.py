# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze: load new files exactly as they arrived

# COMMAND ----------

import sys

dbutils.widgets.text("environment", "free")
dbutils.widgets.text("project_root", "")

project_root = dbutils.widgets.get("project_root")
sys.path.insert(0, project_root)

from src.config import load_config
from src.schemas import CUSTOMERS, ORDERS
from src.tables import ingest_csv

config = load_config(dbutils.widgets.get("environment"), project_root)

# COMMAND ----------

for name, schema in {"orders": ORDERS, "customers": CUSTOMERS}.items():
    ingest_csv(
        spark,
        source=config.volume_path("landing", name),
        checkpoint=config.volume_path("checkpoints", f"bronze_{name}"),
        schema=schema,
        table=config.internal(f"bronze_{name}"),
    )
