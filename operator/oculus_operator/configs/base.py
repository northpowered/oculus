"""Base configuration classes and common types."""

from enum import Enum
from typing import Any
from pydantic import BaseModel, ConfigDict
import yaml


class LogLevel(str, Enum):
    """Log level enumeration."""

    DEBUG = "debug"
    INFO = "info"
    WARN = "warn"
    ERROR = "error"


class BaseConfig(BaseModel):
    """Base class for all configuration models."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
        validate_default=True,
        extra="forbid",
    )

    def to_yaml(self) -> str:
        """Serialize to YAML string."""
        return yaml.dump(
            self.model_dump(exclude_none=True, by_alias=True),
            default_flow_style=False,
            sort_keys=False,
            allow_unicode=True,
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return self.model_dump(exclude_none=True, by_alias=False)

