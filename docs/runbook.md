# Runbook

## Turn on the deploy workflow

1. Run `scripts/bootstrap_state.sh`.
2. Make the repository private, or keep plans out of artifacts. Terraform plans show infrastructure details.
3. Create an Entra ID app per environment, with the rights listed in the README.
4. Add two federated credentials to each app, for the subjects `repo:kssampath/azure-databricks-lakehouse:environment:<env>-plan` and `...:environment:<env>`.
5. Create six GitHub environments: `dev`, `staging`, `prod`, and the same names with `-plan`. Give each the variables `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID`.
6. Add required reviewers to `prod`. **Without them, prod deploys with no approval.**
7. Set the repository variable `DEPLOY_ENABLED` to `true`.

## When something fails

| Symptom | Likely cause | What to do |
| --- | --- | --- |
| Silver fails with `QualityGateError` | The source file changed | Group `quarantine_orders` by `_error`. Fix the source, or raise the limit in `config/` if the rows are fine |
| Cluster does not start | VM quota, or no free IPs in the subnets | Read the cluster event log. Request quota, or lower `max_workers` |
| Cluster starts, then loses the control plane | Outbound traffic is blocked | Check the NAT gateway, route tables and NSG |
| `PERMISSION_DENIED` on a table | Missing `USE CATALOG`, `USE SCHEMA` or `SELECT` | Run `SHOW GRANTS`, then fix the tfvars. A grant made by hand is removed on the next apply |
| 403 from storage | Missing role on the access connector, or the storage firewall | Check the role assignment and the network rules |
| Gold tables look empty | The row filter hides every row | Check that the user is in a `sales-*` group |
| `MERGE` reports multiple matching source rows | The source has duplicate keys | Pass it through `keep_latest` first |
| `state blob is already locked` | Another run is active, or one crashed | Wait. If it crashed, run `terraform force-unlock <id>` |

## Undo a release

- **Code:** revert the commit and let the workflow deploy it.
- **Data:** find the version with `DESCRIBE HISTORY`, then run `RESTORE TABLE <table> TO VERSION AS OF <n>`. After restoring silver, run the gold task again.
