# CRD Specification for Ingress Feature

## Overview

This document specifies the exact CRD changes needed to support Ingress resources for both Gateway and Grafana components in the Oculus platform.

## Current State

The CRD already contains a `gateway.ingress` section (lines 380-410 in `helm/oculus-operator/templates/crd.yaml`) with basic configuration:

```yaml
ingress:
  enabled: true
  className: "nginx"
  host: "oculus.example.com"
  tls:
    enabled: true
    secretName: "oculus-tls"
  annotations:
    additionalProperties:
      type: string
```

**Issue**: Missing `pathPrefix` and `labels` support.

## Required Changes

### 1. Enhance Gateway Ingress Configuration

**Location**: `spec.properties.gateway.properties.ingress`

**Changes Needed**:

```yaml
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
      description: "Ingress host (e.g., 'gateway.oculus.example.com')"
    pathPrefix:
      type: string
      default: ""
      description: "Optional path prefix for the ingress (e.g., '/api', '/gateway')"
    pathType:
      type: string
      enum: ["Prefix", "Exact", "ImplementationSpecific"]
      default: "Prefix"
      description: "Path matching type for Kubernetes Ingress"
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
    labels:
      type: object
      additionalProperties:
        type: string
      description: "Additional labels for Ingress resource"
```

### 2. Add Grafana Ingress Configuration

**Location**: `spec.properties.grafana.properties.ingress` (NEW)

**Add after `grafana.hpa` section (around line 305)**:

```yaml
ingress:
  type: object
  description: "Ingress configuration for external Grafana access"
  properties:
    enabled:
      type: boolean
      default: false
      description: "Enable Ingress resource for Grafana"
    className:
      type: string
      default: "nginx"
      description: "Ingress class name (e.g., 'nginx', 'traefik')"
    host:
      type: string
      description: "Ingress host (e.g., 'grafana.oculus.example.com')"
    pathPrefix:
      type: string
      default: ""
      description: "Optional path prefix (e.g., '/grafana'). If set, Grafana will be configured to serve from subpath"
    pathType:
      type: string
      enum: ["Prefix", "Exact", "ImplementationSpecific"]
      default: "Prefix"
      description: "Path matching type for Kubernetes Ingress"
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
      description: "Additional annotations for Ingress resource (e.g., nginx rewrite rules)"
    labels:
      type: object
      additionalProperties:
        type: string
      description: "Additional labels for Ingress resource"
```

## Complete CRD Structure

### Gateway Ingress Section

```yaml
gateway:
  type: object
  description: "Gateway configuration for external access to Oculus cluster"
  properties:
    # ... existing properties (enabled, replicas, version, resources, hpa) ...
    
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
          description: "Ingress host (e.g., 'gateway.oculus.example.com')"
        pathPrefix:
          type: string
          default: ""
          description: "Optional path prefix for the ingress (e.g., '/api', '/gateway')"
        pathType:
          type: string
          enum: ["Prefix", "Exact", "ImplementationSpecific"]
          default: "Prefix"
          description: "Path matching type for Kubernetes Ingress"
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
        labels:
          type: object
          additionalProperties:
            type: string
          description: "Additional labels for Ingress resource"
    
    # ... existing properties (mtls, routing, service, healthCheck) ...
```

### Grafana Ingress Section

```yaml
grafana:
  type: object
  properties:
    # ... existing properties (enabled, replicas, version, resources, hpa) ...
    
    ingress:
      type: object
      description: "Ingress configuration for external Grafana access"
      properties:
        enabled:
          type: boolean
          default: false
          description: "Enable Ingress resource for Grafana"
        className:
          type: string
          default: "nginx"
          description: "Ingress class name (e.g., 'nginx', 'traefik')"
        host:
          type: string
          description: "Ingress host (e.g., 'grafana.oculus.example.com')"
        pathPrefix:
          type: string
          default: ""
          description: "Optional path prefix (e.g., '/grafana'). If set, Grafana will be configured to serve from subpath"
        pathType:
          type: string
          enum: ["Prefix", "Exact", "ImplementationSpecific"]
          default: "Prefix"
          description: "Path matching type for Kubernetes Ingress"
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
          description: "Additional annotations for Ingress resource (e.g., nginx rewrite rules)"
        labels:
          type: object
          additionalProperties:
            type: string
          description: "Additional labels for Ingress resource"
```

## Example OculusPlatform Resource

### Minimal Configuration

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-platform
  namespace: oculus
spec:
  gateway:
    ingress:
      enabled: true
      host: gateway.oculus.example.com
      className: nginx
      tls:
        enabled: true
        secretName: gateway-tls
  
  grafana:
    ingress:
      enabled: true
      host: grafana.oculus.example.com
      className: nginx
      tls:
        enabled: true
        secretName: grafana-tls
```

### Full Configuration with Annotations and Path Prefix

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-platform
  namespace: oculus
spec:
  gateway:
    enabled: true
    replicas: 3
    ingress:
      enabled: true
      className: nginx
      host: oculus.example.com
      pathPrefix: ""
      pathType: Prefix
      tls:
        enabled: true
        secretName: gateway-tls
      annotations:
        nginx.ingress.kubernetes.io/ssl-redirect: "true"
        nginx.ingress.kubernetes.io/proxy-body-size: "100m"
        nginx.ingress.kubernetes.io/proxy-read-timeout: "300"
        nginx.ingress.kubernetes.io/proxy-send-timeout: "300"
        cert-manager.io/cluster-issuer: "letsencrypt-prod"
      labels:
        app.kubernetes.io/component: gateway-ingress
        monitoring: "true"
  
  grafana:
    enabled: true
    replicas: 2
    ingress:
      enabled: true
      className: nginx
      host: oculus.example.com
      pathPrefix: /grafana
      pathType: Prefix
      tls:
        enabled: true
        secretName: grafana-tls
      annotations:
        nginx.ingress.kubernetes.io/ssl-redirect: "true"
        nginx.ingress.kubernetes.io/rewrite-target: /$2
        nginx.ingress.kubernetes.io/configuration-snippet: |
          rewrite ^(/grafana)$ $1/ redirect;
        cert-manager.io/cluster-issuer: "letsencrypt-prod"
      labels:
        app.kubernetes.io/component: grafana-ingress
        monitoring: "true"
```

### Traefik Ingress Controller Example

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-platform
  namespace: oculus
spec:
  gateway:
    ingress:
      enabled: true
      className: traefik
      host: gateway.oculus.example.com
      tls:
        enabled: true
        secretName: gateway-tls
      annotations:
        traefik.ingress.kubernetes.io/router.entrypoints: websecure
        traefik.ingress.kubernetes.io/router.tls: "true"
        traefik.ingress.kubernetes.io/router.middlewares: default-compress@kubernetescrd
  
  grafana:
    ingress:
      enabled: true
      className: traefik
      host: grafana.oculus.example.com
      pathPrefix: /grafana
      tls:
        enabled: true
        secretName: grafana-tls
      annotations:
        traefik.ingress.kubernetes.io/router.entrypoints: websecure
        traefik.ingress.kubernetes.io/router.tls: "true"
        traefik.ingress.kubernetes.io/router.middlewares: default-stripprefix@kubernetescrd
```

## Validation Rules

### Required Fields
- If `ingress.enabled` is `true`:
  - `host` is required
  - If `tls.enabled` is `true`, `tls.secretName` is required

### Constraints
- `pathPrefix` must start with `/` if not empty
- `pathPrefix` must not end with `/`
- `className` should be a valid ingress class name
- `pathType` must be one of: `Prefix`, `Exact`, `ImplementationSpecific`

### Dependencies
- Ingress controller must be installed in the cluster
- TLS secret must exist before creating OculusPlatform resource (if TLS is enabled)
- If using cert-manager annotations, cert-manager must be installed

## Migration Path

### From Existing Deployments

1. **No Ingress Currently**: Simply add ingress configuration to CRD
2. **Manual Ingress Exists**: 
   - Document current ingress configuration
   - Add equivalent configuration to OculusPlatform CRD
   - Delete manual ingress
   - Apply updated OculusPlatform

### Backward Compatibility

- `gateway.ingress.enabled` defaults to `true` (existing behavior)
- `grafana.ingress.enabled` defaults to `false` (opt-in)
- `pathPrefix` defaults to `""` (root path)
- Existing gateway ingress configurations should continue to work
- New fields (`pathPrefix`, `labels`, `pathType`) are optional

## Considerations

### Gateway Ingress
- Gateway (Traefik) itself is already an ingress/proxy
- Kubernetes Ingress sits in front of Traefik gateway
- Ingress → Gateway (Traefik) → Backend Services
- Consider whether to use Ingress or LoadBalancer service for gateway

### Grafana Ingress
- Requires Grafana configuration changes if using path prefix
- `GF_SERVER_ROOT_URL` must be set to include path prefix
- `GF_SERVER_SERVE_FROM_SUB_PATH` must be enabled for subpath hosting
- Session cookies need correct path configuration

### Path Rewriting
- NGINX: Uses annotations for path rewriting
- Traefik: Uses middleware (StripPrefix)
- Configuration varies by ingress controller

### Common Annotations by Use Case

#### SSL/TLS Enforcement
```yaml
nginx.ingress.kubernetes.io/ssl-redirect: "true"
nginx.ingress.kubernetes.io/force-ssl-redirect: "true"
```

#### Large Request Bodies (for metrics/logs ingestion)
```yaml
nginx.ingress.kubernetes.io/proxy-body-size: "100m"
```

#### Timeouts (for long-running queries)
```yaml
nginx.ingress.kubernetes.io/proxy-read-timeout: "300"
nginx.ingress.kubernetes.io/proxy-send-timeout: "300"
```

#### WebSocket Support
```yaml
nginx.ingress.kubernetes.io/websocket-services: "gateway-service"
```

#### cert-manager Integration
```yaml
cert-manager.io/cluster-issuer: "letsencrypt-prod"
cert-manager.io/acme-challenge-type: "http01"
```

## Implementation Notes

1. **Order of Operations**: Ingress should be created after Service resources
2. **Status Updates**: Track ingress creation in OculusPlatform status
3. **Error Handling**: Validate ingress class exists before creating ingress
4. **Cleanup**: Delete ingress when `enabled` is set to `false`
5. **Update Handling**: Detect ingress changes and update resource accordingly

## Testing Checklist

- [ ] CRD validation accepts valid ingress configurations
- [ ] CRD validation rejects invalid configurations
- [ ] Gateway ingress is created when enabled
- [ ] Gateway ingress is deleted when disabled
- [ ] Grafana ingress is created when enabled
- [ ] Grafana ingress is deleted when disabled
- [ ] Path prefix works correctly
- [ ] TLS configuration is applied correctly
- [ ] Annotations are injected correctly
- [ ] Labels are applied correctly
- [ ] Works with NGINX ingress controller
- [ ] Works with Traefik ingress controller
- [ ] Grafana serves correctly from subpath

