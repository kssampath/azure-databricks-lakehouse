# ADR 0001: Unity Catalog instead of the Hive metastore

**Status:** accepted

## Context

The platform has three workspaces. Analysts must see gold tables only, regional teams must see their own region only, and email addresses must be hidden from most people.

## Options

**Hive metastore per workspace, with mounts.** Many teams know it, and it needs no account-level setup. But each workspace has its own metastore, so every grant is made three times. A mount gives everyone in the workspace the rights of the identity behind it, so anyone who knows the path can go around the table permissions. It has no row filters or column masks, which leaves a view per audience.

**Unity Catalog.** Grants are made once and hold in every workspace. Files are covered too, through external locations and volumes. Row filters, column masks, lineage and audit logs are built in.

## Decision

Use Unity Catalog, with one catalog per environment. Tables are managed, not external, because only Databricks writes them. That lets Databricks handle file layout and cleanup.

The deciding point was the path problem. Table permissions that can be bypassed through storage are not a control.

## What it costs us

- **Account-level setup.** A metastore, synced groups and metastore privileges must exist before Terraform can run, so another team may be involved.
- **Compute limits.** Clusters must use standard or dedicated access mode. Old jobs that rely on RDDs or init scripts may need changes.
- **A shared metastore.** Dev and prod sit in the same one, so catalogs are bound to workspaces to keep them apart. A missed binding would expose prod to dev.
- **Dropping a managed table deletes its data** once the recovery period has passed. `force_destroy` is off in staging and prod for that reason.

## When to look at this again

If another engine has to write to these tables directly, external tables become the better choice for them.
