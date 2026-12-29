# State locking comes from a blob lease that Terraform takes by itself.
# scripts/bootstrap_state.sh creates this storage account.
terraform {
  backend "azurerm" {
    resource_group_name  = "rg-lakehouse-tfstate"
    storage_account_name = "stlakehousetfstate"
    container_name       = "tfstate-staging"
    key                  = "lakehouse.tfstate"
    use_azuread_auth     = true
  }
}
