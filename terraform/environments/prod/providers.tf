terraform {
  required_version = ">= 1.9.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.20"
    }
    databricks = {
      source  = "databricks/databricks"
      version = "~> 1.70"
    }
  }
}

# The subscription comes from ARM_SUBSCRIPTION_ID.
provider "azurerm" {
  storage_use_azuread = true

  features {
    storage {
      # The lake denies public traffic, so stay on the management plane.
      data_plane_available = false
    }
  }
}

provider "databricks" {
  host                        = module.workspace.workspace_url
  azure_workspace_resource_id = module.workspace.workspace_resource_id
}
