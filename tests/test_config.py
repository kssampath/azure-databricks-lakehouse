import re
from pathlib import Path

import pytest

from src.config import GovernanceConfig, load_config

ROOT = Path(__file__).parents[1]
AZURE_ENVIRONMENTS = ["dev", "staging", "prod"]


@pytest.mark.parametrize("environment", [*AZURE_ENVIRONMENTS, "free"])
def test_config_loads(environment):
    config = load_config(environment, ROOT)

    assert config.internal("t") == f"{config.catalog}.sales_internal.t"
    assert config.published("t") == f"{config.catalog}.sales.t"
    assert config.volume_path("landing", "orders") == (
        f"/Volumes/{config.catalog}/sales_internal/landing/orders"
    )


@pytest.mark.parametrize("environment", AZURE_ENVIRONMENTS)
def test_config_matches_terraform(environment):
    """Terraform creates what the pipeline uses, so the names must agree."""
    config = load_config(environment, ROOT)
    tfvars = ROOT / "terraform" / "environments" / environment / f"{environment}.tfvars"
    text = tfvars.read_text(encoding="utf-8")

    assert re.search(rf'^catalog_name\s*= "{config.catalog}"$', text, re.M)
    for name in (config.internal_schema, config.published_schema, "landing", "checkpoints"):
        assert re.search(rf"^  {name} = {{$", text, re.M)


def test_prod_is_strict():
    config = load_config("prod", ROOT)

    assert config.governance.enabled
    assert not config.seed_sample_data
    assert not config.manage_schemas


def test_unsafe_group_name_is_rejected():
    with pytest.raises(ValueError, match="Invalid group name"):
        GovernanceConfig(True, "x') OR TRUE --", "pii", {"north": "sales-north"})
