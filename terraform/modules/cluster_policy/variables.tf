variable "name" {
  description = "Policy name. The Asset Bundle looks the job policy up by this name."
  type        = string
}

variable "cluster_type" {
  description = "Kind of cluster the policy covers: all-purpose or job."
  type        = string

  validation {
    condition     = contains(["all-purpose", "job"], var.cluster_type)
    error_message = "cluster_type must be all-purpose or job."
  }
}

variable "spark_version" {
  description = "Databricks Runtime version. Use an LTS release."
  type        = string
}

variable "allowed_node_types" {
  description = "VM sizes users may pick. The first one is the default."
  type        = list(string)
}

variable "max_workers" {
  description = "Upper limit for autoscaling."
  type        = number
}

variable "max_autotermination_minutes" {
  description = "Longest idle time allowed for all-purpose clusters."
  type        = number
  default     = 30
}

variable "use_spot" {
  description = "Use spot VMs, falling back to on-demand."
  type        = bool
  default     = false
}

variable "custom_tags" {
  description = "Tags forced on every cluster, used for cost reporting."
  type        = map(string)
  default     = {}
}

variable "can_use_groups" {
  description = "Groups allowed to use the policy."
  type        = set(string)
  default     = []
}
