"""Loki limits configuration."""

from typing import Optional
from pydantic import Field, field_validator
import re
from oculus_operator.configs.base import BaseConfig


class LokiLimitsConfig(BaseConfig):
    """Loki limits configuration."""

    # Sample rejection
    reject_old_samples: bool = Field(default=True)
    reject_old_samples_max_age: str = Field(default="168h")

    # Ingestion limits
    ingestion_rate_mb: int = Field(default=16, ge=1)
    ingestion_burst_size_mb: int = Field(default=32, ge=1)

    # Stream limits
    per_stream_rate_limit: str = Field(default="3MB")
    per_stream_rate_limit_burst: str = Field(default="15MB")
    max_streams_per_user: Optional[int] = Field(default=None)
    max_line_size: Optional[str] = Field(default=None)

    # Query limits
    max_query_length: Optional[str] = Field(default=None)
    max_query_parallelism: Optional[int] = Field(default=None)
    max_query_series: Optional[int] = Field(default=None)

    @field_validator("reject_old_samples_max_age", "max_query_length")
    @classmethod
    def validate_duration(cls, v: Optional[str]) -> Optional[str]:
        """Validate duration format (e.g., 168h, 24h, 60m)."""
        if v is None:
            return v
        if not re.match(r"^\d+[smhd]$", v):
            raise ValueError("Duration must be in format: 168h, 24h, 60m, etc.")
        return v

    @field_validator("per_stream_rate_limit", "per_stream_rate_limit_burst", "max_line_size")
    @classmethod
    def validate_size(cls, v: Optional[str]) -> Optional[str]:
        """Validate size format (e.g., 3MB, 15MB, 256KB)."""
        if v is None:
            return v
        if not re.match(r"^\d+[KMGTP]?B$", v):
            raise ValueError("Size must be in format: 3MB, 256KB, 1GB, etc.")
        return v

