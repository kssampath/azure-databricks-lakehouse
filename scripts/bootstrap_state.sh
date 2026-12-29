#!/usr/bin/env bash
# Creates the storage account that holds Terraform state. Run once, by hand,
# after `az login`: Terraform cannot create the backend that it needs to start.
set -euo pipefail

RESOURCE_GROUP="${RESOURCE_GROUP:-rg-lakehouse-tfstate}"
STORAGE_ACCOUNT="${STORAGE_ACCOUNT:-stlakehousetfstate}"
LOCATION="${LOCATION:-centralindia}"

az group create --name "$RESOURCE_GROUP" --location "$LOCATION" --output none

az storage account create \
  --name "$STORAGE_ACCOUNT" \
  --resource-group "$RESOURCE_GROUP" \
  --location "$LOCATION" \
  --sku Standard_ZRS \
  --min-tls-version TLS1_2 \
  --allow-blob-public-access false \
  --allow-shared-key-access false \
  --output none

# Versioning lets you go back to an earlier state file.
az storage account blob-service-properties update \
  --account-name "$STORAGE_ACCOUNT" \
  --resource-group "$RESOURCE_GROUP" \
  --enable-versioning true \
  --enable-delete-retention true \
  --delete-retention-days 30 \
  --output none

# One container per environment, so access can be granted per environment.
for env in dev staging prod; do
  az storage container-rm create \
    --name "tfstate-$env" \
    --storage-account "$STORAGE_ACCOUNT" \
    --resource-group "$RESOURCE_GROUP" \
    --output none
done

echo "State backend ready. Give each deploy identity 'Storage Blob Data Contributor' on its own container."
