locals {
  common = {
    "spark_version" = {
      type  = "fixed"
      value = var.spark_version
    }
    "data_security_mode" = {
      type  = "fixed"
      value = "USER_ISOLATION" # standard access mode, which Unity Catalog supports
    }
    "node_type_id" = {
      type         = "allowlist"
      values       = var.allowed_node_types
      defaultValue = var.allowed_node_types[0]
    }
    "autoscale.max_workers" = {
      type     = "range"
      maxValue = var.max_workers
    }
    "azure_attributes.availability" = {
      type  = "fixed"
      value = var.use_spot ? "SPOT_WITH_FALLBACK_AZURE" : "ON_DEMAND_AZURE"
    }
    "cluster_type" = {
      type  = "fixed"
      value = var.cluster_type
    }
  }

  # Job clusters end with their run, so only interactive ones need a timeout.
  autotermination = var.cluster_type == "all-purpose" ? {
    "autotermination_minutes" = {
      type         = "range"
      minValue     = 10
      maxValue     = var.max_autotermination_minutes
      defaultValue = var.max_autotermination_minutes
    }
  } : {}

  tags = {
    for key, value in var.custom_tags : "custom_tags.${key}" => {
      type  = "fixed"
      value = value
    }
  }
}

resource "databricks_cluster_policy" "this" {
  name       = var.name
  definition = jsonencode(merge(local.common, local.autotermination, local.tags))
}

resource "databricks_permissions" "this" {
  count = length(var.can_use_groups) > 0 ? 1 : 0

  cluster_policy_id = databricks_cluster_policy.this.id

  dynamic "access_control" {
    for_each = var.can_use_groups

    content {
      group_name       = access_control.value
      permission_level = "CAN_USE"
    }
  }
}
