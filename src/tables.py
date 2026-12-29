"""Reading files and writing Delta tables. Needs a Databricks workspace."""

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StructType


def ingest_csv(
    spark: SparkSession, source: str, checkpoint: str, schema: StructType, table: str
) -> None:
    """Append files that have not been loaded yet, then stop.

    Auto Loader records the loaded files in the checkpoint, so running the job
    again does not load anything twice.
    """
    (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "csv")
        .option("header", "true")
        .option("rescuedDataColumn", "_rescued_data")
        .schema(schema)
        .load(source)
        .withColumn("_source_file", F.col("_metadata.file_path"))
        .withColumn("_ingested_at", F.current_timestamp())
        .writeStream.option("checkpointLocation", checkpoint)
        .trigger(availableNow=True)
        .toTable(table)
        .awaitTermination()
    )


def ensure_table(df: DataFrame, table: str) -> None:
    """Create an empty table with the columns of df, unless it exists."""
    if not df.sparkSession.catalog.tableExists(table):
        df.limit(0).write.saveAsTable(table)


def upsert(df: DataFrame, table: str, key: str) -> None:
    """Merge df into the table. Rows that are not newer are left alone.

    df must hold one row per key: MERGE fails when two source rows match the
    same target row.
    """
    from delta.tables import DeltaTable

    ensure_table(df, table)
    (
        DeltaTable.forName(df.sparkSession, table)
        .alias("t")
        .merge(df.alias("s"), f"t.{key} = s.{key}")
        .whenMatchedUpdateAll(condition="s._ingested_at > t._ingested_at")
        .whenNotMatchedInsertAll()
        .execute()
    )


def replace_rows(df: DataFrame, table: str) -> None:
    """Replace all rows but keep the table, with its grants, filters and masks."""
    ensure_table(df, table)
    columns = df.sparkSession.table(table).columns
    df.select(columns).write.insertInto(table, overwrite=True)
