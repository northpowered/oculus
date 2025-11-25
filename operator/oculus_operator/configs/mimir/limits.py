"""Mimir limits configuration."""

from typing import Optional
from pydantic import Field, field_validator
from oculus_operator.configs.base import BaseConfig


class MimirLimitsConfig(BaseConfig):
    """Mimir limits configuration."""

    # Ingestion limits
    ingestion_rate: int = Field(default=10000, ge=0)
    ingestion_burst_size: int = Field(default=20000, ge=0)

    # Series limits
    max_global_series_per_user: int = Field(default=150000, ge=0)
    max_global_series_per_metric: int = Field(default=20000, ge=0)

    # Query limits
    max_query_parallelism: Optional[int] = Field(default=None, ge=1)
    max_cache_freshness: Optional[str] = Field(default=None)

    # Compactor limits
    compactor_blocks_retention_period: Optional[str] = Field(default=None)

    @field_validator("ingestion_burst_size")
    @classmethod
    def validate_burst_size(cls, v: int, info) -> int:
        """Ensure burst size is >= ingestion rate."""
        rate = info.data.get("ingestion_rate", 10000)
        if v < rate:
            raise ValueError("ingestion_burst_size must be >= ingestion_rate")
        return v

