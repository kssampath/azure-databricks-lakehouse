output "workspace_url" {
  description = "Workspace URL, including https://."
  value       = "https://${azurerm_databricks_workspace.this.workspace_url}"
}

output "workspace_resource_id" {
  description = "Azure resource ID of the workspace."
  value       = azurerm_databricks_workspace.this.id
}

# Both outputs below wait for the role assignment. Without that, Unity Catalog
# could validate the external location before the identity has access.
output "access_connector_id" {
  description = "Resource ID of the access connector."
  value       = azurerm_databricks_access_connector.this.id
  depends_on  = [azurerm_role_assignment.connector_lake]
}

output "lakehouse_url" {
  description = "abfss:// URL of the lakehouse container."
  value       = "abfss://${azurerm_storage_container.lakehouse.name}@${azurerm_storage_account.lake.name}.dfs.core.windows.net/"
  depends_on  = [azurerm_role_assignment.connector_lake]
}
