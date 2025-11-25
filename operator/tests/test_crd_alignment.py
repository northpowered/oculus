"""
Tests for CRD-Model alignment.

Ensures that Pydantic models can parse CRD YAML and serialize back to CRD format.
"""

import yaml
import pytest
from pathlib import Path
from oculus_operator.models import (
    OculusSpec,
    TenantSpec,
    ComponentConfig,
    GrafanaConfig,
    GatewayConfig,
    MinIOConfig,
    MultitenancyConfig,
    StorageConfig,
    S3StorageConfig,
)
from oculus_operator.serialization import from_crd_dict, to_crd_dict


class TestOculusPlatformCRDAlignment:
    """Tests for OculusPlatform CRD alignment."""
    
    @pytest.fixture
    def sample_crd_yaml(self) -> str:
        """Sample OculusPlatform CRD YAML."""
        return """
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-platform
  namespace: oculus
spec:
  namespace: oculus
  useDynamicGeneration: true
  multitenancy:
    enabled: true
    tenantHeader: X-Scope-OrgID
    defaultTenant: default
    authEnabled: true
  storage:
    backend: s3
    s3:
      endpoint: http://minio:9000
      region: us-east-1
      forcePathStyle: true
      components:
        mimir:
          bucket: mimir-data
        loki:
          bucket: loki-data
        tempo:
          bucket: tempo-data
  mimir:
    enabled: true
    replicas: 3
    version: "2.15.0"
  loki:
    enabled: true
    replicas: 3
    version: "2.9.0"
  tempo:
    enabled: true
    replicas: 3
    version: "2.3.0"
  grafana:
    enabled: true
    replicas: 2
    version: "10.2.0"
    ingress:
      enabled: true
      host: grafana.example.com
      className: nginx
  gateway:
    enabled: true
    replicas: 3
    version: "3.0"
"""
    
    def test_parse_crd_yaml(self, sample_crd_yaml):
        """Test that CRD YAML can be parsed into Pydantic model."""
        data = yaml.safe_load(sample_crd_yaml)
        spec = from_crd_dict(OculusSpec, data["spec"])
        
        assert spec.namespace == "oculus"
        assert spec.use_dynamic_generation is True
        assert spec.multitenancy.enabled is True
        assert spec.multitenancy.tenant_header == "X-Scope-OrgID"
        assert spec.multitenancy.default_tenant == "default"
        assert spec.multitenancy.auth_enabled is True
        
        assert spec.storage.backend == "s3"
        assert spec.storage.s3 is not None
        assert spec.storage.s3.endpoint == "http://minio:9000"
        assert spec.storage.s3.region == "us-east-1"
        assert spec.storage.s3.force_path_style is True
        assert spec.storage.s3.components is not None
        assert "mimir" in spec.storage.s3.components
        assert spec.storage.s3.components["mimir"].bucket == "mimir-data"
        
        assert spec.mimir.enabled is True
        assert spec.mimir.replicas == 3
        assert spec.mimir.version == "2.15.0"
        
        assert spec.loki.enabled is True
        assert spec.loki.replicas == 3
        assert spec.loki.version == "2.9.0"
        
        assert spec.tempo.enabled is True
        assert spec.tempo.replicas == 3
        assert spec.tempo.version == "2.3.0"
        
        assert spec.grafana.enabled is True
        assert spec.grafana.replicas == 2
        assert spec.grafana.version == "10.2.0"
        assert spec.grafana.ingress is not None
        assert spec.grafana.ingress.enabled is True
        assert spec.grafana.ingress.host == "grafana.example.com"
        
        assert spec.gateway is not None
        assert spec.gateway.enabled is True
        assert spec.gateway.replicas == 3
        assert spec.gateway.version == "3.0"
    
    def test_serialize_to_crd_format(self):
        """Test that model serializes to correct CRD format."""
        spec = OculusSpec(
            namespace="test",
            use_dynamic_generation=True,
            storage=StorageConfig(
                backend="s3",
                s3=S3StorageConfig(
                    endpoint="http://minio:9000",
                    region="us-east-1",
                    force_path_style=True,
                ),
            ),
        )
        
        crd_dict = to_crd_dict(spec)
        
        # Check camelCase keys
        assert "useDynamicGeneration" in crd_dict
        assert "use_dynamic_generation" not in crd_dict
        
        assert "storage" in crd_dict
        assert "s3" in crd_dict["storage"]
        assert "forcePathStyle" in crd_dict["storage"]["s3"]
        assert "force_path_style" not in crd_dict["storage"]["s3"]
        
        assert "multitenancy" in crd_dict
        assert "tenantHeader" in crd_dict["multitenancy"]
        assert "tenant_header" not in crd_dict["multitenancy"]
        assert "defaultTenant" in crd_dict["multitenancy"]
        assert "authEnabled" in crd_dict["multitenancy"]
    
    def test_round_trip_serialization(self, sample_crd_yaml):
        """Test parse -> serialize -> parse produces same result."""
        data = yaml.safe_load(sample_crd_yaml)
        
        # Parse
        spec1 = from_crd_dict(OculusSpec, data["spec"])
        
        # Serialize
        crd_dict = to_crd_dict(spec1)
        
        # Parse again
        spec2 = from_crd_dict(OculusSpec, crd_dict)
        
        # Compare key fields
        assert spec1.namespace == spec2.namespace
        assert spec1.use_dynamic_generation == spec2.use_dynamic_generation
        assert spec1.multitenancy.enabled == spec2.multitenancy.enabled
        assert spec1.multitenancy.tenant_header == spec2.multitenancy.tenant_header
        assert spec1.storage.backend == spec2.storage.backend
        assert spec1.mimir.replicas == spec2.mimir.replicas
        assert spec1.mimir.version == spec2.mimir.version
        assert spec1.loki.replicas == spec2.loki.replicas
        assert spec1.grafana.replicas == spec2.grafana.replicas
    
    def test_default_values_match_crd(self):
        """Test that Pydantic defaults match CRD defaults."""
        # Create minimal spec (only required fields)
        spec = OculusSpec(
            storage=StorageConfig(
                s3=S3StorageConfig(endpoint="http://minio:9000")
            )
        )
        
        # Check defaults match CRD schema
        assert spec.namespace == "oculus"
        assert spec.use_dynamic_generation is True
        assert spec.multitenancy.enabled is True
        assert spec.multitenancy.tenant_header == "X-Scope-OrgID"
        assert spec.multitenancy.default_tenant == "default"
        assert spec.multitenancy.auth_enabled is True
        
        assert spec.storage.backend == "s3"
        assert spec.storage.s3.region == "us-east-1"
        assert spec.storage.s3.force_path_style is False
        
        assert spec.mimir.enabled is True
        assert spec.mimir.replicas == 3
        assert spec.mimir.version == "2.15.0"
        
        assert spec.loki.enabled is True
        assert spec.loki.replicas == 3
        assert spec.loki.version == "2.9.0"
        
        assert spec.tempo.enabled is True
        assert spec.tempo.replicas == 3
        assert spec.tempo.version == "2.3.0"
        
        assert spec.grafana.enabled is True
        assert spec.grafana.replicas == 2
        assert spec.grafana.version == "10.2.0"
        
        assert spec.gateway is not None
        assert spec.gateway.enabled is True
        assert spec.gateway.replicas == 3
        assert spec.gateway.version == "3.0"
    
    def test_optional_fields(self):
        """Test that optional fields work correctly."""
        spec = OculusSpec(
            storage=StorageConfig(
                s3=S3StorageConfig(
                    endpoint="http://minio:9000",
                    bucket_name="global-bucket",
                    access_key_id="minioadmin",
                    secret_access_key="minioadmin",
                )
            )
        )
        
        # Optional fields should be present
        assert spec.storage.s3.bucket_name == "global-bucket"
        assert spec.storage.s3.access_key_id == "minioadmin"
        assert spec.storage.s3.secret_access_key == "minioadmin"
        
        # Serialize and check they're included
        crd_dict = to_crd_dict(spec, exclude_none=False)
        assert "bucketName" in crd_dict["storage"]["s3"]
        assert crd_dict["storage"]["s3"]["bucketName"] == "global-bucket"
    
    def test_nested_optional_fields(self):
        """Test nested optional configurations."""
        spec = OculusSpec(
            storage=StorageConfig(
                s3=S3StorageConfig(endpoint="http://minio:9000")
            ),
            mimir=ComponentConfig(
                replicas=5,
                version="2.15.0",
                resources={
                    "requests": {"cpu": "500m", "memory": "1Gi"},
                    "limits": {"cpu": "2000m", "memory": "4Gi"},
                },
                hpa={
                    "enabled": True,
                    "minReplicas": 2,
                    "maxReplicas": 10,
                    "targetCpuUtilization": 70,
                },
            ),
        )
        
        assert spec.mimir.resources is not None
        assert spec.mimir.resources.requests.cpu == "500m"
        assert spec.mimir.hpa is not None
        assert spec.mimir.hpa.enabled is True
        
        # Serialize and verify camelCase
        crd_dict = to_crd_dict(spec)
        assert "hpa" in crd_dict["mimir"]
        assert "minReplicas" in crd_dict["mimir"]["hpa"]
        assert "maxReplicas" in crd_dict["mimir"]["hpa"]
        assert "targetCpuUtilization" in crd_dict["mimir"]["hpa"]


class TestTenantCRDAlignment:
    """Tests for Tenant CRD alignment."""
    
    @pytest.fixture
    def sample_tenant_yaml(self) -> str:
        """Sample Tenant CRD YAML."""
        return """
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: acme-corp
  namespace: oculus
spec:
  tenantId: acme-corp
  description: ACME Corporation tenant
  limits:
    maxSeries: 1000000
    maxSamplesPerQuery: 10000000
  labels:
    team: platform
    env: production
  annotations:
    contact: platform@acme.com
"""
    
    def test_parse_tenant_yaml(self, sample_tenant_yaml):
        """Test that Tenant CRD YAML can be parsed."""
        data = yaml.safe_load(sample_tenant_yaml)
        spec = from_crd_dict(TenantSpec, data["spec"])
        
        assert spec.tenant_id == "acme-corp"
        assert spec.description == "ACME Corporation tenant"
        assert spec.limits is not None
        assert spec.limits["maxSeries"] == 1000000
        assert spec.labels is not None
        assert spec.labels["team"] == "platform"
        assert spec.annotations is not None
        assert spec.annotations["contact"] == "platform@acme.com"
    
    def test_serialize_tenant_to_crd_format(self):
        """Test that TenantSpec serializes to correct CRD format."""
        spec = TenantSpec(
            tenant_id="test-tenant",
            description="Test tenant",
            limits={"maxSeries": 500000},
            labels={"env": "test"},
        )
        
        crd_dict = to_crd_dict(spec)
        
        # Check camelCase
        assert "tenantId" in crd_dict
        assert "tenant_id" not in crd_dict
        assert crd_dict["tenantId"] == "test-tenant"
    
    def test_tenant_round_trip(self, sample_tenant_yaml):
        """Test Tenant round-trip serialization."""
        data = yaml.safe_load(sample_tenant_yaml)
        
        # Parse
        spec1 = from_crd_dict(TenantSpec, data["spec"])
        
        # Serialize
        crd_dict = to_crd_dict(spec1)
        
        # Parse again
        spec2 = from_crd_dict(TenantSpec, crd_dict)
        
        # Compare
        assert spec1.tenant_id == spec2.tenant_id
        assert spec1.description == spec2.description
        assert spec1.limits == spec2.limits
    
    def test_tenant_validation(self):
        """Test Tenant validation rules."""
        # Valid tenant ID
        spec = TenantSpec(tenant_id="valid-tenant-123")
        assert spec.tenant_id == "valid-tenant-123"
        
        # Invalid: too long (>63 chars)
        with pytest.raises(ValueError, match="between 1 and 63 characters"):
            TenantSpec(tenant_id="a" * 64)
        
        # Invalid: empty
        with pytest.raises(ValueError):
            TenantSpec(tenant_id="")


class TestGatewayConfigAlignment:
    """Tests for Gateway configuration alignment."""
    
    def test_gateway_with_ingress(self):
        """Test Gateway config with Ingress."""
        spec = OculusSpec(
            storage=StorageConfig(
                s3=S3StorageConfig(endpoint="http://minio:9000")
            ),
            gateway=GatewayConfig(
                enabled=True,
                replicas=3,
                version="3.0",
                ingress={
                    "enabled": True,
                    "className": "nginx",
                    "host": "gateway.example.com",
                    "pathPrefix": "/api",
                },
            ),
        )
        
        assert spec.gateway.ingress is not None
        assert spec.gateway.ingress.enabled is True
        assert spec.gateway.ingress.class_name == "nginx"
        assert spec.gateway.ingress.path_prefix == "/api"
        
        # Serialize
        crd_dict = to_crd_dict(spec)
        assert "gateway" in crd_dict
        assert "ingress" in crd_dict["gateway"]
        assert "className" in crd_dict["gateway"]["ingress"]
        assert "pathPrefix" in crd_dict["gateway"]["ingress"]
    
    def test_gateway_with_mtls(self):
        """Test Gateway config with mTLS."""
        spec = OculusSpec(
            storage=StorageConfig(
                s3=S3StorageConfig(endpoint="http://minio:9000")
            ),
            gateway=GatewayConfig(
                enabled=True,
                replicas=3,
                version="3.0",
                mtls={
                    "enabled": True,
                    "caSecretName": "ca-cert",
                    "serverCertSecretName": "server-cert",
                    "clientAuth": "RequireAndVerifyClientCert",
                },
            ),
        )
        
        assert spec.gateway.mtls is not None
        assert spec.gateway.mtls.enabled is True
        assert spec.gateway.mtls.client_auth == "RequireAndVerifyClientCert"
        
        # Serialize
        crd_dict = to_crd_dict(spec)
        assert "mtls" in crd_dict["gateway"]
        assert "caSecretName" in crd_dict["gateway"]["mtls"]
        assert "clientAuth" in crd_dict["gateway"]["mtls"]


class TestResourceConfigAlignment:
    """Tests for resource configuration alignment."""
    
    def test_component_with_resources(self):
        """Test component with resource configuration."""
        spec = OculusSpec(
            storage=StorageConfig(
                s3=S3StorageConfig(endpoint="http://minio:9000")
            ),
            mimir=ComponentConfig(
                replicas=3,
                version="2.15.0",
                resources={
                    "requests": {"cpu": "200m", "memory": "512Mi"},
                    "limits": {"cpu": "1000m", "memory": "2Gi"},
                },
            ),
        )
        
        assert spec.mimir.resources is not None
        assert spec.mimir.resources.requests is not None
        assert spec.mimir.resources.requests.cpu == "200m"
        assert spec.mimir.resources.limits is not None
        assert spec.mimir.resources.limits.memory == "2Gi"
        
        # Serialize
        crd_dict = to_crd_dict(spec)
        assert "resources" in crd_dict["mimir"]
        assert "requests" in crd_dict["mimir"]["resources"]
        assert "limits" in crd_dict["mimir"]["resources"]
    
    def test_component_with_hpa(self):
        """Test component with HPA configuration."""
        spec = OculusSpec(
            storage=StorageConfig(
                s3=S3StorageConfig(endpoint="http://minio:9000")
            ),
            loki=ComponentConfig(
                replicas=3,
                version="2.9.0",
                hpa={
                    "enabled": True,
                    "minReplicas": 2,
                    "maxReplicas": 10,
                    "targetCpuUtilization": 70,
                    "targetMemoryUtilization": 80,
                },
            ),
        )
        
        assert spec.loki.hpa is not None
        assert spec.loki.hpa.enabled is True
        assert spec.loki.hpa.min_replicas == 2
        assert spec.loki.hpa.target_cpu_utilization == 70
        
        # Serialize
        crd_dict = to_crd_dict(spec)
        assert "hpa" in crd_dict["loki"]
        assert "minReplicas" in crd_dict["loki"]["hpa"]
        assert "maxReplicas" in crd_dict["loki"]["hpa"]
        assert "targetCpuUtilization" in crd_dict["loki"]["hpa"]


class TestMinIOConfigAlignment:
    """Tests for MinIO configuration alignment."""
    
    def test_minio_with_persistence(self):
        """Test MinIO config with persistence."""
        spec = OculusSpec(
            storage=StorageConfig(
                s3=S3StorageConfig(endpoint="http://minio:9000")
            ),
            minio=MinIOConfig(
                enabled=True,
                replicas=1,
                version="RELEASE.2024-01-16T16-07-38Z",
                persistence={
                    "enabled": True,
                    "size": "100Gi",
                    "storageClass": "local-path",
                    "accessModes": ["ReadWriteOnce"],
                },
                auto_create_buckets=True,
            ),
        )
        
        assert spec.minio is not None
        assert spec.minio.persistence is not None
        assert spec.minio.persistence.enabled is True
        assert spec.minio.persistence.size == "100Gi"
        assert spec.minio.auto_create_buckets is True
        
        # Serialize
        crd_dict = to_crd_dict(spec)
        assert "minio" in crd_dict
        assert "persistence" in crd_dict["minio"]
        assert "storageClass" in crd_dict["minio"]["persistence"]
        assert "accessModes" in crd_dict["minio"]["persistence"]
        assert "autoCreateBuckets" in crd_dict["minio"]
    
    def test_minio_defaults_match_crd(self):
        """Test that MinIO defaults match CRD."""
        spec = OculusSpec(
            storage=StorageConfig(
                s3=S3StorageConfig(endpoint="http://minio:9000")
            )
        )
        
        # MinIO should have CRD defaults
        assert spec.minio is not None
        assert spec.minio.enabled is False  # CRD default
        assert spec.minio.replicas == 1  # CRD default
        assert spec.minio.version == "RELEASE.2024-01-16T16-07-38Z"
        assert spec.minio.auto_create_buckets is True  # CRD default

