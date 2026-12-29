# access connector -> storage credential -> external location -> catalog
resource "databricks_storage_credential" "this" {
  name    = "sc-${var.catalog_name}"
  comment = "Managed identity access to the ${var.catalog_name} lake"

  azure_managed_identity {
    access_connector_id = var.access_connector_id
  }
}

resource "databricks_external_location" "this" {
  name            = "el-${var.catalog_name}"
  url             = var.lakehouse_url
  credential_name = databricks_storage_credential.this.name
  comment         = "Root of the ${var.catalog_name} lakehouse container"
}

# All environments in a region share one metastore. ISOLATED binds the catalog
# to the workspace that creates it, so the dev workspace cannot open prod.
resource "databricks_catalog" "this" {
  name           = var.catalog_name
  comment        = "Lakehouse catalog for ${var.catalog_name}"
  storage_root   = "${databricks_external_location.this.url}managed"
  isolation_mode = "ISOLATED"
  force_destroy  = var.force_destroy
}

resource "databricks_schema" "this" {
  for_each = var.schemas

  catalog_name  = databricks_catalog.this.name
  name          = each.key
  comment       = each.value.comment
  force_destroy = var.force_destroy
}

resource "databricks_volume" "this" {
  for_each = var.volumes

  catalog_name = databricks_catalog.this.name
  schema_name  = databricks_schema.this[each.value.schema].name
  name         = each.key
  volume_type  = "MANAGED"
  comment      = each.value.comment
}

# databricks_grants is authoritative: a grant made by hand in the UI is removed
# on the next apply, so this code stays the record of who has access.
resource "databricks_grants" "catalog" {
  catalog = databricks_catalog.this.name

  dynamic "grant" {
    for_each = var.catalog_grants

    content {
      principal  = grant.key
      privileges = grant.value
    }
  }
}

resource "databricks_grants" "schema" {
  for_each = { for name, schema in var.schemas : name => schema.grants if length(schema.grants) > 0 }

  schema = databricks_schema.this[each.key].id

  dynamic "grant" {
    for_each = each.value

    content {
      principal  = grant.key
      privileges = grant.value
    }
  }
}
