"""Mimir Distributor configuration."""

from typing import Literal, Optional
from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.mimir.common import (
    MimirServerConfig,
    MimirActivityTrackerConfig,
    MimirDistributorRingConfig,
    MimirIngesterRingConfig,
    MimirKVStoreConfig,
    MimirConsulConfig,
)
from oculus_operator.configs.mimir.storage import MimirCommonConfig, MimirS3Config, MimirStorageConfig
from oculus_operator.configs.mimir.limits import MimirLimitsConfig


class MimirDistributorPoolConfig(BaseConfig):
    """Distributor pool configuration."""

    health_check_ingesters: bool = Field(default=True)


class MimirDistributorSettings(BaseConfig):
    """Distributor-specific settings."""

    pool: MimirDistributorPoolConfig = Field(default_factory=MimirDistributorPoolConfig)
    ring: MimirDistributorRingConfig


class MimirIngesterRefConfig(BaseConfig):
    """Ingester reference config for Distributor to find ingesters."""

    ring: MimirIngesterRingConfig


class MimirDistributorFullConfig(BaseConfig):
    """Complete Mimir Distributor configuration."""

    # Metadata
    namespace: str = Field(..., exclude=True)  # Used for computed fields, not serialized

    target: Literal["distributor"] = "distributor"

    server: MimirServerConfig = Field(default_factory=MimirServerConfig)
    activity_tracker: MimirActivityTrackerConfig = Field(
        default_factory=MimirActivityTrackerConfig
    )

    distributor: MimirDistributorSettings
    
    # Ingester ring config - REQUIRED for distributor to find ingesters
    ingester: MimirIngesterRefConfig

    multitenancy_enabled: bool = Field(default=True)

    common: MimirCommonConfig
    limits: MimirLimitsConfig = Field(default_factory=MimirLimitsConfig)

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        multitenancy_enabled: bool,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
        replicas: int = 3,
    ) -> "MimirDistributorFullConfig":
        """Create config from OculusSpec parameters."""
        consul_host = f"consul.{namespace}.svc.cluster.local:8500"

        return cls(
            namespace=namespace,
            multitenancy_enabled=multitenancy_enabled,
            distributor=MimirDistributorSettings(
                ring=MimirDistributorRingConfig(
                    kvstore=MimirKVStoreConfig(
                        store="consul",
                        consul=MimirConsulConfig(host=consul_host),
                    ),
                ),
            ),
            # Ingester ring config - distributor uses this to find ingesters
            ingester=MimirIngesterRefConfig(
                ring=MimirIngesterRingConfig(
                    kvstore=MimirKVStoreConfig(
                        store="consul",
                        consul=MimirConsulConfig(host=consul_host),
                    ),
                    replication_factor=replicas,
                ),
            ),
            common=MimirCommonConfig(
                storage=MimirStorageConfig(
                    backend="s3",
                    s3=MimirS3Config(
                        endpoint=s3_endpoint or "${S3_ENDPOINT}",
                        bucket_name=bucket_name or "${MIMIR_BUCKET_NAME:-mimir-data}",
                        region=s3_region or "${S3_REGION:-us-east-1}",
                    ),
                ),
            ),
        )

