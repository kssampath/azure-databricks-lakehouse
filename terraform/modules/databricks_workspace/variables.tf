variable "name_prefix" {
  description = "Suffix used in every resource name, e.g. lakehouse-dev."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9-]{3,30}$", var.name_prefix))
    error_message = "name_prefix must be 3-30 lowercase letters, digits or hyphens."
  }
}

variable "location" {
  description = "Azure region. Must match the region of the Unity Catalog metastore."
  type        = string
}

variable "vnet_cidr" {
  description = "Address space of the workspace VNet."
  type        = string
}

variable "host_subnet_cidr" {
  description = "Host subnet, called the public subnet in the Azure API."
  type        = string
}

variable "container_subnet_cidr" {
  description = "Container subnet, called the private subnet in the Azure API."
  type        = string
}

variable "private_endpoint_subnet_cidr" {
  description = "Subnet for private endpoints. Needed when enable_private_endpoints is true."
  type        = string
  default     = null
}

variable "enable_private_endpoints" {
  description = "Reach the lake through private endpoints instead of service endpoints."
  type        = bool
  default     = true
}

variable "storage_account_name" {
  description = "Globally unique name of the ADLS Gen2 account."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9]{3,24}$", var.storage_account_name))
    error_message = "storage_account_name must be 3-24 lowercase letters or digits."
  }
}

variable "storage_replication_type" {
  description = "Storage redundancy, e.g. LRS or ZRS."
  type        = string
  default     = "LRS"
}

variable "soft_delete_retention_days" {
  description = "Days that deleted blobs and containers can be recovered."
  type        = number
  default     = 7
}

variable "tags" {
  description = "Tags for every resource."
  type        = map(string)
  default     = {}
}
