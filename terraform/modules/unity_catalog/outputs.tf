output "catalog_name" {
  description = "Name of the catalog."
  value       = databricks_catalog.this.name
}

output "schema_ids" {
  description = "Schema name => catalog.schema."
  value       = { for name, schema in databricks_schema.this : name => schema.id }
}
