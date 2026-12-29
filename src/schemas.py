"""Schemas of the source files. Everything is read as text and typed in silver."""

from pyspark.sql.types import StringType, StructField, StructType


def _text_columns(*names: str) -> StructType:
    return StructType([StructField(name, StringType()) for name in names])


# Column order must match the files.
ORDERS = _text_columns("order_id", "customer_id", "amount", "status", "order_date")
CUSTOMERS = _text_columns("customer_id", "customer_name", "email", "region")
