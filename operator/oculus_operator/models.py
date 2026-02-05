"""
Pydantic models for Oculus operator resource validation.
"""

from typing import Optional, Dict, Any, List, Literal
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict
import re


class ComponentS3Config(BaseModel):
    """Per-component S3 storage configuration."""

    model_config = ConfigDict(populate_by_name=True)

    bucket: str = Field(..., description="S3 bucket name")
    endpoint: Optional[str] = Field(
        None, description="S3 endpoint URL (overrides global)"
    )
    region: Optional[str] = Field(None, description="S3 region (overrides global)")
    force_path_style: Optional[bool] = Field(
        None,
        alias="forcePathStyle",
        description="Use path-style addressing (overrides global)",
    )


class S3StorageConfig(BaseModel):
    """S3 storage configuration."""

    model_config = ConfigDict(
        populate_by_name=True,  # Accept both alias and field name
        alias_generator=None,  # We'll use explicit aliases
    )

    endpoint: str = Field(..., description="S3 endpoint URL (global default)")
    region: str = Field(default="us-east-1", description="S3 region (global default)")
    bucket_name: Optional[str] = Field(
        None,
        alias="bucketName",
        description="Global default bucket name (optional if using per-component buckets)"
    )
    force_path_style: bool = Field(
        default=False,
        alias="forcePathStyle",
        description="Use path-style addressing (global default)",
    )
    access_key_id: Optional[str] = Field(
        None, alias="accessKeyId", description="S3 access key ID"
    )
    secret_access_key: Optional[str] = Field(
        None, alias="secretAccessKey", description="S3 secret access key"
    )

    # Per-component bucket configuration
    components: Optional[Dict[str, ComponentS3Config]] = Field(
        None, description="Per-component S3 bucket configuration"
    )


class StorageConfig(BaseModel):
    """Storage configuration."""

    model_config = ConfigDict(populate_by_name=True)

    backend: str = Field(default="s3", description="Storage backend type")
    s3: S3StorageConfig = Field(..., description="S3 configuration (required)")


class ResourceRequests(BaseModel):
    """Resource requests configuration."""

    model_config = ConfigDict(populate_by_name=True)

    cpu: Optional[str] = Field(None, description="CPU request")
    memory: Optional[str] = Field(None, description="Memory request")


class ResourceLimits(BaseModel):
    """Resource limits configuration."""

    model_config = ConfigDict(populate_by_name=True)

    cpu: Optional[str] = Field(None, description="CPU limit")
    memory: Optional[str] = Field(None, description="Memory limit")


class ResourceConfig(BaseModel):
    """Complete resource configuration (requests and limits)."""

    model_config = ConfigDict(populate_by_name=True)

    requests: Optional[ResourceRequests] = Field(None, description="Resource requests")
    limits: Optional[ResourceLimits] = Field(None, description="Resource limits")


class HPASpec(BaseModel):
    """Horizontal Pod Autoscaler configuration."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(default=False, description="Enable HPA")
    min_replicas: int = Field(
        default=1, ge=1, alias="minReplicas", description="Minimum replicas"
    )
    max_replicas: int = Field(
        default=10, ge=1, le=100, alias="maxReplicas", description="Maximum replicas"
    )
    target_cpu_utilization: Optional[int] = Field(
        None,
        ge=1,
        le=100,
        alias="targetCpuUtilization",
        description="Target CPU utilization percentage",
    )
    target_memory_utilization: Optional[int] = Field(
        None,
        ge=1,
        le=100,
        alias="targetMemoryUtilization",
        description="Target memory utilization percentage",
    )


class PersistenceConfig(BaseModel):
    """Persistent volume configuration."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(default=False, description="Enable persistent storage")
    storage_class: Optional[str] = Field(
        None,
        alias="storageClass",
        description="Storage class name (uses cluster default if not specified)",
    )
    size: str = Field(default="10Gi", description="Storage size (e.g., 10Gi, 100Gi)")
    access_modes: List[str] = Field(
        default=["ReadWriteOnce"],
        alias="accessModes",
        description="Access modes (ReadWriteOnce, ReadOnlyMany, ReadWriteMany)",
    )


class ComponentConfig(BaseModel):
    """Component configuration."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(default=True, description="Enable component")
    replicas: int = Field(default=3, ge=1, le=10, description="Number of replicas")
    version: Optional[str] = Field(None, description="Component image version/tag")
    resources: Optional[ResourceConfig] = Field(
        None, description="Resource configuration"
    )
    hpa: Optional[HPASpec] = Field(
        None, description="Horizontal Pod Autoscaler configuration"
    )
    node_selector: Optional[Dict[str, str]] = Field(
        None,
        alias="nodeSelector",
        description="NodeSelector for component pod placement (overrides global)"
    )


class MinIOConfig(ComponentConfig):
    """MinIO component configuration with persistence support."""

    model_config = ConfigDict(populate_by_name=True)

    # Override defaults to match CRD
    enabled: bool = Field(default=False, description="Enable MinIO component")
    replicas: int = Field(default=1, ge=1, le=5, description="Number of MinIO replicas")
    
    persistence: Optional[PersistenceConfig] = Field(
        None, description="Persistent volume configuration"
    )
    auto_create_buckets: bool = Field(
        default=True,
        alias="autoCreateBuckets",
        description="Automatically create S3 buckets for enabled components"
    )


class IngressTLSConfig(BaseModel):
    """TLS configuration for Kubernetes Ingress."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(default=True, description="Enable TLS for Ingress")
    secret_name: Optional[str] = Field(
        None,
        alias="secretName",
        description="Name of Kubernetes secret containing TLS certificate and key",
    )


class IngressConfig(BaseModel):
    """Kubernetes Ingress configuration for external access."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(default=False, description="Enable Ingress resource creation")
    class_name: str = Field(
        default="nginx",
        alias="className",
        description="Ingress class name (e.g., 'nginx', 'traefik', 'haproxy')",
    )
    host: Optional[str] = Field(
        None, description="Hostname for Ingress rule (e.g., 'oculus.example.com')"
    )
    path_prefix: str = Field(
        default="",
        alias="pathPrefix",
        description="Optional path prefix for Ingress (e.g., '/api', '/grafana')",
    )
    path_type: Literal["Prefix", "Exact", "ImplementationSpecific"] = Field(
        default="Prefix",
        alias="pathType",
        description="Path matching type for Kubernetes Ingress",
    )
    tls: Optional[IngressTLSConfig] = Field(None, description="TLS configuration")
    annotations: Dict[str, str] = Field(
        default_factory=dict, description="Additional annotations for Ingress resource"
    )
    labels: Dict[str, str] = Field(
        default_factory=dict, description="Additional labels for Ingress resource"
    )

    @field_validator("path_prefix")
    @classmethod
    def validate_path_prefix(cls, v: str) -> str:
        """Validate path prefix format."""
        if v:
            if not v.startswith("/"):
                raise ValueError('pathPrefix must start with "/" if provided')
            if v.endswith("/"):
                raise ValueError('pathPrefix must not end with "/"')
        return v

    @field_validator("host")
    @classmethod
    def validate_host_when_enabled(cls, v: Optional[str], info) -> Optional[str]:
        """Require host when ingress is enabled."""
        # Get enabled value from values dict
        data = info.data
        if data.get("enabled", False) and not v:
            raise ValueError("host is required when ingress is enabled")
        return v


class GatewayIngressConfig(IngressConfig):
    """Gateway Ingress configuration with different default."""
    
    model_config = ConfigDict(populate_by_name=True)
    
    # Override default to match CRD (gateway.ingress.enabled defaults to True)
    enabled: bool = Field(default=True, description="Enable Ingress resource creation")


class GatewayHPASpec(HPASpec):
    """Gateway HPA configuration with different defaults."""
    
    model_config = ConfigDict(populate_by_name=True)
    
    # Override defaults to match CRD (gateway.hpa has different defaults)
    min_replicas: int = Field(
        default=2, ge=1, alias="minReplicas", description="Minimum replicas for gateway"
    )
    target_cpu_utilization: Optional[int] = Field(
        default=70,
        ge=1,
        le=100,
        alias="targetCpuUtilization",
        description="Target CPU utilization percentage",
    )
    target_memory_utilization: Optional[int] = Field(
        default=80,
        ge=1,
        le=100,
        alias="targetMemoryUtilization",
        description="Target memory utilization percentage",
    )


class GatewayMTLSConfig(BaseModel):
    """Gateway mTLS configuration."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(default=False, description="Enable mTLS")
    ca_secret_name: Optional[str] = Field(
        None, alias="caSecretName", description="CA certificate secret"
    )
    server_cert_secret_name: Optional[str] = Field(
        None, alias="serverCertSecretName", description="Server certificate secret"
    )
    client_auth: str = Field(
        default="RequireAndVerifyClientCert",
        alias="clientAuth",
        description="Client authentication mode",
    )

    @field_validator("client_auth")
    @classmethod
    def validate_client_auth(cls, v: str) -> str:
        """Validate client auth mode."""
        valid_modes = [
            "NoClientCert",
            "RequestClientCert",
            "RequireAnyClientCert",
            "VerifyClientCertIfGiven",
            "RequireAndVerifyClientCert",
        ]
        if v not in valid_modes:
            raise ValueError(f"Invalid client auth mode. Must be one of {valid_modes}")
        return v


class GatewayRateLimitConfig(BaseModel):
    """Gateway rate limiting configuration."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(default=False, description="Enable rate limiting")
    average: Optional[int] = Field(None, description="Average requests per second")
    burst: Optional[int] = Field(None, description="Burst capacity")
    period: str = Field(default="1s", description="Rate limit period")


class GatewayCORSConfig(BaseModel):
    """Gateway CORS configuration."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(default=False, description="Enable CORS")
    allow_origins: Optional[List[str]] = Field(
        None, alias="allowOrigins", description="Allowed origins"
    )
    allow_methods: List[str] = Field(
        default=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        alias="allowMethods",
        description="Allowed methods",
    )
    allow_headers: Optional[List[str]] = Field(
        None, alias="allowHeaders", description="Allowed headers"
    )


class GatewayTimeoutConfig(BaseModel):
    """Gateway timeout configuration."""

    model_config = ConfigDict(populate_by_name=True)

    read: str = Field(default="60s", description="Read timeout")
    write: str = Field(default="60s", description="Write timeout")
    idle: str = Field(default="180s", description="Idle timeout")


class GatewayRoutingConfig(BaseModel):
    """Gateway routing configuration."""

    model_config = ConfigDict(populate_by_name=True)

    enable_compression: bool = Field(
        default=True, alias="enableCompression", description="Enable compression"
    )
    enable_access_log: bool = Field(
        default=True, alias="enableAccessLog", description="Enable access logs"
    )
    enable_metrics: bool = Field(
        default=True, alias="enableMetrics", description="Enable metrics"
    )
    enable_dashboard: bool = Field(
        default=True,
        alias="enableDashboard",
        description="Enable Traefik dashboard on metrics entrypoint",
    )
    rate_limit: Optional[GatewayRateLimitConfig] = Field(
        None, alias="rateLimit", description="Rate limiting config"
    )
    cors: Optional[GatewayCORSConfig] = Field(None, description="CORS configuration")
    timeout: Optional[GatewayTimeoutConfig] = Field(
        None, description="Timeout configuration"
    )


class GatewayServiceConfig(BaseModel):
    """Gateway service configuration."""

    model_config = ConfigDict(populate_by_name=True)

    type: str = Field(default="LoadBalancer", description="Service type")
    annotations: Optional[Dict[str, str]] = Field(
        None, description="Service annotations"
    )
    load_balancer_ip: Optional[str] = Field(
        None, alias="loadBalancerIP", description="LoadBalancer IP"
    )
    external_traffic_policy: str = Field(
        default="Cluster",
        alias="externalTrafficPolicy",
        description="External traffic policy",
    )


class GatewayHealthCheckConfig(BaseModel):
    """Gateway backend health check configuration."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(default=True, description="Enable health checks")
    path: str = Field(default="/ready", description="Health check path")
    interval: str = Field(default="10s", description="Check interval")
    timeout: str = Field(default="3s", description="Check timeout")


class GatewayConfig(ComponentConfig):
    """Gateway component configuration."""

    model_config = ConfigDict(populate_by_name=True)

    # Override hpa to use Gateway-specific defaults
    hpa: Optional[GatewayHPASpec] = Field(
        None, description="Horizontal Pod Autoscaler configuration with gateway-specific defaults"
    )
    
    ingress: Optional[GatewayIngressConfig] = Field(None, description="Ingress configuration")
    mtls: Optional[GatewayMTLSConfig] = Field(None, description="mTLS configuration")
    routing: Optional[GatewayRoutingConfig] = Field(
        default_factory=GatewayRoutingConfig, description="Routing configuration"
    )
    service: Optional[GatewayServiceConfig] = Field(
        default_factory=GatewayServiceConfig, description="Service configuration"
    )
    health_check: Optional[GatewayHealthCheckConfig] = Field(
        default_factory=GatewayHealthCheckConfig,
        alias="healthCheck",
        description="Health check configuration",
    )


class GrafanaDatabaseConfig(BaseModel):
    """Grafana database configuration."""
    
    model_config = ConfigDict(populate_by_name=True)
    
    type: str = Field(default="sqlite3", description="Database type (sqlite3, mysql, postgres)")
    host: Optional[str] = Field(None, description="Database host")
    port: Optional[int] = Field(None, description="Database port")
    name: Optional[str] = Field(None, description="Database name")
    user: Optional[str] = Field(None, description="Database user")
    password: Optional[str] = Field(None, description="Database password")
    ssl_mode: Optional[str] = Field(
        None, alias="sslMode", description="SSL mode for postgres (disable, require, verify-ca, verify-full)"
    )
    secret_name: Optional[str] = Field(
        None, alias="secretName", description="Name of the Kubernetes Secret containing credentials"
    )
    secret_user_key: Optional[str] = Field(
        None, alias="secretUserKey", description="Key in Secret for username"
    )
    secret_password_key: Optional[str] = Field(
        None, alias="secretPasswordKey", description="Key in Secret for password"
    )


class GrafanaPluginConfig(BaseModel):
    """Configuration for a single Grafana plugin."""

    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(..., description="Plugin name (used for volume and container naming)")
    image: str = Field(..., description="Container image containing the plugin")
    plugin_path: str = Field(
        default="/plugins",
        alias="pluginPath",
        description="Path in container where plugin is located"
    )


class GrafanaConfig(ComponentConfig):
    """Grafana component configuration."""

    model_config = ConfigDict(populate_by_name=True)

    # Override default replicas to match CRD
    replicas: int = Field(
        default=2, ge=1, le=10, description="Number of Grafana replicas"
    )

    database: Optional[GrafanaDatabaseConfig] = Field(
        None, description="Database configuration"
    )
    ingress: Optional[IngressConfig] = Field(
        None, description="Ingress configuration"
    )
    plugins: Optional[List[GrafanaPluginConfig]] = Field(
        None,
        description="List of plugins to install via separate initContainers"
    )


class MultitenancyConfig(BaseModel):
    """Multitenancy configuration."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(default=True, description="Enable multitenancy")
    tenant_header: str = Field(
        default="X-Scope-OrgID", alias="tenantHeader", description="Tenant header name"
    )
    default_tenant: str = Field(
        default="default", alias="defaultTenant", description="Default tenant ID"
    )
    auth_enabled: bool = Field(
        default=True, alias="authEnabled", description="Enable authentication"
    )


class SelfMonitoringMetricsConfig(BaseModel):
    """Metrics collection configuration for self-monitoring."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(
        default=True,
        description="Enable Prometheus metrics collection from Oculus components"
    )


class SelfMonitoringLogsConfig(BaseModel):
    """Logs collection configuration for self-monitoring."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(
        default=True,
        description="Enable log collection from Oculus component pods"
    )


class SelfMonitoringConfig(BaseModel):
    """Self-monitoring configuration using Grafana Alloy.
    
    When enabled, deploys a Grafana Alloy agent that collects metrics
    and logs from all Oculus components in the namespace and sends
    them through the gateway to Mimir and Loki.
    """

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(
        default=True,
        description="Enable self-monitoring agent"
    )
    version: str = Field(
        default="1.4.0",
        description="Grafana Alloy image version/tag"
    )
    replicas: int = Field(
        default=1,
        ge=1,
        le=3,
        description="Number of self-monitoring agent replicas"
    )
    tenant: str = Field(
        default="default",
        description="Tenant ID used in X-Scope-OrgID header for multi-tenancy"
    )
    log_level: str = Field(
        default="info",
        alias="logLevel",
        description="Logging level for the Alloy agent"
    )
    scrape_interval: str = Field(
        default="30s",
        alias="scrapeInterval",
        description="Prometheus scrape interval for metrics collection"
    )
    metrics: Optional[SelfMonitoringMetricsConfig] = Field(
        default_factory=SelfMonitoringMetricsConfig,
        description="Metrics collection configuration"
    )
    logs: Optional[SelfMonitoringLogsConfig] = Field(
        default_factory=SelfMonitoringLogsConfig,
        description="Logs collection configuration"
    )
    resources: Optional[ResourceConfig] = Field(
        None,
        description="Resource configuration for self-monitoring agent pods"
    )

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is one of the allowed values."""
        valid_levels = ["debug", "info", "warn", "error"]
        if v not in valid_levels:
            raise ValueError(f"log_level must be one of {valid_levels}")
        return v

    @field_validator("tenant")
    @classmethod
    def validate_tenant(cls, v: str) -> str:
        """Validate tenant ID format."""
        if not v or len(v) > 63:
            raise ValueError("tenant must be between 1 and 63 characters")
        # Allow alphanumeric and hyphens (not at start/end)
        if not all(c.isalnum() or c == '-' for c in v):
            raise ValueError("tenant can only contain alphanumeric characters and hyphens")
        if v.startswith('-') or v.endswith('-'):
            raise ValueError("tenant cannot start or end with a hyphen")
        return v

    @field_validator("scrape_interval")
    @classmethod
    def validate_scrape_interval(cls, v: str) -> str:
        """Validate scrape interval format."""
        pattern = r'^[0-9]+(ms|s|m|h)$'
        if not re.match(pattern, v):
            raise ValueError("scrape_interval must be a number followed by ms, s, m, or h (e.g., '30s', '1m')")
        return v


class OculusSpec(BaseModel):
    """Oculus platform specification."""

    model_config = ConfigDict(populate_by_name=True)

    namespace: str = Field(default="oculus", description="Kubernetes namespace")
    use_dynamic_generation: bool = Field(
        default=True,
        alias="useDynamicGeneration",
        description="Use dynamic manifest generation (default: true)",
    )
    multitenancy: MultitenancyConfig = Field(
        default_factory=MultitenancyConfig, description="Multitenancy configuration"
    )
    storage: Optional[StorageConfig] = Field(
        None, description="Storage configuration (required for production use)"
    )
    node_selector: Optional[Dict[str, str]] = Field(
        None,
        alias="nodeSelector",
        description="Global nodeSelector for all components (can be overridden per-component)"
    )

    # Component configurations
    mimir: ComponentConfig = Field(
        default_factory=lambda: ComponentConfig(replicas=3, version="2.15.0"),
        description="Mimir configuration",
    )
    loki: ComponentConfig = Field(
        default_factory=lambda: ComponentConfig(replicas=3, version="2.9.0"),
        description="Loki configuration",
    )
    tempo: ComponentConfig = Field(
        default_factory=lambda: ComponentConfig(replicas=3, version="2.3.0"),
        description="Tempo configuration",
    )
    grafana: GrafanaConfig = Field(
        default_factory=lambda: GrafanaConfig(replicas=2, version="10.2.0"),
        description="Grafana configuration",
    )
    gateway: Optional[GatewayConfig] = Field(
        default_factory=lambda: GatewayConfig(replicas=3, version="3.0", enabled=True),
        description="Gateway configuration",
    )

    # Optional: MinIO configuration for local S3
    minio: Optional[MinIOConfig] = Field(
        default_factory=lambda: MinIOConfig(replicas=1, version="RELEASE.2024-01-16T16-07-38Z", enabled=False),
        description="MinIO configuration (optional)",
    )
    
    # Optional: Consul configuration for service discovery
    consul: Optional[ComponentConfig] = Field(
        default_factory=lambda: ComponentConfig(replicas=3, version="1.18.0", enabled=True),
        description="Consul configuration (optional)",
    )
    
    # Optional: Self-monitoring configuration for observability of Oculus components
    self_monitoring: Optional[SelfMonitoringConfig] = Field(
        default_factory=lambda: SelfMonitoringConfig(enabled=True),
        alias="selfMonitoring",
        description="Self-monitoring configuration using Grafana Alloy"
    )

    @field_validator("namespace")
    @classmethod
    def validate_namespace(cls, v: str) -> str:
        """Validate namespace name."""
        if not v or len(v) > 63:
            raise ValueError("Namespace must be between 1 and 63 characters")
        return v
    
    @model_validator(mode='after')
    def set_self_monitoring_defaults(self) -> 'OculusSpec':
        """Set default self_monitoring if not provided."""
        if self.self_monitoring is None:
            self.self_monitoring = SelfMonitoringConfig(enabled=True)
        return self

    def to_crd_dict(self) -> Dict[str, Any]:
        """Serialize to Kubernetes CRD format (camelCase)."""
        return self.model_dump(by_alias=True, exclude_none=True)


class OculusStatus(BaseModel):
    """Oculus platform status."""

    model_config = ConfigDict(populate_by_name=True)

    phase: str = Field(default="Pending", description="Deployment phase")
    components: Dict[str, str] = Field(
        default_factory=dict, description="Component deployment status"
    )
    message: Optional[str] = Field(None, description="Status message")
    observed_generation: int = Field(
        default=0, alias="observedGeneration", description="Observed generation"
    )

    def to_crd_dict(self) -> Dict[str, Any]:
        """Serialize to Kubernetes CRD format (camelCase)."""
        return self.model_dump(by_alias=True, exclude_none=True)


class TenantSpec(BaseModel):
    """Tenant specification."""

    model_config = ConfigDict(populate_by_name=True)

    tenant_id: str = Field(
        ..., alias="tenantId", description="Unique tenant identifier"
    )
    description: Optional[str] = Field(None, description="Tenant description")

    # Resource limits per tenant
    limits: Optional[Dict[str, Any]] = Field(
        None, description="Resource limits for this tenant"
    )

    # Labels and annotations
    labels: Optional[Dict[str, str]] = Field(
        None, description="Labels for tenant resources"
    )
    annotations: Optional[Dict[str, str]] = Field(
        None, description="Annotations for tenant resources"
    )

    @field_validator("tenant_id")
    @classmethod
    def validate_tenant_id(cls, v: str) -> str:
        """Validate tenant ID format."""
        if not v or len(v) > 63:
            raise ValueError("Tenant ID must be between 1 and 63 characters")
        # Allow alphanumeric, hyphens, underscores
        if not all(c.isalnum() or c in ["-", "_"] for c in v):
            raise ValueError(
                "Tenant ID can only contain alphanumeric characters, hyphens, and underscores"
            )
        return v

    def to_crd_dict(self) -> Dict[str, Any]:
        """Serialize to Kubernetes CRD format (camelCase)."""
        return self.model_dump(by_alias=True, exclude_none=True)


class TenantStatus(BaseModel):
    """Tenant status."""

    model_config = ConfigDict(populate_by_name=True)

    phase: str = Field(default="Pending", description="Tenant phase")
    created_at: Optional[str] = Field(
        None, alias="createdAt", description="Creation timestamp"
    )
    last_updated: Optional[str] = Field(
        None, alias="lastUpdated", description="Last update timestamp"
    )
    message: Optional[str] = Field(None, description="Status message")
    observed_generation: int = Field(
        default=0, alias="observedGeneration", description="Observed generation"
    )

    def to_crd_dict(self) -> Dict[str, Any]:
        """Serialize to Kubernetes CRD format (camelCase)."""
        return self.model_dump(by_alias=True, exclude_none=True)
