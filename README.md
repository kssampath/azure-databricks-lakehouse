# azure-databricks-lakehouse

[![ci](https://github.com/kssampath/azure-databricks-lakehouse/actions/workflows/ci.yml/badge.svg)](https://github.com/kssampath/azure-databricks-lakehouse/actions/workflows/ci.yml)

An Azure Databricks platform in code: a private workspace, Unity Catalog governance, and a PySpark sales pipeline that runs from bronze to gold.

| Area | What is here |
| --- | --- |
| Infrastructure | Terraform modules for a VNet-injected workspace without public IPs, an ADLS Gen2 lake without account keys, and cluster policies |
| Governance | One catalog per environment, grants to groups, a row filter by region and a mask on email addresses |
| Pipeline | Auto Loader, a quarantine table, a quality gate, idempotent merges and unit tests |
| Delivery | Checks on every pull request, and a dev, staging, prod deployment with approval of the prod plan |

**Status:** CI lints and validates the Terraform and runs the unit tests. The Azure environments have not been applied to a live subscription, and the deploy workflow is off until it is configured.

## Architecture

```mermaid
flowchart LR
    subgraph control[Databricks control plane]
        UC[Unity Catalog]
        JOBS[Job scheduler]
    end
    subgraph azure[Azure subscription]
        subgraph vnet[VNet]
            C[Clusters, no public IP]
            PE[Private endpoints]
        end
        NAT[NAT gateway]
        AC[Access connector]
        subgraph lake[ADLS Gen2]
            B[(bronze)] --> S[(silver)] --> G[(gold)]
        end
    end
    JOBS --> C
    C --> PE --> lake
    C --> NAT --> control
    UC --> AC --> lake
```

[docs/architecture.md](docs/architecture.md) explains the design and its limits. [ADR 0001](docs/adr/0001-unity-catalog-over-hive-metastore.md) covers the choice of Unity Catalog.

## Layout

```
terraform/modules/        workspace and network, Unity Catalog, cluster policy
terraform/environments/   dev, staging, prod: same code, different tfvars and state
src/                      transformations, config, quality gate, governance SQL
notebooks/                thin entry points that call src/
config/                   catalog names, thresholds and groups per environment
tests/                    unit tests on a local Spark session
databricks.yml            Asset Bundle for the job
```

## Run it on Databricks Free Edition

This needs no Azure subscription. It uses serverless compute and the sample files in `data/sample`.

```bash
databricks auth login --host https://<your-workspace>.cloud.databricks.com --profile free
databricks bundle deploy -t free -p free
databricks bundle run sales_pipeline -t free -p free
```

Then query `workspace.sales.customer_summary` and `workspace.sales_internal.quarantine_orders`.

## Deploy to Azure

You need Terraform 1.9+, the Azure CLI, the Databricks CLI, a Unity Catalog metastore in the region, and the account groups named in the tfvars files. The deploying identity needs these rights:

- Contributor and Role Based Access Control Administrator on the subscription
- `CREATE CATALOG`, `CREATE STORAGE CREDENTIAL` and `CREATE EXTERNAL LOCATION` on the metastore
- Membership of `data-engineers`, so that the row filter does not apply to the pipeline

Storage account names are global. Change them in `backend.tf` and the tfvars files first.

```bash
az login
export ARM_SUBSCRIPTION_ID=<subscription-id>
./scripts/bootstrap_state.sh          # once

ENV=dev                               # or staging, prod
cd terraform/environments/$ENV
terraform init
terraform plan -var-file=$ENV.tfvars -out=tfplan
terraform apply tfplan

export DATABRICKS_HOST=$(terraform output -raw workspace_url)
cd -
databricks bundle deploy -t $ENV
databricks bundle run sales_pipeline -t $ENV
```

Staging and prod should go through the `cd` workflow. [docs/runbook.md](docs/runbook.md) lists its one-time setup.

## Develop

```bash
pip install -e ".[dev]" pre-commit    # Python 3.12 and Java 17
pre-commit install
pytest
```
