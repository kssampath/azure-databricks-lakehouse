environment = "dev"
location    = "centralindia"
cost_center = "data-platform"

network = {
  vnet_cidr                    = "10.10.0.0/20"
  host_subnet_cidr             = "10.10.0.0/23"
  container_subnet_cidr        = "10.10.2.0/23"
  private_endpoint_subnet_cidr = "10.10.4.0/27"
  enable_private_endpoints     = false
}

storage = {
  account_name               = "stlakehousedev"
  replication_type           = "LRS"
  soft_delete_retention_days = 7
}

catalog_name  = "dev"
force_destroy = true

catalog_grants = {
  "data-engineers" = ["USE_CATALOG"]
  "data-analysts"  = ["USE_CATALOG"]
}

# Analysts get the published schema only. Raw data stays with engineers.
schemas = {
  sales_internal = {
    comment = "Bronze and silver tables, plus the landing volume"
    grants = {
      "data-engineers" = ["USE_SCHEMA", "SELECT", "MODIFY", "CREATE_TABLE", "READ_VOLUME", "WRITE_VOLUME"]
    }
  }
  sales = {
    comment = "Published gold tables"
    grants = {
      "data-engineers" = ["USE_SCHEMA", "SELECT", "MODIFY", "CREATE_TABLE"]
      "data-analysts"  = ["USE_SCHEMA", "SELECT"]
    }
  }
}

volumes = {
  landing = {
    schema  = "sales_internal"
    comment = "Source files waiting to be ingested"
  }
  checkpoints = {
    schema  = "sales_internal"
    comment = "Auto Loader checkpoints"
  }
}

spark_version = "17.3.x-scala2.13"

cluster_policies = {
  interactive = {
    cluster_type       = "all-purpose"
    allowed_node_types = ["Standard_D4ds_v5", "Standard_D8ds_v5"]
    max_workers        = 2
    use_spot           = true
    can_use_groups     = ["data-engineers"]
  }
  jobs = {
    cluster_type       = "job"
    allowed_node_types = ["Standard_D4ds_v5", "Standard_D8ds_v5"]
    max_workers        = 2
    use_spot           = true
  }
}
