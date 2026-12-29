"""Business logic of the pipeline.

Every function takes DataFrames and returns DataFrames. Nothing here reads or
writes tables, so all of it can be tested on a local Spark session.
"""

from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F

UNKNOWN_REGION = "unknown"


def _blank_to_null(column: str) -> Column:
    trimmed = F.trim(F.col(column))
    return F.when(trimmed != "", trimmed)


def keep_latest(df: DataFrame, key: str, order_by: str) -> DataFrame:
    """Keep one row per key: the one with the highest order_by value.

    dropDuplicates would keep an arbitrary row when a key arrives twice with
    different values, for example an order that was corrected later.
    """
    tie_break = F.hash(*[F.col(c) for c in sorted(df.columns)])
    window = Window.partitionBy(key).orderBy(F.col(order_by).desc(), tie_break)
    return (
        df.withColumn("_row_number", F.row_number().over(window))
        .filter(F.col("_row_number") == 1)
        .drop("_row_number")
    )


def type_orders(bronze: DataFrame) -> DataFrame:
    """Cast raw orders and name the first problem of each row in _error.

    try_cast gives NULL for a bad value. A plain cast would fail the whole job
    under ANSI mode, which is the default since Spark 4.
    """
    typed = bronze.select(
        F.expr("try_cast(trim(order_id) AS BIGINT)").alias("order_id"),
        F.expr("try_cast(trim(customer_id) AS BIGINT)").alias("customer_id"),
        F.expr("try_cast(trim(amount) AS DECIMAL(12,2))").alias("amount"),
        F.lower(_blank_to_null("status")).alias("status"),
        F.expr("try_cast(trim(order_date) AS DATE)").alias("order_date"),
        "_ingested_at",
        F.col("order_id").alias("_raw_order_id"),
        F.col("amount").alias("_raw_amount"),
        F.col("order_date").alias("_raw_order_date"),
    )
    return typed.withColumn(
        "_error",
        F.when(F.col("order_id").isNull(), "invalid order_id")
        .when(F.col("customer_id").isNull(), "invalid customer_id")
        .when(F.col("amount").isNull(), "invalid amount")
        .when(F.col("amount") < 0, "negative amount")
        .when(F.col("order_date").isNull(), "invalid order_date"),
    )


def valid_orders(typed: DataFrame) -> DataFrame:
    """Rows without a problem, one per order."""
    columns = ["order_id", "customer_id", "amount", "status", "order_date", "_ingested_at"]
    return keep_latest(
        typed.filter(F.col("_error").isNull()).select(columns), "order_id", "_ingested_at"
    )


def quarantined_orders(typed: DataFrame) -> DataFrame:
    """Rejected rows with their raw values, so that someone can fix the source."""
    return typed.filter(F.col("_error").isNotNull()).select(
        "_raw_order_id", "_raw_amount", "_raw_order_date", "_error", "_ingested_at"
    )


def clean_customers(bronze: DataFrame) -> DataFrame:
    """Typed customers, one row each, with a normalised email and region."""
    typed = bronze.select(
        F.expr("try_cast(trim(customer_id) AS BIGINT)").alias("customer_id"),
        _blank_to_null("customer_name").alias("customer_name"),
        F.lower(_blank_to_null("email")).alias("email"),
        F.coalesce(F.lower(_blank_to_null("region")), F.lit(UNKNOWN_REGION)).alias("region"),
        "_ingested_at",
    ).filter(F.col("customer_id").isNotNull())
    return keep_latest(typed, "customer_id", "_ingested_at")


def customer_summary(orders: DataFrame, customers: DataFrame) -> DataFrame:
    """Spend per customer, ranked within the region. Counts completed orders."""
    spend = (
        orders.filter(F.col("status") == "completed")
        .groupBy("customer_id")
        .agg(
            F.sum("amount").cast("decimal(18,2)").alias("total_spend"),
            F.count("*").alias("order_count"),
            F.max("order_date").alias("last_order_date"),
        )
    )
    # Left join: spend by a customer missing from the master data must still count.
    joined = spend.join(customers.drop("_ingested_at"), "customer_id", "left").withColumn(
        "region", F.coalesce("region", F.lit(UNKNOWN_REGION))
    )
    window = Window.partitionBy("region").orderBy(F.col("total_spend").desc())
    return joined.select(
        "customer_id",
        "customer_name",
        "email",
        "region",
        "total_spend",
        "order_count",
        "last_order_date",
        F.dense_rank().over(window).alias("region_rank"),
    )


def daily_revenue(orders: DataFrame, customers: DataFrame) -> DataFrame:
    """Completed revenue per region and day."""
    return (
        orders.filter(F.col("status") == "completed")
        .join(customers.select("customer_id", "region"), "customer_id", "left")
        .withColumn("region", F.coalesce("region", F.lit(UNKNOWN_REGION)))
        .groupBy("order_date", "region")
        .agg(
            F.sum("amount").cast("decimal(18,2)").alias("revenue"),
            F.count("*").alias("order_count"),
        )
    )
