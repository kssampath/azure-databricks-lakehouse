# Databricks notebook source
# MAGIC %md
# MAGIC # Gold: publish the reporting tables with their access policies

# COMMAND ----------

import sys

dbutils.widgets.text("environment", "free")
dbutils.widgets.text("project_root", "")

project_root = dbutils.widgets.get("project_root")
sys.path.insert(0, project_root)

from src import transformations as t
from src.config import load_config
from src.governance import policy_statements
from src.tables import ensure_table, replace_rows

config = load_config(dbutils.widgets.get("environment"), project_root)

# COMMAND ----------

orders = spark.table(config.internal("silver_orders"))
customers = spark.table(config.internal("silver_customers"))

gold = {
    config.published("customer_summary"): t.customer_summary(orders, customers),
    config.published("daily_revenue"): t.daily_revenue(orders, customers),
}

# COMMAND ----------

# Empty tables first, then the policies, then the data. In any other order the
# first run would leave personal data readable for a moment.
for table, df in gold.items():
    ensure_table(df, table)

for statement in policy_statements(config):
    spark.sql(statement)

for table, df in gold.items():
    replace_rows(df, table)
