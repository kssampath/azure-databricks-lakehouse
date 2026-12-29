variable "environment" {
  description = "Environment name: dev, staging or prod."
  type        = string
}

variable "location" {
  description = "Azure region."
  type        = string
}

variable "cost_center" {
  description = "Cost center tag."
  type        = string
}

variable "network" {
  description = "Network layout of the workspace."
  type = object({
    vnet_cidr                    = string
    host_subnet_cidr             = string
    container_subnet_cidr        = string
    private_endpoint_subnet_cidr = optional(string)
    enable_private_endpoints     = bool
  })
}

variable "storage" {
  description = "Data lake settings."
  type = object({
    account_name               = string
    replication_type           = string
    soft_delete_retention_days = number
  })
}

variable "catalog_name" {
  description = "Unity Catalog catalog. Must match config/<env>.yml."
  type        = string
}

variable "catalog_grants" {
  description = "Catalog grants as group => privileges."
  type        = map(list(string))
}

variable "schemas" {
  description = "Schemas and their grants."
  type = map(object({
    comment = string
    grants  = optional(map(list(string)), {})
  }))
}

variable "volumes" {
  description = "Managed volumes."
  type = map(object({
    schema  = string
    comment = string
  }))
}

variable "spark_version" {
  description = "Databricks Runtime version enforced by the policies."
  type        = string
}

variable "cluster_policies" {
  description = "Cluster policies by short name."
  type = map(object({
    cluster_type       = string
    allowed_node_types = list(string)
    max_workers        = number
    use_spot           = bool
    can_use_groups     = optional(set(string), [])
  }))
}

variable "force_destroy" {
  description = "Allow destroying schemas that still hold tables."
  type        = bool
  default     = false
}
