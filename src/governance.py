"""SQL for the row filter and column mask on the gold tables.

These functions only build text, so they can be tested without a workspace.
PipelineConfig has already checked every name that is used here.
"""

from src.config import PipelineConfig


def region_filter_sql(config: PipelineConfig) -> str:
    """Function that decides which regions the current user may see."""
    rules = config.governance
    cases = "\n".join(
        f"    WHEN region = '{region}' THEN is_account_group_member('{group}')"
        for region, group in sorted(rules.region_groups.items())
    )
    return (
        f"CREATE OR REPLACE FUNCTION {config.published('region_filter')}(region STRING)\n"
        "RETURNS BOOLEAN\n"
        "RETURN CASE\n"
        f"    WHEN is_account_group_member('{rules.exempt_group}') THEN TRUE\n"
        f"{cases}\n"
        "    ELSE FALSE\n"
        "END"
    )


def email_mask_sql(config: PipelineConfig) -> str:
    """Function that hides the local part of an email address."""
    return (
        f"CREATE OR REPLACE FUNCTION {config.published('email_mask')}(email STRING)\n"
        "RETURNS STRING\n"
        "RETURN CASE\n"
        f"    WHEN is_account_group_member('{config.governance.pii_group}') THEN email\n"
        "    ELSE regexp_replace(email, '^[^@]+', '***')\n"
        "END"
    )


def policy_statements(config: PipelineConfig) -> list[str]:
    """All statements, in the order in which they must run."""
    if not config.governance.enabled:
        return []
    row_filter = config.published("region_filter")
    summary = config.published("customer_summary")
    revenue = config.published("daily_revenue")
    return [
        region_filter_sql(config),
        email_mask_sql(config),
        f"ALTER TABLE {summary} SET ROW FILTER {row_filter} ON (region)",
        f"ALTER TABLE {revenue} SET ROW FILTER {row_filter} ON (region)",
        f"ALTER TABLE {summary} ALTER COLUMN email SET MASK {config.published('email_mask')}",
    ]
