locals {
  name_prefix = "lakehouse-${var.environment}"

  tags = {
    environment = var.environment
    project     = "azure-databricks-lakehouse"
    cost_center = var.cost_center
    managed_by  = "terraform"
  }
}

module "workspace" {
  source = "../../modules/databricks_workspace"

  name_prefix                  = local.name_prefix
  location                     = var.location
  vnet_cidr                    = var.network.vnet_cidr
  host_subnet_cidr             = var.network.host_subnet_cidr
  container_subnet_cidr        = var.network.container_subnet_cidr
  private_endpoint_subnet_cidr = var.network.private_endpoint_subnet_cidr
  enable_private_endpoints     = var.network.enable_private_endpoints
  storage_account_name         = var.storage.account_name
  storage_replication_type     = var.storage.replication_type
  soft_delete_retention_days   = var.storage.soft_delete_retention_days
  tags                         = local.tags
}

module "unity_catalog" {
  source = "../../modules/unity_catalog"

  catalog_name        = var.catalog_name
  access_connector_id = module.workspace.access_connector_id
  lakehouse_url       = module.workspace.lakehouse_url
  schemas             = var.schemas
  volumes             = var.volumes
  catalog_grants      = var.catalog_grants
  force_destroy       = var.force_destroy
}

module "cluster_policy" {
  source   = "../../modules/cluster_policy"
  for_each = var.cluster_policies

  name               = "${local.name_prefix}-${each.key}"
  cluster_type       = each.value.cluster_type
  spark_version      = var.spark_version
  allowed_node_types = each.value.allowed_node_types
  max_workers        = each.value.max_workers
  use_spot           = each.value.use_spot
  can_use_groups     = each.value.can_use_groups
  custom_tags = {
    environment = var.environment
    cost_center = var.cost_center
  }

  # Policy permissions name account groups, which reach the workspace once
  # Unity Catalog is usable there.
  depends_on = [module.unity_catalog]
}
