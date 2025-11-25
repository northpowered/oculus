# Oculus Gateway Implementation Plan

## Executive Summary

This document provides a detailed implementation plan for adding the `oculus-gateway` component to the Oculus operator. The gateway will be based on Traefik and will serve as the primary entrypoint for all external traffic to the Oculus cluster, including queries from Grafana and data ingestion from Alloy agents.

## Goals and Objectives

### Primary Goals
1. Provide a unified entrypoint for all external traffic to Oculus
2. Enable secure mTLS communication with Alloy agents
3. Support horizontal scaling for high availability and performance
4. Implement intelligent routing to observability backends
5. Expose metrics for gateway monitoring

### Secondary Goals
1. Support rate limiting and traffic shaping
2. Enable request tracing and logging
3. Provide flexible configuration through CRD
4. Support multiple ingress methods (LoadBalancer, Ingress, NodePort)

## Technical Architecture

### Component Overview

The gateway consists of the following components:

1. **Traefik Proxy**: Core reverse proxy and load balancer
2. **ConfigMaps**: Static and dynamic configuration
3. **Secrets**: TLS certificates for mTLS
4. **Service**: ClusterIP service for internal routing
5. **Ingress**: External access configuration
6. **RBAC**: ServiceAccount, Role, RoleBinding

### Routing Strategy

#### Write Path (Data Ingestion)
```
External Agent/Alloy
    ↓ (mTLS)
Oculus Gateway
    ↓
    ├─→ /api/v1/push (Mimir) → mimir-distributor:8080
    ├─→ /loki/api/v1/push (Loki) → loki-distributor:8080
    └─→ /api/v2/spans (Tempo) → tempo-distributor:8080
```

#### Query Path (Data Retrieval)
```
Grafana/External Client
    ↓ (TLS)
Oculus Gateway
    ↓
    ├─→ /prometheus/* (Mimir) → mimir-query-frontend:8080
    ├─→ /loki/api/v1/query* (Loki) → loki-query-frontend:8080
    └─→ /api/traces/* (Tempo) → tempo-query-frontend:8080
```

### Deployment Model

- **Deployment Type**: Kubernetes Deployment (stateless)
- **Replicas**: Configurable (default: 3)
- **HPA Support**: Yes (CPU and memory based)
- **Anti-Affinity**: Yes (pod anti-affinity rules)
- **Resource Management**: Configurable requests/limits

### Security Model

#### mTLS Configuration
1. **Server Certificate**: Gateway presents certificate to clients
2. **Client Certificate**: Clients (Alloy agents) present certificate for authentication
3. **CA Certificate**: Gateway validates client certificates against CA
4. **Certificate Rotation**: Support for cert-manager integration

#### Authentication & Authorization
1. **mTLS Authentication**: For Alloy agents
2. **Bearer Token Auth**: For API clients (optional)
3. **Tenant Isolation**: Header-based tenant routing (X-Scope-OrgID)

## Implementation Details

### 1. CRD Schema Extension

Add the following to the OculusPlatform CRD spec:

```yaml
gateway:
  type: object
  properties:
    enabled:
      type: boolean
      default: true
      description: "Enable gateway component"
    replicas:
      type: integer
      minimum: 1
      maximum: 10
      default: 3
      description: "Number of gateway replicas"
    version:
      type: string
      default: "3.0"
      description: "Traefik version"
    resources:
      type: object
      properties:
        requests:
          type: object
          properties:
            cpu:
              type: string
              default: "200m"
            memory:
              type: string
              default: "256Mi"
        limits:
          type: object
          properties:
            cpu:
              type: string
              default: "1000m"
            memory:
              type: string
              default: "512Mi"
    hpa:
      type: object
      properties:
        enabled:
          type: boolean
          default: false
        minReplicas:
          type: integer
          minimum: 1
          default: 2
        maxReplicas:
          type: integer
          minimum: 1
          maximum: 100
          default: 10
        targetCpuUtilization:
          type: integer
          minimum: 1
          maximum: 100
          default: 70
        targetMemoryUtilization:
          type: integer
          minimum: 1
          maximum: 100
          default: 80
    ingress:
      type: object
      properties:
        enabled:
          type: boolean
          default: true
        className:
          type: string
          default: "nginx"
        host:
          type: string
          description: "Ingress host (e.g., oculus.example.com)"
        tls:
          type: object
          properties:
            enabled:
              type: boolean
              default: true
            secretName:
              type: string
              description: "TLS secret name"
        annotations:
          type: object
          additionalProperties:
            type: string
    mtls:
      type: object
      properties:
        enabled:
          type: boolean
          default: false
          description: "Enable mTLS for agent connections"
        caSecretName:
          type: string
          description: "Secret containing CA certificate"
        serverCertSecretName:
          type: string
          description: "Secret containing server certificate"
        clientAuth:
          type: string
          enum: ["NoClientCert", "RequestClientCert", "RequireAnyClientCert", "VerifyClientCertIfGiven", "RequireAndVerifyClientCert"]
          default: "RequireAndVerifyClientCert"
    routing:
      type: object
      properties:
        enableCompression:
          type: boolean
          default: true
        enableAccessLog:
          type: boolean
          default: true
        rateLimit:
          type: object
          properties:
            enabled:
              type: boolean
              default: false
            average:
              type: integer
              description: "Average requests per second"
            burst:
              type: integer
              description: "Maximum burst size"
```

### 2. Pydantic Models

Create the following models in `operator/src/oculus_operator/models.py`:

```python
class GatewayTLSConfig(BaseModel):
    """Gateway TLS configuration."""
    enabled: bool = Field(default=True)
    secret_name: Optional[str] = Field(None, alias="secretName")

class GatewayIngressConfig(BaseModel):
    """Gateway Ingress configuration."""
    enabled: bool = Field(default=True)
    class_name: str = Field(default="nginx", alias="className")
    host: Optional[str] = Field(None)
    tls: Optional[GatewayTLSConfig] = Field(None)
    annotations: Optional[Dict[str, str]] = Field(None)

class GatewayMTLSConfig(BaseModel):
    """Gateway mTLS configuration."""
    enabled: bool = Field(default=False)
    ca_secret_name: Optional[str] = Field(None, alias="caSecretName")
    server_cert_secret_name: Optional[str] = Field(None, alias="serverCertSecretName")
    client_auth: str = Field(default="RequireAndVerifyClientCert", alias="clientAuth")

class GatewayRateLimitConfig(BaseModel):
    """Gateway rate limiting configuration."""
    enabled: bool = Field(default=False)
    average: Optional[int] = Field(None)
    burst: Optional[int] = Field(None)

class GatewayRoutingConfig(BaseModel):
    """Gateway routing configuration."""
    enable_compression: bool = Field(default=True, alias="enableCompression")
    enable_access_log: bool = Field(default=True, alias="enableAccessLog")
    rate_limit: Optional[GatewayRateLimitConfig] = Field(None, alias="rateLimit")

class GatewayConfig(ComponentConfig):
    """Gateway component configuration."""
    ingress: Optional[GatewayIngressConfig] = Field(None)
    mtls: Optional[GatewayMTLSConfig] = Field(None)
    routing: Optional[GatewayRoutingConfig] = Field(None)
```

Then add to `OculusSpec`:

```python
gateway: Optional[GatewayConfig] = Field(
    default_factory=lambda: GatewayConfig(replicas=3, version="3.0"),
    description="Gateway configuration"
)
```

### 3. Gateway Builder

Create `operator/src/oculus_operator/builders/gateway_builder.py`:

**Key Methods:**
- `build_all()`: Orchestrate all resource generation
- `_build_rbac()`: Generate ServiceAccount, Role, RoleBinding
- `_build_static_config()`: Generate static Traefik configuration
- `_build_dynamic_config()`: Generate dynamic routing configuration
- `_build_deployment()`: Generate Deployment
- `_build_service()`: Generate Service (ClusterIP and optional LoadBalancer)
- `_build_ingress()`: Generate Ingress resource
- `_build_mtls_config()`: Generate mTLS configuration

**Resources Generated:**
1. ServiceAccount: `oculus-gateway`
2. Role: `oculus-gateway` (read ConfigMaps, Secrets)
3. RoleBinding: `oculus-gateway`
4. ConfigMap: `oculus-gateway-static-config` (Traefik static config)
5. ConfigMap: `oculus-gateway-dynamic-config` (routing rules)
6. Deployment: `oculus-gateway`
7. Service: `oculus-gateway` (ClusterIP)
8. Service: `oculus-gateway-metrics` (metrics endpoint)
9. Ingress: `oculus-gateway` (optional)

### 4. Traefik Configuration Templates

Create `operator/src/oculus_operator/templates/gateway_config.py`:

#### Static Configuration
```yaml
# EntryPoints
entryPoints:
  web:
    address: ":8080"
  websecure:
    address: ":8443"
    http:
      tls:
        options: default
  metrics:
    address: ":9090"

# Providers
providers:
  file:
    directory: /etc/traefik/dynamic
    watch: true

# API and Dashboard
api:
  dashboard: false
  insecure: false

# Metrics
metrics:
  prometheus:
    entryPoint: metrics
    addEntryPointsLabels: true
    addServicesLabels: true

# Logging
log:
  level: INFO

# Access Logs (optional)
accessLog:
  format: json
```

#### Dynamic Configuration (Routing Rules)
```yaml
http:
  routers:
    # Mimir Write Path
    mimir-write:
      rule: "PathPrefix(`/api/v1/push`)"
      service: mimir-distributor
      entryPoints:
        - websecure
      middlewares:
        - tenant-header
        
    # Mimir Query Path
    mimir-query:
      rule: "PathPrefix(`/prometheus/`)"
      service: mimir-query-frontend
      entryPoints:
        - websecure
      middlewares:
        - tenant-header
        - strip-prefix-prometheus
        
    # Loki Write Path
    loki-write:
      rule: "PathPrefix(`/loki/api/v1/push`)"
      service: loki-distributor
      entryPoints:
        - websecure
      middlewares:
        - tenant-header
        
    # Loki Query Path
    loki-query:
      rule: "PathPrefix(`/loki/api/v1/query`)"
      service: loki-query-frontend
      entryPoints:
        - websecure
      middlewares:
        - tenant-header
        
    # Tempo Write Path
    tempo-write:
      rule: "PathPrefix(`/api/v2/spans`) || PathPrefix(`/v1/traces`)"
      service: tempo-distributor
      entryPoints:
        - websecure
      middlewares:
        - tenant-header
        
    # Tempo Query Path
    tempo-query:
      rule: "PathPrefix(`/api/traces/`)"
      service: tempo-query-frontend
      entryPoints:
        - websecure
      middlewares:
        - tenant-header

  services:
    mimir-distributor:
      loadBalancer:
        servers:
          - url: "http://mimir-distributor:8080"
        healthCheck:
          path: /ready
          interval: 10s
          
    mimir-query-frontend:
      loadBalancer:
        servers:
          - url: "http://mimir-query-frontend:8080"
        healthCheck:
          path: /ready
          interval: 10s
          
    loki-distributor:
      loadBalancer:
        servers:
          - url: "http://loki-distributor:8080"
        healthCheck:
          path: /ready
          interval: 10s
          
    loki-query-frontend:
      loadBalancer:
        servers:
          - url: "http://loki-query-frontend:8080"
        healthCheck:
          path: /ready
          interval: 10s
          
    tempo-distributor:
      loadBalancer:
        servers:
          - url: "http://tempo-distributor:8080"
        healthCheck:
          path: /ready
          interval: 10s
          
    tempo-query-frontend:
      loadBalancer:
        servers:
          - url: "http://tempo-query-frontend:8080"
        healthCheck:
          path: /ready
          interval: 10s

  middlewares:
    tenant-header:
      headers:
        customRequestHeaders:
          X-Scope-OrgID: "default"
          
    strip-prefix-prometheus:
      stripPrefix:
        prefixes:
          - "/prometheus"
```

### 5. Integration Steps

#### Update ComponentBuilder
```python
# In component_builder.py
from oculus_operator.builders.gateway_builder import GatewayBuilder

class ComponentBuilder:
    def __init__(self):
        self.builders = {
            'mimir': MimirBuilder(),
            'loki': LokiBuilder(),
            'tempo': TempoBuilder(),
            'grafana': GrafanaBuilder(),
            'consul': ConsulBuilder(),
            'minio': MinIOBuilder(),
            'gateway': GatewayBuilder(),  # Add gateway
        }
    
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        # ... existing code ...
        
        # Build Gateway last (after observability components)
        if 'gateway' in self.builders:
            try:
                gateway_resources = self.builders['gateway'].build_all(namespace, spec)
                all_resources.extend(gateway_resources)
                self.logger.info(f"Built {len(gateway_resources)} Gateway resources")
            except Exception as e:
                self.logger.error(f"Error building Gateway resources: {e}", exc_info=True)
```

#### Update ImageManager
```python
# In image_manager.py
IMAGE_REPOS = {
    # ... existing repos ...
    'gateway': 'traefik',  # or 'traefik/traefik'
}

DEFAULT_VERSIONS = {
    # ... existing versions ...
    'gateway': '3.0',
}
```

#### Update BaseComponentBuilder
```python
# In base.py
def _get_component_config(self, spec: OculusSpec):
    # ... existing conditions ...
    elif self.component_name == 'gateway':
        return spec.gateway
    return None
```

### 6. Deployment Order

The gateway should be deployed in the following order:

1. **Before Gateway**:
   - Consul (if needed)
   - MinIO (if enabled)
   - Mimir components
   - Loki components
   - Tempo components
   - Grafana

2. **Gateway Deployment**:
   - RBAC resources
   - ConfigMaps
   - Deployment
   - Services
   - Ingress

This ensures that all backend services are available before the gateway starts routing traffic.

### 7. Health Checks and Monitoring

#### Health Endpoints
- Readiness Probe: `GET /ping` on port 8080
- Liveness Probe: `GET /ping` on port 8080
- Metrics: `GET /metrics` on port 9090

#### Metrics to Expose
- Request count by route
- Request duration by route
- Active connections
- Backend health status
- TLS handshake metrics
- Error rates

### 8. Testing Strategy

#### Unit Tests
- Test GatewayBuilder resource generation
- Test configuration template rendering
- Test CRD validation
- Test model serialization

#### Integration Tests
- Deploy gateway with Mimir, Loki, Tempo
- Test routing to each backend
- Test mTLS authentication
- Test HPA scaling

#### End-to-End Tests
- Test full write path from Alloy to Mimir/Loki/Tempo
- Test full query path from Grafana
- Test certificate rotation
- Test failover scenarios

## Risk Assessment

### High Priority Risks

1. **Certificate Management Complexity**
   - Risk: Complex mTLS setup may be error-prone
   - Mitigation: Provide clear documentation and examples
   - Mitigation: Integrate with cert-manager for automation

2. **Routing Rule Conflicts**
   - Risk: Overlapping path rules may cause routing issues
   - Mitigation: Design clear, non-overlapping path prefixes
   - Mitigation: Add validation in operator

3. **Performance Bottleneck**
   - Risk: Gateway could become a bottleneck
   - Mitigation: Support HPA for automatic scaling
   - Mitigation: Load test and optimize configuration

### Medium Priority Risks

1. **Configuration Drift**
   - Risk: Manual changes to Traefik config outside operator
   - Mitigation: Use immutable ConfigMaps
   - Mitigation: Monitor for configuration changes

2. **Backward Compatibility**
   - Risk: Existing deployments may break
   - Mitigation: Gateway is optional (enabled by default)
   - Mitigation: Provide migration guide

## Success Metrics

### Functional Metrics
- All routing paths work correctly
- mTLS authentication succeeds
- HPA scales as expected
- Metrics are exposed and accurate

### Performance Metrics
- Request latency < 10ms (p50)
- Request latency < 50ms (p99)
- Throughput > 10k req/s per replica
- Zero request loss during scaling

### Operational Metrics
- Deployment time < 2 minutes
- Configuration updates apply < 30 seconds
- Certificate rotation succeeds without downtime

## Timeline Estimate

| Phase | Duration | Dependencies |
|-------|----------|--------------|
| Phase 1: Design & Spec | 2 days | None |
| Phase 2: Core Implementation | 5 days | Phase 1 |
| Phase 3: Security & mTLS | 3 days | Phase 2 |
| Phase 4: Integration | 3 days | Phase 2, 3 |
| Phase 5: Testing | 3 days | Phase 4 |
| Phase 6: Documentation | 2 days | Phase 5 |
| **Total** | **18 days** | |

## Open Questions

1. Should gateway be enabled by default?
   - **Recommendation**: Yes, for new deployments
   
2. Should we support multiple gateway instances for different purposes?
   - **Recommendation**: Not in v1, add if needed later
   
3. How should we handle certificate rotation?
   - **Recommendation**: Integrate with cert-manager, document manual process
   
4. Should we support both Ingress and LoadBalancer simultaneously?
   - **Recommendation**: Yes, make both optional and configurable

5. What should be the default ingress class?
   - **Recommendation**: Make it configurable, default to "nginx"

## Next Steps

1. Review and approve this implementation plan
2. Begin CRD schema updates
3. Follow the agent prompts in sequence
4. Track implementation progress
5. Update plan based on learnings

