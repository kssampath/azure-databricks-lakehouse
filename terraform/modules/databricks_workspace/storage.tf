data "azurerm_client_config" "current" {}

resource "azurerm_storage_account" "lake" {
  name                     = var.storage_account_name
  location                 = azurerm_resource_group.this.location
  resource_group_name      = azurerm_resource_group.this.name
  account_kind             = "StorageV2"
  account_tier             = "Standard"
  account_replication_type = var.storage_replication_type
  is_hns_enabled           = true # makes it ADLS Gen2

  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false # Entra ID only: no account keys, no SAS

  blob_properties {
    delete_retention_policy {
      days = var.soft_delete_retention_days
    }

    container_delete_retention_policy {
      days = var.soft_delete_retention_days
    }
  }

  # Deny by default. The access connector is let in by resource ID, and compute
  # comes in through private endpoints or, without them, service endpoints.
  network_rules {
    default_action             = "Deny"
    bypass                     = ["AzureServices"]
    virtual_network_subnet_ids = var.enable_private_endpoints ? [] : [for s in azurerm_subnet.databricks : s.id]

    private_link_access {
      endpoint_resource_id = azurerm_databricks_access_connector.this.id
      endpoint_tenant_id   = data.azurerm_client_config.current.tenant_id
    }
  }

  tags = var.tags
}

resource "azurerm_storage_container" "lakehouse" {
  name                  = "lakehouse"
  storage_account_id    = azurerm_storage_account.lake.id
  container_access_type = "private"
}

# The managed identity Unity Catalog uses to reach the lake.
resource "azurerm_databricks_access_connector" "this" {
  name                = "dbac-${var.name_prefix}"
  location            = azurerm_resource_group.this.location
  resource_group_name = azurerm_resource_group.this.name
  tags                = var.tags

  identity {
    type = "SystemAssigned"
  }
}

resource "azurerm_role_assignment" "connector_lake" {
  scope                = azurerm_storage_account.lake.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_databricks_access_connector.this.identity[0].principal_id
  principal_type       = "ServicePrincipal"
}
