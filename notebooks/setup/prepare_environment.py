# Databricks notebook source
# MAGIC %md
# MAGIC # Setup: prepare schemas, volumes and sample files

# COMMAND ----------

import sys

dbutils.widgets.text("environment", "free")
dbutils.widgets.text("project_root", "")

project_root = dbutils.widgets.get("project_root")
sys.path.insert(0, project_root)

import shutil
from pathlib import Path

from src.config import load_config

config = load_config(dbutils.widgets.get("environment"), project_root)

# COMMAND ----------

# Terraform owns the schemas and volumes. This is only for workspaces that
# Terraform does not manage, such as Databricks Free Edition.
if config.manage_schemas:
    for schema in (config.internal_schema, config.published_schema):
        spark.sql(f"CREATE SCHEMA IF NOT EXISTS {config.catalog}.{schema}")
    for volume in ("landing", "checkpoints"):
        spark.sql(f"CREATE VOLUME IF NOT EXISTS {config.internal(volume)}")

# COMMAND ----------

# Auto Loader skips files it has already loaded, so copying them again is safe.
if config.seed_sample_data:
    for name in ("orders", "customers"):
        target = Path(config.volume_path("landing", name))
        target.mkdir(parents=True, exist_ok=True)
        source = Path(project_root) / "data" / "sample" / f"{name}.csv"
        if not (target / source.name).exists():
            shutil.copyfile(source, target / source.name)
