"""Load and check the settings in config/<env>.yml."""

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

# Table and group names end up in SQL text, so only plain names are accepted.
_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_GROUP = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.-]*$")


@dataclass(frozen=True)
class GovernanceConfig:
    enabled: bool
    exempt_group: str
    pii_group: str
    region_groups: dict[str, str]

    def __post_init__(self) -> None:
        for group in (self.exempt_group, self.pii_group, *self.region_groups.values()):
            if not _GROUP.match(group):
                raise ValueError(f"Invalid group name: {group!r}")
        for region in self.region_groups:
            if not _IDENTIFIER.match(region):
                raise ValueError(f"Invalid region: {region!r}")


@dataclass(frozen=True)
class PipelineConfig:
    environment: str
    catalog: str
    internal_schema: str
    published_schema: str
    max_quarantine_rate: float
    seed_sample_data: bool
    manage_schemas: bool
    governance: GovernanceConfig

    def __post_init__(self) -> None:
        for name in (self.catalog, self.internal_schema, self.published_schema):
            if not _IDENTIFIER.match(name):
                raise ValueError(f"Invalid catalog or schema name: {name!r}")
        if not 0 <= self.max_quarantine_rate <= 1:
            raise ValueError("max_quarantine_rate must be between 0 and 1")

    def internal(self, table: str) -> str:
        """Full name of a bronze or silver table."""
        return f"{self.catalog}.{self.internal_schema}.{table}"

    def published(self, table: str) -> str:
        """Full name of a gold table."""
        return f"{self.catalog}.{self.published_schema}.{table}"

    def volume_path(self, volume: str, *parts: str) -> str:
        """Path inside a Unity Catalog volume."""
        return "/".join(["/Volumes", self.catalog, self.internal_schema, volume, *parts])


def load_config(environment: str, root: str | Path) -> PipelineConfig:
    """Read config/<environment>.yml below the project root."""
    path = Path(root) / "config" / f"{environment}.yml"
    values = yaml.safe_load(path.read_text(encoding="utf-8"))
    governance = GovernanceConfig(**values.pop("governance"))
    return PipelineConfig(environment=environment, governance=governance, **values)
