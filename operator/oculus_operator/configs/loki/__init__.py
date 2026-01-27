"""Loki configuration models."""

from oculus_operator.configs.loki.common import (
    LokiServerConfig,
    LokiConsulConfig,
    LokiKVStoreConfig,
    LokiRingConfig,
    LokiS3StorageConfig,
    LokiCommonStorageConfig,
    LokiCommonConfig,
)
from oculus_operator.configs.loki.storage import (
    LokiS3Config,
    LokiStorageConfig,
    LokiTSDBShipperConfig,
    LokiFilesystemConfig,
)
from oculus_operator.configs.loki.schema import (
    LokiSchemaConfig,
    LokiSchemaEntry,
    LokiIndexConfig,
)
from oculus_operator.configs.loki.limits import LokiLimitsConfig
from oculus_operator.configs.loki.distributor import LokiDistributorFullConfig
from oculus_operator.configs.loki.ingester import LokiIngesterFullConfig
from oculus_operator.configs.loki.querier import LokiQuerierFullConfig
from oculus_operator.configs.loki.query_frontend import LokiQueryFrontendFullConfig
from oculus_operator.configs.loki.compactor import LokiCompactorFullConfig

__all__ = [
    # Common
    "LokiServerConfig",
    "LokiConsulConfig",
    "LokiKVStoreConfig",
    "LokiRingConfig",
    "LokiS3StorageConfig",
    "LokiCommonStorageConfig",
    "LokiCommonConfig",
    # Storage
    "LokiS3Config",
    "LokiStorageConfig",
    "LokiTSDBShipperConfig",
    "LokiFilesystemConfig",
    # Schema
    "LokiSchemaConfig",
    "LokiSchemaEntry",
    "LokiIndexConfig",
    # Limits
    "LokiLimitsConfig",
    # Component configs
    "LokiDistributorFullConfig",
    "LokiIngesterFullConfig",
    "LokiQuerierFullConfig",
    "LokiQueryFrontendFullConfig",
    "LokiCompactorFullConfig",
]

