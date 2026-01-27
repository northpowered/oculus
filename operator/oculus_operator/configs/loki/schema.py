"""Loki schema configuration models."""

from typing import Literal
from pydantic import Field, ConfigDict
from oculus_operator.configs.base import BaseConfig


class LokiIndexConfig(BaseConfig):
    """Index configuration for Loki schema."""

    prefix: str = Field(default="index_")
    period: str = Field(default="24h")


class LokiSchemaEntry(BaseConfig):
    """Single schema configuration entry."""

    # Note: 'from' is a reserved keyword, using alias
    from_date: str = Field(alias="from")
    store: Literal["tsdb", "boltdb-shipper"] = Field(default="tsdb")
    object_store: Literal["s3", "gcs", "azure", "filesystem"] = Field(default="s3")
    schema_version: Literal["v11", "v12", "v13"] = Field(default="v13", alias="schema")
    index: LokiIndexConfig = Field(default_factory=LokiIndexConfig)

    model_config = ConfigDict(
        populate_by_name=True,
        extra="forbid",
        use_enum_values=True,
    )


class LokiSchemaConfig(BaseConfig):
    """Schema configuration for Loki."""

    configs: list[LokiSchemaEntry] = Field(default_factory=list)

    @classmethod
    def default_schema(cls) -> "LokiSchemaConfig":
        """Create default schema configuration."""
        return cls(
            configs=[
                LokiSchemaEntry(
                    from_date="2020-10-24",
                    store="tsdb",
                    object_store="s3",
                    schema_version="v13",
                    index=LokiIndexConfig(prefix="index_", period="24h"),
                )
            ]
        )

