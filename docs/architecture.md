# Architecture

## Data flow

```mermaid
flowchart LR
    F[CSV files in the landing volume] -->|Auto Loader| BO[bronze_orders, bronze_customers]
    BO -->|type and check| Q[quarantine_orders]
    BO -->|deduplicate and merge| SI[silver_orders, silver_customers]
    SI -->|aggregate| GO[customer_summary, daily_revenue]
    GO -->|row filter, email mask| A[Analysts]
```

| Layer | Schema | Rule |
| --- | --- | --- |
| Bronze | `sales_internal` | Append only, all text, with the source file and load time |
| Silver | `sales_internal` | Typed, one row per key, merged by key |
| Gold | `sales` | Rebuilt on each run, and the only layer analysts can read |

Each step can run again safely. Auto Loader remembers the files it has loaded, silver merges by key, and gold is replaced in full.

A row that fails a check goes to `quarantine_orders` with its raw values and the reason. If too many rows fail, the silver step stops before it changes silver or gold.

## Network

The control plane (UI, scheduler, Unity Catalog) runs in the Databricks account. Clusters run as VMs in our VNet, in a host and a container subnet. They have no public IP: each node opens an outbound connection to the control plane, so nothing needs to connect in. Outbound traffic leaves through a NAT gateway.

Each /23 subnet has 507 usable addresses, and a node takes one in each subnet. That is the limit on nodes running at once.

Staging and prod reach the lake through private endpoints. Dev uses service endpoints, which cost nothing.

## Storage access

The storage account has shared keys turned off and denies public traffic. Unity Catalog reaches it through the managed identity of an access connector, so there is no secret to store or rotate.

## Environments

Each environment has its own workspace, catalog, storage account and state file. They share one metastore, because Azure Databricks allows one per region. Catalogs are bound to their own workspace, so the dev workspace cannot open `prod`.

## Known limits

- **One Terraform root creates the workspace and configures it.** That is simple to follow, but the Databricks provider then depends on a resource from the same run. A larger platform should split this into two states.
- **The workspace UI is on the public internet**, protected by Entra ID. Front-end Private Link would close it, but needs a hub network and DNS that this repository does not have.
- **Outbound traffic is not filtered.** A firewall with a route table would replace the NAT gateway where that is required.
- **Silver reads all of bronze on each run.** That is fine for this volume. At scale, read only new rows, for example with the change data feed.
- **Serverless compute does not use the VNet.** To reach the lake from it, add a network connectivity configuration.
