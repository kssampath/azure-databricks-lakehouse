output "workspace_url" {
  description = "Workspace URL, used by the bundle deployment."
  value       = module.workspace.workspace_url
}

output "catalog_name" {
  description = "Unity Catalog catalog of this environment."
  value       = module.unity_catalog.catalog_name
}
