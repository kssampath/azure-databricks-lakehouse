locals {
  databricks_subnets = {
    host      = var.host_subnet_cidr
    container = var.container_subnet_cidr
  }

  storage_private_endpoints = var.enable_private_endpoints ? toset(["dfs", "blob"]) : toset([])
}

resource "azurerm_resource_group" "this" {
  name     = "rg-${var.name_prefix}"
  location = var.location
  tags     = var.tags
}

resource "azurerm_databricks_workspace" "this" {
  name                        = "dbw-${var.name_prefix}"
  location                    = azurerm_resource_group.this.location
  resource_group_name         = azurerm_resource_group.this.name
  managed_resource_group_name = "rg-${var.name_prefix}-managed"
  sku                         = "premium" # Unity Catalog and cluster policies need Premium
  tags                        = var.tags

  custom_parameters {
    no_public_ip        = true
    virtual_network_id  = azurerm_virtual_network.this.id
    public_subnet_name  = azurerm_subnet.databricks["host"].name
    private_subnet_name = azurerm_subnet.databricks["container"].name

    # These take the ID of the subnet/NSG association, not of the NSG.
    public_subnet_network_security_group_association_id  = azurerm_subnet_network_security_group_association.databricks["host"].id
    private_subnet_network_security_group_association_id = azurerm_subnet_network_security_group_association.databricks["container"].id
  }

  depends_on = [
    azurerm_nat_gateway_public_ip_association.this,
    azurerm_subnet_nat_gateway_association.databricks,
  ]
}
