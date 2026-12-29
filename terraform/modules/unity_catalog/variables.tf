variable "catalog_name" {
  description = "Catalog name, one per environment."
  type        = string
}

variable "access_connector_id" {
  description = "Resource ID of the Databricks access connector."
  type        = string
}

variable "lakehouse_url" {
  description = "abfss:// URL of the lakehouse container, ending in a slash."
  type        = string

  validation {
    condition     = startswith(var.lakehouse_url, "abfss://") && endswith(var.lakehouse_url, "/")
    error_message = "lakehouse_url must start with abfss:// and end with a slash."
  }
}

variable "schemas" {
  description = "Schemas to create, with grants as group name => privileges."
  type = map(object({
    comment = string
    grants  = optional(map(list(string)), {})
  }))
}

variable "volumes" {
  description = "Managed volumes to create. schema must be a key of var.schemas."
  type = map(object({
    schema  = string
    comment = string
  }))
  default = {}
}

variable "catalog_grants" {
  description = "Catalog grants as group name => privileges."
  type        = map(list(string))
}

variable "force_destroy" {
  description = "Let terraform destroy drop schemas that still hold tables. Never true in prod."
  type        = bool
  default     = false
}
