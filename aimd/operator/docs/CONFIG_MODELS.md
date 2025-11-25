# Configuration Models Reference

This document provides a comprehensive reference for all Pydantic configuration models in the oculus-operator.

## Table of Contents

- [Base Classes](#base-classes)
- [Mimir Models](#mimir-models)
- [Loki Models](#loki-models)
- [Tempo Models](#tempo-models)
- [Grafana Models](#grafana-models)
- [Traefik Models](#traefik-models)
- [Consul Models](#consul-models)
- [Validation](#validation)
- [Serialization](#serialization)

## Model Hierarchy

```
BaseConfig
├── Common
│   ├── MimirServerConfig
│   ├── LokiServerConfig
│   └── TempoServerConfig
├── Mimir
│   ├── MimirDistributorFullConfig
│   ├── MimirIngesterFullConfig
│   ├── MimirQuerierFullConfig
│   ├── MimirQueryFrontendFullConfig
│   ├── MimirStoreGatewayFullConfig
│   └── MimirCompactorFullConfig
├── Loki
│   ├── LokiDistributorFullConfig
│   ├── LokiIngesterFullConfig
│   ├── LokiQuerierFullConfig
│   ├── LokiQueryFrontendFullConfig
│   └── LokiCompactorFullConfig
├── Tempo
│   ├── TempoDistributorFullConfig
│   ├── TempoIngesterFullConfig
│   ├── TempoQuerierFullConfig
│   └── TempoCompactorFullConfig
├── Grafana
│   ├── GrafanaFullConfig
│   └── GrafanaDatasourcesConfig
├── Traefik
│   ├── TraefikStaticConfig
│   └── TraefikDynamicConfig
└── Consul
    └── ConsulServerConfig
```

## Base Classes

### BaseConfig

All configuration models inherit from `BaseConfig`:

```python
from oculus_operator.configs.base import BaseConfig

class BaseConfig(BaseModel):
    """Base configuration class for all components."""
    
    model_config = ConfigDict(
        populate_by_name=True,      # Accept both snake_case and camelCase
        use_enum_values=True,        # Use enum values instead of enum objects
        validate_default=True,       # Validate default values
        extra="forbid",              # Reject extra fields
    )
    
    def to_yaml(self) -> str:
        """Serialize to YAML format."""
    
    def to_dict(self) -> dict:
        """Serialize to dictionary, excluding None values."""
```

### LogLevel

```python
from oculus_operator.configs.base import LogLevel

class LogLevel(str, Enum):
    """Standard log levels for all components."""
    DEBUG = "debug"
    INFO = "info"
    WARN = "warn"
    ERROR = "error"
```

## Mimir Models

### MimirServerConfig

Basic server configuration for all Mimir components:

```python
class MimirServerConfig(BaseConfig):
    """Server configuration for Mimir components."""
    
    http_listen_port: int = 8080
    grpc_listen_port: int = 9095
    log_level: LogLevel = LogLevel.INFO
```

### MimirDistributorFullConfig

Complete configuration for Mimir distributor:

```python
class MimirDistributorFullConfig(BaseConfig):
    """Complete Mimir Distributor configuration."""
    
    target: Literal["distributor"] = "distributor"
    server: MimirServerConfig = Field(default_factory=MimirServerConfig)
    activity_tracker: MimirActivityTrackerConfig
    distributor: MimirDistributorSettings
    multitenancy_enabled: bool = True
    common: MimirCommonConfig
    limits: MimirLimitsConfig
    
    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        multitenancy_enabled: bool,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
    ) -> "MimirDistributorFullConfig":
        """Create config from OculusSpec parameters."""
        ...
```

### MimirLimitsConfig

Rate and resource limits for Mimir:

```python
class MimirLimitsConfig(BaseConfig):
    """Limits configuration for Mimir."""
    
    ingestion_rate: int = Field(default=10000, ge=1)
    ingestion_burst_size: int = Field(default=200000, ge=1)
    max_global_series_per_user: int = Field(default=0, ge=0)
    max_global_series_per_metric: int = Field(default=0, ge=0)
    
    @field_validator("ingestion_burst_size")
    @classmethod
    def burst_must_be_gte_rate(cls, v: int, info) -> int:
        """Validate burst >= rate."""
        rate = info.data.get("ingestion_rate", 10000)
        if v < rate:
            raise ValueError(f"burst ({v}) must be >= rate ({rate})")
        return v
```

## Loki Models

### LokiSchemaEntry

Schema configuration for Loki index:

```python
class LokiSchemaEntry(BaseConfig):
    """Single schema entry for Loki index configuration."""
    
    from_date: str = Field(alias="from")  # Date in YYYY-MM-DD format
    store: Literal["tsdb", "boltdb-shipper"] = "tsdb"
    object_store: Literal["s3", "gcs", "azure"] = "s3"
    schema: Literal["v11", "v12", "v13"] = "v13"
    index: LokiIndexConfig
    
    @field_validator("from_date")
    @classmethod
    def validate_date_format(cls, v: str) -> str:
        """Validate date is in YYYY-MM-DD format."""
        ...
```

### LokiDistributorFullConfig

Complete configuration for Loki distributor:

```python
class LokiDistributorFullConfig(BaseConfig):
    """Complete Loki Distributor configuration."""
    
    target: Literal["distributor"] = "distributor"
    server: LokiServerConfig
    auth_enabled: bool = True
    distributor: LokiDistributorSettings
    common: LokiCommonConfig
    schema_config: LokiSchemaConfig
    limits_config: LokiLimitsConfig
    
    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        auth_enabled: bool,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
    ) -> "LokiDistributorFullConfig":
        """Create config from OculusSpec parameters."""
        ...
```

## Tempo Models

### TempoReceiverConfig

Receiver configuration for trace ingestion:

```python
class TempoOTLPConfig(BaseConfig):
    """OTLP receiver configuration."""
    
    protocols: TempoOTLPProtocolsConfig = Field(
        default_factory=TempoOTLPProtocolsConfig
    )

class TempoReceiverConfig(BaseConfig):
    """Complete receiver configuration."""
    
    otlp: Optional[TempoOTLPConfig] = Field(default=None)
    jaeger: Optional[TempoJaegerConfig] = Field(default=None)
    zipkin: Optional[TempoZipkinConfig] = Field(default=None)
```

### TempoDistributorFullConfig

Complete configuration for Tempo distributor:

```python
class TempoDistributorFullConfig(BaseConfig):
    """Complete Tempo Distributor configuration."""
    
    target: Literal["distributor"] = "distributor"
    server: TempoServerConfig
    distributor: TempoDistributorSettings
    memberlist: TempoMemberlistConfig
    storage: TempoStorageConfig
    metrics_generator: Optional[TempoMetricsGeneratorConfig]
    
    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
        enable_metrics_generator: bool = True,
    ) -> "TempoDistributorFullConfig":
        """Create config from OculusSpec parameters."""
        ...
```

## Grafana Models

### GrafanaFullConfig

Complete Grafana server configuration (outputs INI format):

```python
class GrafanaFullConfig(BaseConfig):
    """Complete Grafana server configuration."""
    
    paths: GrafanaPathsConfig
    server: GrafanaServerConfig
    database: GrafanaDatabaseConfig
    security: GrafanaSecurityConfig
    users: GrafanaUsersConfig
    auth_anonymous: GrafanaAuthAnonymousConfig
    
    def to_ini(self) -> str:
        """Serialize to INI format for grafana.ini."""
        ...
    
    @classmethod
    def from_oculus_spec(
        cls,
        domain: str = "localhost",
        enable_anonymous: bool = True,
    ) -> "GrafanaFullConfig":
        """Create config from OculusSpec parameters."""
        ...
```

### GrafanaDatasourcesConfig

Datasource provisioning configuration:

```python
class GrafanaDatasourcesConfig(BaseConfig):
    """Grafana datasources provisioning configuration."""
    
    apiVersion: int = 1
    datasources: List[GrafanaDatasourceConfig]
    
    @classmethod
    def for_namespace(
        cls,
        namespace: str,
        multitenancy_enabled: bool = True,
        default_tenant: str = "default",
    ) -> "GrafanaDatasourcesConfig":
        """Create datasources config for a namespace."""
        # Automatically creates Mimir, Loki, Tempo datasources
        # with correlations (traces→logs→metrics)
        ...
```

## Traefik Models

### TraefikStaticConfig

Static configuration for Traefik (entrypoints, TLS, metrics):

```python
class TraefikStaticConfig(BaseConfig):
    """Complete Traefik static configuration."""
    
    entryPoints: Dict[str, TraefikEntryPointConfig] = Field(
        default_factory=dict
    )
    providers: TraefikProvidersConfig
    ping: TraefikPingConfig
    log: TraefikLogConfig
    accessLog: Optional[TraefikAccessLogConfig] = Field(default=None)
    metrics: Optional[TraefikMetricsConfig] = Field(default=None)
    tls: Optional[TraefikTLSConfig] = Field(default=None)
    
    @classmethod
    def from_oculus_spec(
        cls,
        enable_metrics: bool = True,
        enable_access_log: bool = True,
        mtls_enabled: bool = False,
        mtls_client_auth: str = "RequireAndVerifyClientCert",
        mtls_ca_path: Optional[str] = None,
        mtls_cert_path: Optional[str] = None,
        mtls_key_path: Optional[str] = None,
    ) -> "TraefikStaticConfig":
        """Create static config from OculusSpec parameters."""
        ...
```

### TraefikDynamicConfig

Dynamic configuration for Traefik (routers, services, middlewares):

```python
class TraefikDynamicConfig(BaseConfig):
    """Complete Traefik dynamic configuration."""
    
    http: TraefikHTTPConfig = Field(default_factory=TraefikHTTPConfig)
    
    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        mimir_enabled: bool = True,
        loki_enabled: bool = True,
        tempo_enabled: bool = True,
        default_tenant: str = "default",
        enable_compression: bool = True,
        rate_limit_enabled: bool = False,
        rate_limit_average: Optional[int] = None,
        rate_limit_burst: Optional[int] = None,
        health_check_enabled: bool = True,
        health_check_path: str = "/ready",
        health_check_interval: str = "10s",
        health_check_timeout: str = "3s",
    ) -> "TraefikDynamicConfig":
        """Create dynamic config from OculusSpec parameters."""
        # Automatically generates routes for all components
        ...
```

## Consul Models

### ConsulServerConfig

Complete Consul server configuration (outputs JSON format):

```python
class ConsulServerConfig(BaseConfig):
    """Complete Consul server configuration."""
    
    # Metadata (not serialized)
    namespace: str = Field(..., exclude=True)
    
    # Core settings
    datacenter: str = Field(default="oculus")
    data_dir: str = Field(default="/consul/data")
    log_level: str = Field(default="INFO")
    server: bool = Field(default=True)
    
    # Networking
    client_addr: str = Field(default="0.0.0.0")
    bind_addr: str = Field(default="0.0.0.0")
    
    # Cluster settings
    bootstrap_expect: int = Field(default=3, ge=1, le=9)
    retry_join: List[str] = Field(default_factory=list)
    
    # Feature configurations
    ui_config: ConsulUIConfig
    connect: ConsulConnectConfig
    ports: ConsulPortsConfig
    acl: ConsulACLConfig
    telemetry: Optional[ConsulTelemetryConfig] = Field(default=None)
    
    def to_json(self) -> str:
        """Serialize to JSON format for Consul config file."""
        ...
    
    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        replicas: int = 3,
        datacenter: str = "oculus",
        acl_enabled: bool = False,
        enable_telemetry: bool = True,
    ) -> "ConsulServerConfig":
        """Create config from OculusSpec parameters."""
        # Automatically generates retry_join with namespace-aware DNS
        ...
```

### ConsulPortsConfig

Port configuration with uniqueness validation:

```python
class ConsulPortsConfig(BaseConfig):
    """Consul port configuration."""
    
    grpc: int = Field(default=8502, ge=1, le=65535)
    http: int = Field(default=8500, ge=1, le=65535)
    dns: int = Field(default=8600, ge=1, le=65535)
    server: int = Field(default=8300, ge=1, le=65535)
    serf_lan: int = Field(default=8301, ge=1, le=65535)
    serf_wan: int = Field(default=8302, ge=1, le=65535)
    
    @model_validator(mode="after")
    def validate_unique_ports(self) -> Self:
        """Ensure all ports are unique."""
        ...
```

## Validation

### Field Validators

Field validators run on individual fields:

```python
@field_validator("ingestion_burst_size")
@classmethod
def burst_must_be_gte_rate(cls, v: int, info) -> int:
    """Validate burst >= rate."""
    rate = info.data.get("ingestion_rate", 10000)
    if v < rate:
        raise ValueError(f"burst must be >= rate")
    return v
```

### Model Validators

Model validators run on the entire model:

```python
@model_validator(mode="after")
def validate_heartbeat(self) -> Self:
    """Validate heartbeat timeout > period."""
    if self.timeout <= self.period:
        raise ValueError("timeout must be > period")
    return self
```

### Custom Validators

Reusable validators in `configs/validators.py`:

```python
from oculus_operator.configs.validators import (
    validate_duration,
    validate_size,
    validate_service_reference,
)

# Validate duration strings (e.g., "5m", "1h", "30s")
validate_duration("5m", "retention_period")

# Validate size strings (e.g., "100MB", "1GB")
validate_size("1GB", "max_chunk_size")

# Validate Kubernetes service references
validate_service_reference(
    "service.namespace.svc.cluster.local:8080",
    "default",
    "consul_host"
)
```

## Serialization

### To YAML

Most components use YAML format:

```python
config = MimirDistributorFullConfig.from_oculus_spec(...)
yaml_string = config.to_yaml()
```

### To Dictionary

For programmatic access:

```python
config = MimirDistributorFullConfig.from_oculus_spec(...)
data = config.to_dict()  # Excludes None values
```

### To INI (Grafana only)

Grafana uses INI format:

```python
config = GrafanaFullConfig.from_oculus_spec(...)
ini_string = config.to_ini()
```

### To JSON (Consul only)

Consul uses JSON format:

```python
config = ConsulServerConfig.from_oculus_spec(...)
json_string = config.to_json()
```

## Example Usage

### Complete Workflow

```python
from oculus_operator.models import OculusSpec
from oculus_operator.renderers import (
    MimirRenderer,
    LokiRenderer,
    TempoRenderer,
    GrafanaRenderer,
    TraefikRenderer,
    ConsulRenderer,
)

# Parse CRD spec
spec = OculusSpec.model_validate(crd_data["spec"])

# Create renderers
mimir_renderer = MimirRenderer("oculus", spec)
loki_renderer = LokiRenderer("oculus", spec)
tempo_renderer = TempoRenderer("oculus", spec)
grafana_renderer = GrafanaRenderer("oculus", spec)
traefik_renderer = TraefikRenderer("oculus", spec)
consul_renderer = ConsulRenderer("oculus", spec)

# Generate configurations
mimir_dist_config = mimir_renderer.render("distributor")
loki_dist_config = loki_renderer.render("distributor")
tempo_dist_config = tempo_renderer.render("distributor")
grafana_server_config = grafana_renderer.render("server")
grafana_datasources = grafana_renderer.render("datasources")
traefik_static = traefik_renderer.render("static")
traefik_dynamic = traefik_renderer.render("dynamic")
consul_server = consul_renderer.render("server")
```

## See Also

- [Pydantic Migration Guide](PYDANTIC_MIGRATION.md)
- [Renderer Usage Guide](RENDERERS.md)
- [Extending Guide](EXTENDING.md)
- Implementation summaries in `feature_planning/pydantic/`

