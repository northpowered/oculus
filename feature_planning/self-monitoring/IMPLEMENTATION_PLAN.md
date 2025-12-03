# Self-Monitoring Implementation Plan

## Overview

This document provides a detailed step-by-step implementation plan for adding the self-monitoring component to the Oculus operator.

## Prerequisites

Before starting implementation:

1. ✅ Oculus Gateway component is implemented and working
2. ✅ Mimir and Loki components are functional
3. ✅ Understanding of Grafana Alloy River configuration language
4. ✅ Access to development Kubernetes cluster

## Phase 1: CRD and Models (Days 1-2)

### Step 1.1: Update Helm CRD Template

**File**: `helm/oculus-operator/templates/crd.yaml`

Add the `selfMonitoring` section to the OculusPlatform spec:

```yaml
selfMonitoring:
  type: object
  description: "Self-monitoring configuration using Grafana Alloy"
  properties:
    enabled:
      type: boolean
      default: true
      description: "Enable self-monitoring agent"
    version:
      type: string
      default: "1.4.0"
      description: "Grafana Alloy image version"
    replicas:
      type: integer
      minimum: 1
      maximum: 3
      default: 1
      description: "Number of self-monitoring replicas"
    tenant:
      type: string
      default: "default"
      description: "Tenant ID for X-Scope-OrgID header"
    logLevel:
      type: string
      enum: ["debug", "info", "warn", "error"]
      default: "info"
      description: "Alloy log level"
    scrapeInterval:
      type: string
      default: "30s"
      description: "Prometheus scrape interval"
    metrics:
      type: object
      properties:
        enabled:
          type: boolean
          default: true
          description: "Enable metrics collection"
    logs:
      type: object
      properties:
        enabled:
          type: boolean
          default: true
          description: "Enable logs collection"
    resources:
      # Standard resource configuration
```

### Step 1.2: Update Pydantic Models

**File**: `operator/oculus_operator/models.py`

Add new classes:

```python
class SelfMonitoringMetricsConfig(BaseModel):
    """Metrics collection configuration."""
    model_config = ConfigDict(populate_by_name=True)
    enabled: bool = Field(default=True, description="Enable metrics collection")


class SelfMonitoringLogsConfig(BaseModel):
    """Logs collection configuration."""
    model_config = ConfigDict(populate_by_name=True)
    enabled: bool = Field(default=True, description="Enable logs collection")


class SelfMonitoringConfig(BaseModel):
    """Self-monitoring configuration using Grafana Alloy."""
    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(default=True, description="Enable self-monitoring")
    version: str = Field(default="1.4.0", description="Alloy version")
    replicas: int = Field(default=1, ge=1, le=3, description="Number of replicas")
    tenant: str = Field(default="default", description="Tenant ID")
    log_level: str = Field(
        default="info",
        alias="logLevel",
        description="Log level"
    )
    scrape_interval: str = Field(
        default="30s",
        alias="scrapeInterval",
        description="Scrape interval"
    )
    metrics: Optional[SelfMonitoringMetricsConfig] = Field(
        default_factory=SelfMonitoringMetricsConfig,
        description="Metrics configuration"
    )
    logs: Optional[SelfMonitoringLogsConfig] = Field(
        default_factory=SelfMonitoringLogsConfig,
        description="Logs configuration"
    )
    resources: Optional[ResourceConfig] = Field(
        None, description="Resource configuration"
    )

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        valid = ["debug", "info", "warn", "error"]
        if v not in valid:
            raise ValueError(f"log_level must be one of {valid}")
        return v
```

### Step 1.3: Update OculusSpec

Add the `self_monitoring` field to `OculusSpec`:

```python
class OculusSpec(BaseModel):
    # ... existing fields ...
    
    self_monitoring: Optional[SelfMonitoringConfig] = Field(
        default_factory=lambda: SelfMonitoringConfig(enabled=True),
        alias="selfMonitoring",
        description="Self-monitoring configuration"
    )
```

## Phase 2: Configuration Renderer (Days 3-4)

### Step 2.1: Create Alloy Config Directory

**Directory**: `operator/oculus_operator/configs/alloy/`

Files to create:
- `__init__.py`
- `river_config.py`

### Step 2.2: Implement River Config Generator

**File**: `operator/oculus_operator/configs/alloy/river_config.py`

```python
from typing import Optional
from oculus_operator.configs.base import BaseConfig


class AlloyRiverConfig(BaseConfig):
    """Generates Grafana Alloy River configuration."""

    def __init__(
        self,
        namespace: str,
        tenant: str = "default",
        log_level: str = "info",
        scrape_interval: str = "30s",
        metrics_enabled: bool = True,
        logs_enabled: bool = True,
        gateway_url: Optional[str] = None,
    ):
        self.namespace = namespace
        self.tenant = tenant
        self.log_level = log_level
        self.scrape_interval = scrape_interval
        self.metrics_enabled = metrics_enabled
        self.logs_enabled = logs_enabled
        self.gateway_url = gateway_url or f"http://oculus-gateway.{namespace}.svc.cluster.local:8080"

    def to_river(self) -> str:
        """Generate complete River configuration."""
        sections = [
            self._render_header(),
            self._render_logging(),
            self._render_discovery(),
            self._render_relabel(),
        ]

        if self.metrics_enabled:
            sections.extend([
                self._render_metrics_scrape(),
                self._render_remote_write(),
            ])

        if self.logs_enabled:
            sections.extend([
                self._render_logs_source(),
                self._render_logs_write(),
            ])

        return "\n\n".join(sections)

    def _render_header(self) -> str:
        return f'''// =============================================================================
// Oculus Self-Monitoring Configuration
// Namespace: {self.namespace}
// Generated by Oculus Operator
// ============================================================================='''

    def _render_logging(self) -> str:
        return f'''logging {{
  level  = "{self.log_level}"
  format = "logfmt"
}}'''

    def _render_discovery(self) -> str:
        return f'''// Kubernetes Discovery - Namespace Scoped
discovery.kubernetes "pods" {{
  role = "pod"
  namespaces {{
    names = ["{self.namespace}"]
  }}
}}'''

    def _render_relabel(self) -> str:
        return '''// Relabel to filter and enhance targets
discovery.relabel "oculus_pods" {
  targets = discovery.kubernetes.pods.targets

  // Keep only Oculus components
  rule {
    source_labels = ["__meta_kubernetes_pod_label_app_kubernetes_io_part_of"]
    regex         = "oculus"
    action        = "keep"
  }

  // Add component label
  rule {
    source_labels = ["__meta_kubernetes_pod_label_app_kubernetes_io_component"]
    target_label  = "component"
  }

  // Add pod name
  rule {
    source_labels = ["__meta_kubernetes_pod_name"]
    target_label  = "pod"
  }

  // Add namespace
  rule {
    source_labels = ["__meta_kubernetes_namespace"]
    target_label  = "namespace"
  }

  // Use prometheus.io annotations for port/path
  rule {
    source_labels = ["__meta_kubernetes_pod_annotation_prometheus_io_port"]
    regex         = "(\\d+)"
    target_label  = "__address__"
    replacement   = "${1}:$1"
  }

  rule {
    source_labels = ["__meta_kubernetes_pod_annotation_prometheus_io_path"]
    target_label  = "__metrics_path__"
    regex         = "(.+)"
  }
}'''

    def _render_metrics_scrape(self) -> str:
        return f'''// Scrape Oculus components
prometheus.scrape "oculus_components" {{
  targets    = discovery.relabel.oculus_pods.output
  forward_to = [prometheus.remote_write.mimir.receiver]

  scrape_interval = "{self.scrape_interval}"
  scrape_timeout  = "10s"
}}

// Self-monitoring
prometheus.scrape "alloy_self" {{
  targets = [
    {{"__address__" = "localhost:12345", "job" = "oculus-self-monitoring"}},
  ]
  forward_to = [prometheus.remote_write.mimir.receiver]

  scrape_interval = "{self.scrape_interval}"
}}'''

    def _render_remote_write(self) -> str:
        return f'''// Remote write to Mimir via Gateway
prometheus.remote_write "mimir" {{
  endpoint {{
    url = "{self.gateway_url}/api/v1/push"

    headers = {{
      "X-Scope-OrgID" = "{self.tenant}"
    }}

    queue_config {{
      capacity             = 10000
      max_shards           = 50
      max_samples_per_send = 2000
    }}
  }}
}}'''

    def _render_logs_source(self) -> str:
        return '''// Collect logs from Oculus pods
loki.source.kubernetes "pods" {
  targets    = discovery.relabel.oculus_pods.output
  forward_to = [loki.write.loki.receiver]
}'''

    def _render_logs_write(self) -> str:
        return f'''// Write logs to Loki via Gateway
loki.write "loki" {{
  endpoint {{
    url = "{self.gateway_url}/loki/api/v1/push"

    headers = {{
      "X-Scope-OrgID" = "{self.tenant}"
    }}
  }}
}}'''
```

### Step 2.3: Create Alloy Renderer

**File**: `operator/oculus_operator/renderers/alloy_renderer.py`

```python
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.alloy.river_config import AlloyRiverConfig


class AlloyRenderer(ConfigRenderer):
    """Renderer for Alloy (self-monitoring) configuration."""

    def render(self, component: str = "config") -> str:
        """Render Alloy configuration."""
        if component != "config":
            raise ValueError(f"Unknown Alloy component: {component}")

        self_mon = self.spec.self_monitoring
        if not self_mon:
            return ""

        config = AlloyRiverConfig(
            namespace=self.namespace,
            tenant=self_mon.tenant,
            log_level=self_mon.log_level,
            scrape_interval=self_mon.scrape_interval,
            metrics_enabled=(
                self_mon.metrics.enabled if self_mon.metrics else True
            ),
            logs_enabled=(
                self_mon.logs.enabled if self_mon.logs else True
            ),
        )

        return config.to_river()
```

## Phase 3: Builder Implementation (Days 5-6)

### Step 3.1: Create AlloyBuilder

**File**: `operator/oculus_operator/builders/alloy_builder.py`

The builder generates all Kubernetes resources:

1. **ServiceAccount**: `oculus-self-monitoring`
2. **Role**: Namespace-scoped RBAC
3. **RoleBinding**: Links SA to Role
4. **ConfigMap**: Alloy River configuration
5. **Deployment**: Alloy pods
6. **Service**: For scraping Alloy's own metrics

### Step 3.2: Resource Templates

#### ServiceAccount

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: oculus-self-monitoring
  namespace: {{ namespace }}
  labels:
    app.kubernetes.io/name: self-monitoring
    app.kubernetes.io/component: alloy
    app.kubernetes.io/part-of: oculus
    app.kubernetes.io/managed-by: oculus-operator
```

#### Role

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: oculus-self-monitoring
  namespace: {{ namespace }}
rules:
  - apiGroups: [""]
    resources: ["pods", "pods/log", "services", "endpoints", "configmaps"]
    verbs: ["get", "list", "watch"]
```

#### Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: oculus-self-monitoring
  namespace: {{ namespace }}
spec:
  replicas: {{ replicas }}
  selector:
    matchLabels:
      app.kubernetes.io/name: self-monitoring
  template:
    spec:
      serviceAccountName: oculus-self-monitoring
      containers:
        - name: alloy
          image: grafana/alloy:v{{ version }}
          args:
            - run
            - --server.http.listen-addr=0.0.0.0:12345
            - --storage.path=/var/lib/alloy/data
            - /etc/alloy/config.river
          ports:
            - containerPort: 12345
              name: http
          volumeMounts:
            - name: config
              mountPath: /etc/alloy
            - name: data
              mountPath: /var/lib/alloy/data
          resources:
            requests:
              cpu: {{ resources.requests.cpu }}
              memory: {{ resources.requests.memory }}
            limits:
              cpu: {{ resources.limits.cpu }}
              memory: {{ resources.limits.memory }}
          livenessProbe:
            httpGet:
              path: /-/healthy
              port: 12345
            initialDelaySeconds: 30
          readinessProbe:
            httpGet:
              path: /-/ready
              port: 12345
            initialDelaySeconds: 10
      volumes:
        - name: config
          configMap:
            name: oculus-self-monitoring-config
        - name: data
          emptyDir: {}
```

## Phase 4: Operator Integration (Days 7-8)

### Step 4.1: Update Image Manager

**File**: `operator/oculus_operator/image_manager.py`

Add Alloy image:

```python
IMAGES = {
    # ... existing images ...
    "alloy": "grafana/alloy",
}

VERSIONS = {
    # ... existing versions ...
    "alloy": "1.4.0",
}
```

### Step 4.2: Update Component Builder

**File**: `operator/oculus_operator/component_builder.py`

Add Alloy builder to the component list:

```python
from oculus_operator.builders.alloy_builder import AlloyBuilder

class ComponentBuilder:
    def __init__(self):
        self.builders = {
            # ... existing builders ...
            "alloy": AlloyBuilder(),
        }

    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        resources = []
        
        # Build in order of dependencies
        # ... existing components ...
        
        # Self-monitoring (last, after gateway)
        if spec.self_monitoring and spec.self_monitoring.enabled:
            resources.extend(
                self.builders["alloy"].build_all(namespace, spec)
            )
        
        return resources
```

### Step 4.3: Update Renderers Init

**File**: `operator/oculus_operator/renderers/__init__.py`

```python
from oculus_operator.renderers.alloy_renderer import AlloyRenderer

__all__ = [
    # ... existing exports ...
    "AlloyRenderer",
]
```

## Phase 5: Testing (Days 9-10)

### Step 5.1: Unit Tests for Config Renderer

**File**: `operator/tests/test_alloy_renderer.py`

```python
import pytest
from oculus_operator.models import OculusSpec, SelfMonitoringConfig
from oculus_operator.renderers.alloy_renderer import AlloyRenderer


def test_alloy_renderer_basic():
    spec = OculusSpec(
        namespace="test-ns",
        storage={"s3": {"endpoint": "http://minio:9000"}},
        self_monitoring=SelfMonitoringConfig(
            enabled=True,
            tenant="test-tenant",
        ),
    )
    
    renderer = AlloyRenderer("test-ns", spec)
    config = renderer.render("config")
    
    assert "test-ns" in config
    assert "test-tenant" in config
    assert "prometheus.remote_write" in config
    assert "loki.write" in config


def test_alloy_renderer_metrics_only():
    spec = OculusSpec(
        namespace="test-ns",
        storage={"s3": {"endpoint": "http://minio:9000"}},
        self_monitoring=SelfMonitoringConfig(
            enabled=True,
            logs={"enabled": False},
        ),
    )
    
    renderer = AlloyRenderer("test-ns", spec)
    config = renderer.render("config")
    
    assert "prometheus.remote_write" in config
    assert "loki.write" not in config
```

### Step 5.2: Unit Tests for Builder

**File**: `operator/tests/test_alloy_builder.py`

```python
import pytest
from oculus_operator.models import OculusSpec, SelfMonitoringConfig
from oculus_operator.builders.alloy_builder import AlloyBuilder


def test_alloy_builder_generates_all_resources():
    spec = OculusSpec(
        namespace="test-ns",
        storage={"s3": {"endpoint": "http://minio:9000"}},
        self_monitoring=SelfMonitoringConfig(enabled=True),
    )
    
    builder = AlloyBuilder()
    resources = builder.build_all("test-ns", spec)
    
    kinds = [r.kind for r in resources]
    assert "ServiceAccount" in kinds
    assert "Role" in kinds
    assert "RoleBinding" in kinds
    assert "ConfigMap" in kinds
    assert "Deployment" in kinds
    assert "Service" in kinds


def test_alloy_builder_disabled():
    spec = OculusSpec(
        namespace="test-ns",
        storage={"s3": {"endpoint": "http://minio:9000"}},
        self_monitoring=SelfMonitoringConfig(enabled=False),
    )
    
    builder = AlloyBuilder()
    resources = builder.build_all("test-ns", spec)
    
    assert len(resources) == 0
```

### Step 5.3: Integration Test

**File**: `operator/tests/integration/test_self_monitoring.py`

```python
import pytest
from oculus_operator.models import OculusSpec
from oculus_operator.component_builder import ComponentBuilder


def test_self_monitoring_integration():
    spec = OculusSpec(
        namespace="integration-test",
        storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
        self_monitoring={"enabled": True, "tenant": "integration"},
        gateway={"enabled": True},
        mimir={"enabled": True},
        loki={"enabled": True},
    )
    
    builder = ComponentBuilder()
    resources = builder.build_all("integration-test", spec)
    
    # Find self-monitoring resources
    sm_resources = [r for r in resources if "self-monitoring" in r.metadata.name]
    
    assert len(sm_resources) >= 5  # SA, Role, RoleBinding, ConfigMap, Deployment
    
    # Verify ConfigMap contains correct gateway URL
    configmap = next(r for r in sm_resources if r.kind == "ConfigMap")
    config_data = configmap.data.get("config.river", "")
    assert "oculus-gateway.integration-test.svc.cluster.local" in config_data
```

## Phase 6: Documentation (Day 11)

### Step 6.1: Update Main Operator README

Add self-monitoring section to `operator/README.md`:

```markdown
## Self-Monitoring

Each Oculus cluster automatically deploys a self-monitoring agent based on
Grafana Alloy. This agent collects metrics and logs from all Oculus components
and sends them through the gateway.

### Configuration

```yaml
selfMonitoring:
  enabled: true
  tenant: "default"
  scrapeInterval: "30s"
```

### Viewing Self-Monitoring Data

In Grafana, use the `default` tenant to query:
- Metrics: Prometheus data source
- Logs: Loki data source
```

### Step 6.2: Create Dedicated Documentation

**File**: `operator/docs/self-monitoring.md`

See `prompts/07_documentation_prompt.md` for full documentation template.

## Deployment Order

The self-monitoring component must be deployed after:

1. **Mimir** - Metrics backend
2. **Loki** - Logs backend
3. **Gateway** - Entry point for data

This ensures the agent has all dependencies available when it starts.

## Rollback Plan

If issues arise:

1. Set `selfMonitoring.enabled: false` in CRD
2. Operator will remove all self-monitoring resources
3. Other components continue operating normally
4. Debug and fix issues
5. Re-enable when ready

## Success Metrics

1. ✅ Self-monitoring pod running and healthy
2. ✅ Metrics visible in Grafana (Prometheus datasource)
3. ✅ Logs visible in Grafana (Loki datasource)
4. ✅ Tenant header correctly applied
5. ✅ Only namespace targets discovered
6. ✅ All tests passing

