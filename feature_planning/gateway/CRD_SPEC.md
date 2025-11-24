# Oculus Gateway CRD Specification

## Overview

This document defines the CRD schema additions required to support the Oculus Gateway component in the OculusPlatform resource.

## CRD Schema Addition

### Location

Add the following to the OculusPlatform CRD at `operator/k8s/crd.yaml` under `spec.properties`.

### Complete Gateway Specification

```yaml
gateway:
  type: object
  description: "Gateway configuration for external access to Oculus cluster"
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
      description: "Traefik image version/tag"
    
    # Resource configuration
    resources:
      type: object
      description: "Resource configuration for gateway pods"
      properties:
        requests:
          type: object
          properties:
            cpu:
              type: string
              description: "CPU request (e.g., '200m', '1')"
              default: "200m"
            memory:
              type: string
              description: "Memory request (e.g., '256Mi', '1Gi')"
              default: "256Mi"
        limits:
          type: object
          properties:
            cpu:
              type: string
              description: "CPU limit (e.g., '1000m', '2')"
              default: "1000m"
            memory:
              type: string
              description: "Memory limit (e.g., '512Mi', '2Gi')"
              default: "512Mi"
    
    # Horizontal Pod Autoscaler configuration
    hpa:
      type: object
      description: "Horizontal Pod Autoscaler configuration"
      properties:
        enabled:
          type: boolean
          default: false
          description: "Enable HPA for gateway"
        minReplicas:
          type: integer
          minimum: 1
          default: 2
          description: "Minimum number of replicas"
        maxReplicas:
          type: integer
          minimum: 1
          maximum: 100
          default: 10
          description: "Maximum number of replicas"
        targetCpuUtilization:
          type: integer
          minimum: 1
          maximum: 100
          default: 70
          description: "Target CPU utilization percentage"
        targetMemoryUtilization:
          type: integer
          minimum: 1
          maximum: 100
          default: 80
          description: "Target memory utilization percentage"
    
    # Ingress configuration
    ingress:
      type: object
      description: "Ingress configuration for external access"
      properties:
        enabled:
          type: boolean
          default: true
          description: "Enable Ingress resource"
        className:
          type: string
          default: "nginx"
          description: "Ingress class name (e.g., 'nginx', 'traefik')"
        host:
          type: string
          description: "Ingress host (e.g., 'oculus.example.com')"
        tls:
          type: object
          description: "TLS configuration for Ingress"
          properties:
            enabled:
              type: boolean
              default: true
              description: "Enable TLS for Ingress"
            secretName:
              type: string
              description: "Name of secret containing TLS certificate"
        annotations:
          type: object
          additionalProperties:
            type: string
          description: "Additional annotations for Ingress resource"
          example:
            cert-manager.io/cluster-issuer: "letsencrypt-prod"
            nginx.ingress.kubernetes.io/ssl-redirect: "true"
    
    # mTLS configuration
    mtls:
      type: object
      description: "Mutual TLS configuration for agent authentication"
      properties:
        enabled:
          type: boolean
          default: false
          description: "Enable mTLS for agent connections"
        caSecretName:
          type: string
          description: "Name of secret containing CA certificate for client verification"
        serverCertSecretName:
          type: string
          description: "Name of secret containing server certificate and key"
        clientAuth:
          type: string
          enum:
            - "NoClientCert"
            - "RequestClientCert"
            - "RequireAnyClientCert"
            - "VerifyClientCertIfGiven"
            - "RequireAndVerifyClientCert"
          default: "RequireAndVerifyClientCert"
          description: "Client authentication mode for mTLS"
    
    # Routing configuration
    routing:
      type: object
      description: "Routing and middleware configuration"
      properties:
        enableCompression:
          type: boolean
          default: true
          description: "Enable gzip compression for responses"
        enableAccessLog:
          type: boolean
          default: true
          description: "Enable access logging"
        enableMetrics:
          type: boolean
          default: true
          description: "Enable Prometheus metrics endpoint"
        rateLimit:
          type: object
          description: "Rate limiting configuration"
          properties:
            enabled:
              type: boolean
              default: false
              description: "Enable rate limiting"
            average:
              type: integer
              minimum: 1
              description: "Average number of requests per second"
            burst:
              type: integer
              minimum: 1
              description: "Maximum burst size"
            period:
              type: string
              default: "1s"
              description: "Time period for rate limiting (e.g., '1s', '1m')"
        cors:
          type: object
          description: "CORS configuration"
          properties:
            enabled:
              type: boolean
              default: false
              description: "Enable CORS"
            allowOrigins:
              type: array
              items:
                type: string
              description: "Allowed origins for CORS"
            allowMethods:
              type: array
              items:
                type: string
              default: ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
              description: "Allowed HTTP methods"
            allowHeaders:
              type: array
              items:
                type: string
              description: "Allowed headers"
        timeout:
          type: object
          description: "Timeout configuration"
          properties:
            read:
              type: string
              default: "60s"
              description: "Read timeout"
            write:
              type: string
              default: "60s"
              description: "Write timeout"
            idle:
              type: string
              default: "180s"
              description: "Idle timeout"
    
    # Service configuration
    service:
      type: object
      description: "Service configuration"
      properties:
        type:
          type: string
          enum: ["ClusterIP", "NodePort", "LoadBalancer"]
          default: "LoadBalancer"
          description: "Service type"
        annotations:
          type: object
          additionalProperties:
            type: string
          description: "Service annotations"
        loadBalancerIP:
          type: string
          description: "Specific LoadBalancer IP (if type is LoadBalancer)"
        externalTrafficPolicy:
          type: string
          enum: ["Cluster", "Local"]
          default: "Cluster"
          description: "External traffic policy"
    
    # Backend health check configuration
    healthCheck:
      type: object
      description: "Backend health check configuration"
      properties:
        enabled:
          type: boolean
          default: true
          description: "Enable backend health checks"
        path:
          type: string
          default: "/ready"
          description: "Health check path"
        interval:
          type: string
          default: "10s"
          description: "Health check interval"
        timeout:
          type: string
          default: "3s"
          description: "Health check timeout"
```

## Pydantic Model Definitions

### Location

Add the following models to `operator/src/oculus_operator/models.py`.

### Model Classes

```python
from typing import Optional, Dict, List
from pydantic import BaseModel, Field, ConfigDict

class GatewayTLSConfig(BaseModel):
    """Gateway Ingress TLS configuration."""
    model_config = ConfigDict(populate_by_name=True)
    
    enabled: bool = Field(default=True, description="Enable TLS for Ingress")
    secret_name: Optional[str] = Field(None, alias="secretName", description="TLS secret name")


class GatewayIngressConfig(BaseModel):
    """Gateway Ingress configuration."""
    model_config = ConfigDict(populate_by_name=True)
    
    enabled: bool = Field(default=True, description="Enable Ingress resource")
    class_name: str = Field(default="nginx", alias="className", description="Ingress class name")
    host: Optional[str] = Field(None, description="Ingress hostname")
    tls: Optional[GatewayTLSConfig] = Field(None, description="TLS configuration")
    annotations: Optional[Dict[str, str]] = Field(None, description="Ingress annotations")


class GatewayMTLSConfig(BaseModel):
    """Gateway mTLS configuration."""
    model_config = ConfigDict(populate_by_name=True)
    
    enabled: bool = Field(default=False, description="Enable mTLS")
    ca_secret_name: Optional[str] = Field(None, alias="caSecretName", description="CA certificate secret")
    server_cert_secret_name: Optional[str] = Field(None, alias="serverCertSecretName", description="Server certificate secret")
    client_auth: str = Field(
        default="RequireAndVerifyClientCert",
        alias="clientAuth",
        description="Client authentication mode"
    )
    
    @field_validator('client_auth')
    @classmethod
    def validate_client_auth(cls, v: str) -> str:
        """Validate client auth mode."""
        valid_modes = [
            "NoClientCert",
            "RequestClientCert",
            "RequireAnyClientCert",
            "VerifyClientCertIfGiven",
            "RequireAndVerifyClientCert"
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
    allow_origins: Optional[List[str]] = Field(None, alias="allowOrigins", description="Allowed origins")
    allow_methods: List[str] = Field(
        default=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        alias="allowMethods",
        description="Allowed methods"
    )
    allow_headers: Optional[List[str]] = Field(None, alias="allowHeaders", description="Allowed headers")


class GatewayTimeoutConfig(BaseModel):
    """Gateway timeout configuration."""
    model_config = ConfigDict(populate_by_name=True)
    
    read: str = Field(default="60s", description="Read timeout")
    write: str = Field(default="60s", description="Write timeout")
    idle: str = Field(default="180s", description="Idle timeout")


class GatewayRoutingConfig(BaseModel):
    """Gateway routing configuration."""
    model_config = ConfigDict(populate_by_name=True)
    
    enable_compression: bool = Field(default=True, alias="enableCompression")
    enable_access_log: bool = Field(default=True, alias="enableAccessLog")
    enable_metrics: bool = Field(default=True, alias="enableMetrics")
    rate_limit: Optional[GatewayRateLimitConfig] = Field(None, alias="rateLimit")
    cors: Optional[GatewayCORSConfig] = Field(None)
    timeout: Optional[GatewayTimeoutConfig] = Field(None)


class GatewayServiceConfig(BaseModel):
    """Gateway service configuration."""
    model_config = ConfigDict(populate_by_name=True)
    
    type: str = Field(default="LoadBalancer", description="Service type")
    annotations: Optional[Dict[str, str]] = Field(None, description="Service annotations")
    load_balancer_ip: Optional[str] = Field(None, alias="loadBalancerIP")
    external_traffic_policy: str = Field(default="Cluster", alias="externalTrafficPolicy")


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
    
    ingress: Optional[GatewayIngressConfig] = Field(None, description="Ingress configuration")
    mtls: Optional[GatewayMTLSConfig] = Field(None, description="mTLS configuration")
    routing: Optional[GatewayRoutingConfig] = Field(
        default_factory=GatewayRoutingConfig,
        description="Routing configuration"
    )
    service: Optional[GatewayServiceConfig] = Field(
        default_factory=GatewayServiceConfig,
        description="Service configuration"
    )
    health_check: Optional[GatewayHealthCheckConfig] = Field(
        default_factory=GatewayHealthCheckConfig,
        alias="healthCheck",
        description="Health check configuration"
    )
```

### Update OculusSpec

Add the gateway field to the `OculusSpec` class:

```python
class OculusSpec(BaseModel):
    """Oculus platform specification."""
    # ... existing fields ...
    
    gateway: Optional[GatewayConfig] = Field(
        default_factory=lambda: GatewayConfig(
            replicas=3,
            version="3.0",
            enabled=True
        ),
        description="Gateway configuration"
    )
```

## Example Usage

### Minimal Configuration

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-oculus
spec:
  gateway:
    enabled: true
    replicas: 3
```

### Full Configuration with mTLS

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-oculus
spec:
  gateway:
    enabled: true
    replicas: 3
    version: "3.0"
    
    resources:
      requests:
        cpu: 500m
        memory: 512Mi
      limits:
        cpu: 2000m
        memory: 1Gi
    
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
      targetCpuUtilization: 70
      targetMemoryUtilization: 80
    
    ingress:
      enabled: true
      className: nginx
      host: oculus.example.com
      tls:
        enabled: true
        secretName: oculus-tls
      annotations:
        cert-manager.io/cluster-issuer: letsencrypt-prod
        nginx.ingress.kubernetes.io/ssl-redirect: "true"
    
    mtls:
      enabled: true
      caSecretName: oculus-ca
      serverCertSecretName: oculus-server-cert
      clientAuth: RequireAndVerifyClientCert
    
    routing:
      enableCompression: true
      enableAccessLog: true
      enableMetrics: true
      rateLimit:
        enabled: true
        average: 1000
        burst: 500
        period: 1s
      cors:
        enabled: true
        allowOrigins:
          - https://grafana.example.com
        allowMethods:
          - GET
          - POST
        allowHeaders:
          - Content-Type
          - Authorization
      timeout:
        read: 60s
        write: 60s
        idle: 180s
    
    service:
      type: LoadBalancer
      externalTrafficPolicy: Local
      annotations:
        service.beta.kubernetes.io/aws-load-balancer-type: nlb
    
    healthCheck:
      enabled: true
      path: /ready
      interval: 10s
      timeout: 3s
```

### Configuration for Different Environments

#### Development

```yaml
gateway:
  enabled: true
  replicas: 1
  resources:
    requests:
      cpu: 100m
      memory: 128Mi
    limits:
      cpu: 500m
      memory: 256Mi
  ingress:
    enabled: false
  mtls:
    enabled: false
  service:
    type: NodePort
```

#### Production

```yaml
gateway:
  enabled: true
  replicas: 5
  resources:
    requests:
      cpu: 1000m
      memory: 1Gi
    limits:
      cpu: 4000m
      memory: 2Gi
  hpa:
    enabled: true
    minReplicas: 5
    maxReplicas: 20
    targetCpuUtilization: 60
  ingress:
    enabled: true
    className: nginx
    host: oculus.prod.example.com
    tls:
      enabled: true
      secretName: oculus-prod-tls
  mtls:
    enabled: true
    caSecretName: oculus-prod-ca
    serverCertSecretName: oculus-prod-server-cert
  routing:
    rateLimit:
      enabled: true
      average: 5000
      burst: 2000
  service:
    type: LoadBalancer
    externalTrafficPolicy: Local
```

## Validation Rules

### CRD Level Validation

1. **Replicas**: Must be between 1 and 10
2. **HPA**: `minReplicas` must be ≤ `maxReplicas`
3. **Client Auth**: Must be one of the enum values
4. **Service Type**: Must be ClusterIP, NodePort, or LoadBalancer

### Application Level Validation

1. If `mtls.enabled = true`, then `caSecretName` and `serverCertSecretName` must be provided
2. If `ingress.tls.enabled = true` and `ingress.host` is provided, then `secretName` should be provided (or warn)
3. If `rateLimit.enabled = true`, then `average` must be provided
4. If `hpa.enabled = true`, at least one of `targetCpuUtilization` or `targetMemoryUtilization` must be set

## Migration Guide

### From Manual Gateway to Operator-Managed

1. Export existing gateway configuration
2. Map to CRD schema
3. Create OculusPlatform resource with gateway config
4. Operator will reconcile and update/recreate resources

### Disabling Gateway

To disable the gateway temporarily:

```yaml
gateway:
  enabled: false
```

The operator will remove gateway resources but keep backend components running.

## Backward Compatibility

- Gateway is optional and disabled by default in v1 (for backward compatibility)
- Existing deployments without gateway config will continue to work
- Gateway can be enabled/disabled without affecting other components
- Direct access to backend services remains available (ClusterIP services)

