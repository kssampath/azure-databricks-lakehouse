# Databricks notebook source
# MAGIC %md
# MAGIC # Silver: type, check, deduplicate and merge

# COMMAND ----------

import sys

dbutils.widgets.text("environment", "free")
dbutils.widgets.text("project_root", "")

project_root = dbutils.widgets.get("project_root")
sys.path.insert(0, project_root)

from src import transformations as t
from src.config import load_config
from src.quality import check_quarantine_rate
from src.tables import replace_rows, upsert

config = load_config(dbutils.widgets.get("environment"), project_root)

# COMMAND ----------

typed = t.type_orders(spark.table(config.internal("bronze_orders")))
quarantine = t.quarantined_orders(typed)

# Write the rejected rows before the gate, so they can be looked at if it fails.
replace_rows(quarantine, config.internal("quarantine_orders"))

rate = check_quarantine_rate(typed.count(), quarantine.count(), config.max_quarantine_rate)
print(f"Rejected rows: {rate:.1%}")

# COMMAND ----------

upsert(t.valid_orders(typed), config.internal("silver_orders"), key="order_id")
upsert(
    t.clean_customers(spark.table(config.internal("bronze_customers"))),
    config.internal("silver_customers"),
    key="customer_id",
)
