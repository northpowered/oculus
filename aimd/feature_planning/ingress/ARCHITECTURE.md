# Ingress Architecture for Oculus Platform

## Overview

This document describes the technical architecture for Kubernetes Ingress resources in the Oculus platform, covering both Gateway (Traefik) and Grafana components.

## System Architecture

### High-Level Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                        External World                            │
│                    (Agents, Users, APIs)                         │
└────────────────────┬───────────────────┬────────────────────────┘
                     │                   │
                     │ HTTPS             │ HTTPS
                     │                   │
         ┌───────────▼──────┐   ┌───────▼───────────┐
         │  Gateway Ingress │   │  Grafana Ingress  │
         │  (Kubernetes)    │   │  (Kubernetes)     │
         └───────────┬──────┘   └───────┬───────────┘
                     │                   │
         ┌───────────▼──────────┐   ┌───▼──────────┐
         │  Gateway Service     │   │  Grafana Svc │
         │  (ClusterIP/LB)      │   │  (ClusterIP) │
         └───────────┬──────────┘   └───┬──────────┘
                     │                   │
         ┌───────────▼──────────┐   ┌───▼──────────┐
         │  Traefik Pods        │   │  Grafana Pod │
         │  (Gateway)           │   │              │
         └───────────┬──────────┘   └──────────────┘
                     │
         ┌───────────▼──────────┐
         │  Backend Services    │
         │  (Mimir/Loki/Tempo)  │
         └──────────────────────┘
```

## Gateway Ingress Architecture

### Purpose
The Gateway Ingress provides external access to the Oculus Gateway (Traefik), which then routes traffic to observability backends.

### Traffic Flow

```
External Agent (Alloy/Prometheus)
        ↓
    [DNS Resolution]
        ↓
    gateway.oculus.example.com
        ↓
    [Ingress Controller]
        ↓
    [TLS Termination]
        ↓
    [Gateway Ingress Resource]
        ↓
    [Gateway Service: ClusterIP/LoadBalancer]
        ↓
    [Traefik Pods]
        ↓
    [Traefik Dynamic Routing]
        ↓
    ┌─────────┬──────────┬───────────┐
    │         │          │           │
    ▼         ▼          ▼           ▼
  Mimir    Loki      Tempo      Grafana
```

### Component Details

#### Ingress Resource
```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: oculus-gateway-ingress
  namespace: oculus
  annotations:
    # Controller-specific annotations
  labels:
    # Custom labels
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - gateway.oculus.example.com
      secretName: gateway-tls
  rules:
    - host: gateway.oculus.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: oculus-gateway
                port:
                  number: 80
```

#### Key Considerations

1. **Service Type Decision**
   - Option A: LoadBalancer service (no Ingress) - simpler, direct access
   - Option B: ClusterIP service + Ingress - more flexible, centralized TLS management
   - Recommendation: Support both, let user choose via `gateway.service.type`

2. **Path Routing**
   - Gateway typically needs root path (`/`) for all requests
   - Path prefix support for shared hostname scenarios
   - Example: `/api/*` → gateway, `/grafana/*` → grafana

3. **Protocol Requirements**
   - HTTP/1.1 for most requests
   - HTTP/2 support for efficient metric ingestion
   - WebSocket support for streaming queries
   - Long-running connections for query operations

4. **mTLS Considerations**
   - mTLS between agents and gateway should be handled by Traefik, NOT ingress
   - Ingress handles external TLS termination only
   - Pass-through mode if mTLS to gateway is required

### Required Annotations by Ingress Controller

#### NGINX Ingress Controller

```yaml
annotations:
  # SSL/TLS
  nginx.ingress.kubernetes.io/ssl-redirect: "true"
  nginx.ingress.kubernetes.io/force-ssl-redirect: "true"
  
  # Proxy settings (important for metrics ingestion)
  nginx.ingress.kubernetes.io/proxy-body-size: "100m"
  nginx.ingress.kubernetes.io/proxy-read-timeout: "300"
  nginx.ingress.kubernetes.io/proxy-send-timeout: "300"
  nginx.ingress.kubernetes.io/proxy-connect-timeout: "300"
  
  # Backend protocol
  nginx.ingress.kubernetes.io/backend-protocol: "HTTP"
  
  # WebSocket support
  nginx.ingress.kubernetes.io/websocket-services: "oculus-gateway"
  
  # Rate limiting (optional)
  nginx.ingress.kubernetes.io/limit-rps: "100"
  
  # cert-manager (optional)
  cert-manager.io/cluster-issuer: "letsencrypt-prod"
```

#### Traefik Ingress Controller

```yaml
annotations:
  # Entry points
  traefik.ingress.kubernetes.io/router.entrypoints: "websecure"
  
  # TLS
  traefik.ingress.kubernetes.io/router.tls: "true"
  
  # Middlewares
  traefik.ingress.kubernetes.io/router.middlewares: "default-compress@kubernetescrd,default-ratelimit@kubernetescrd"
  
  # Priority
  traefik.ingress.kubernetes.io/router.priority: "100"
```

## Grafana Ingress Architecture

### Purpose
Provide web browser access to Grafana UI for dashboard viewing and administration.

### Traffic Flow

```
User Browser
      ↓
  [DNS Resolution]
      ↓
  grafana.oculus.example.com
      ↓
  [Ingress Controller]
      ↓
  [TLS Termination]
      ↓
  [Grafana Ingress Resource]
      ↓
  [Grafana Service: ClusterIP]
      ↓
  [Grafana Pods]
      ↓
  [Grafana serves dashboards]
```

### Subpath Deployment

If using path prefix (e.g., `/grafana`):

```
User requests: https://oculus.example.com/grafana/dashboard
                                              ↓
                                    [Ingress Controller]
                                              ↓
                                     [Path rewriting]
                                              ↓
                         Grafana receives: /dashboard
                                              ↓
                              Grafana serves content with
                              root_url = /grafana
```

### Component Details

#### Ingress Resource (Root Path)

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: oculus-grafana-ingress
  namespace: oculus
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - grafana.oculus.example.com
      secretName: grafana-tls
  rules:
    - host: grafana.oculus.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: oculus-grafana
                port:
                  number: 3000
```

#### Ingress Resource (Subpath)

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: oculus-grafana-ingress
  namespace: oculus
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /$2
    nginx.ingress.kubernetes.io/configuration-snippet: |
      rewrite ^(/grafana)$ $1/ redirect;
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - oculus.example.com
      secretName: oculus-tls
  rules:
    - host: oculus.example.com
      http:
        paths:
          - path: /grafana(/|$)(.*)
            pathType: Prefix
            backend:
              service:
                name: oculus-grafana
                port:
                  number: 3000
```

### Grafana Configuration for Subpath

When `pathPrefix` is set, Grafana ConfigMap must include:

```ini
[server]
root_url = https://oculus.example.com/grafana
serve_from_sub_path = true
```

These will be added to Grafana's environment or config file:
- `GF_SERVER_ROOT_URL=https://oculus.example.com/grafana`
- `GF_SERVER_SERVE_FROM_SUB_PATH=true`

### Required Annotations by Ingress Controller

#### NGINX Ingress Controller (Root Path)

```yaml
annotations:
  nginx.ingress.kubernetes.io/ssl-redirect: "true"
  cert-manager.io/cluster-issuer: "letsencrypt-prod"
```

#### NGINX Ingress Controller (Subpath)

```yaml
annotations:
  nginx.ingress.kubernetes.io/ssl-redirect: "true"
  nginx.ingress.kubernetes.io/rewrite-target: /$2
  nginx.ingress.kubernetes.io/configuration-snippet: |
    rewrite ^(/grafana)$ $1/ redirect;
  cert-manager.io/cluster-issuer: "letsencrypt-prod"
```

The regex path `/grafana(/|$)(.*)` captures:
- `/grafana/` → `$2` = ``
- `/grafana/dashboard` → `$2` = `dashboard`
- Rewrite target `/$2` forwards clean path to Grafana

#### Traefik Ingress Controller (Subpath)

```yaml
annotations:
  traefik.ingress.kubernetes.io/router.entrypoints: "websecure"
  traefik.ingress.kubernetes.io/router.tls: "true"
  traefik.ingress.kubernetes.io/router.middlewares: "default-stripprefix-grafana@kubernetescrd"
```

With accompanying middleware:

```yaml
apiVersion: traefik.containo.us/v1alpha1
kind: Middleware
metadata:
  name: stripprefix-grafana
  namespace: default
spec:
  stripPrefix:
    prefixes:
      - /grafana
```

## Implementation Architecture

### Code Structure

```
oculus_operator/
├── models.py                      # Pydantic models
│   ├── IngressConfig             # Base ingress config
│   ├── IngressTLSConfig          # TLS config
│   ├── GatewayConfig             # Enhanced with ingress
│   └── GrafanaConfig             # Enhanced with ingress
│
├── builders/
│   ├── gateway_builder.py        # Enhanced
│   │   └── _build_ingress()      # New method
│   │
│   └── grafana_builder.py        # Enhanced
│       └── _build_ingress()      # New method
│
└── templates/
    └── ingress_template.py       # New template (optional)
```

### Class Design

#### IngressConfig Model

```python
class IngressTLSConfig(BaseModel):
    """TLS configuration for Ingress"""
    enabled: bool = True
    secretName: Optional[str] = None

class IngressConfig(BaseModel):
    """Base Ingress configuration"""
    enabled: bool = True
    className: str = "nginx"
    host: Optional[str] = None
    pathPrefix: str = ""
    pathType: Literal["Prefix", "Exact", "ImplementationSpecific"] = "Prefix"
    tls: Optional[IngressTLSConfig] = None
    annotations: Dict[str, str] = {}
    labels: Dict[str, str] = {}
```

#### GatewayBuilder Enhancement

```python
class GatewayBuilder(BaseComponentBuilder):
    
    def build(self) -> List[Dict]:
        resources = []
        resources.append(self._build_deployment())
        resources.append(self._build_service())
        resources.append(self._build_configmap())
        
        # Add ingress if enabled
        if self.config.ingress and self.config.ingress.enabled:
            ingress = self._build_ingress()
            if ingress:
                resources.append(ingress)
        
        # Add HPA if enabled
        if self.config.hpa and self.config.hpa.enabled:
            resources.append(self._build_hpa())
        
        return resources
    
    def _build_ingress(self) -> Optional[Dict]:
        """Build Ingress resource for Gateway"""
        if not self.config.ingress.host:
            logger.warning("Gateway ingress enabled but no host specified")
            return None
        
        # Build ingress resource
        ingress = {
            "apiVersion": "networking.k8s.io/v1",
            "kind": "Ingress",
            "metadata": {
                "name": f"{self.name}-ingress",
                "namespace": self.namespace,
                "labels": {
                    **self._base_labels(),
                    **self.config.ingress.labels
                }
            },
            "spec": {
                "ingressClassName": self.config.ingress.className,
                "rules": [
                    {
                        "host": self.config.ingress.host,
                        "http": {
                            "paths": [
                                {
                                    "path": self.config.ingress.pathPrefix or "/",
                                    "pathType": self.config.ingress.pathType,
                                    "backend": {
                                        "service": {
                                            "name": self.name,
                                            "port": {
                                                "number": 80
                                            }
                                        }
                                    }
                                }
                            ]
                        }
                    }
                ]
            }
        }
        
        # Add annotations
        if self.config.ingress.annotations:
            ingress["metadata"]["annotations"] = self.config.ingress.annotations
        
        # Add TLS configuration
        if self.config.ingress.tls and self.config.ingress.tls.enabled:
            if not self.config.ingress.tls.secretName:
                logger.warning("Gateway ingress TLS enabled but no secretName specified")
            else:
                ingress["spec"]["tls"] = [
                    {
                        "hosts": [self.config.ingress.host],
                        "secretName": self.config.ingress.tls.secretName
                    }
                ]
        
        return ingress
```

#### GrafanaBuilder Enhancement

```python
class GrafanaBuilder(BaseComponentBuilder):
    
    def build(self) -> List[Dict]:
        resources = []
        resources.append(self._build_deployment())
        resources.append(self._build_service())
        resources.append(self._build_configmap())
        
        # Add ingress if enabled
        if self.config.ingress and self.config.ingress.enabled:
            ingress = self._build_ingress()
            if ingress:
                resources.append(ingress)
        
        return resources
    
    def _build_ingress(self) -> Optional[Dict]:
        """Build Ingress resource for Grafana"""
        if not self.config.ingress.host:
            logger.warning("Grafana ingress enabled but no host specified")
            return None
        
        # Determine path based on pathPrefix
        path = self.config.ingress.pathPrefix or "/"
        
        # For NGINX with subpath, use regex pattern
        if self.config.ingress.pathPrefix and self.config.ingress.className == "nginx":
            path = f"{self.config.ingress.pathPrefix}(/|$)(.*)"
        
        ingress = {
            "apiVersion": "networking.k8s.io/v1",
            "kind": "Ingress",
            "metadata": {
                "name": f"{self.name}-ingress",
                "namespace": self.namespace,
                "labels": {
                    **self._base_labels(),
                    **self.config.ingress.labels
                }
            },
            "spec": {
                "ingressClassName": self.config.ingress.className,
                "rules": [
                    {
                        "host": self.config.ingress.host,
                        "http": {
                            "paths": [
                                {
                                    "path": path,
                                    "pathType": self.config.ingress.pathType,
                                    "backend": {
                                        "service": {
                                            "name": self.name,
                                            "port": {
                                                "number": 3000
                                            }
                                        }
                                    }
                                }
                            ]
                        }
                    }
                ]
            }
        }
        
        # Add annotations (with defaults for subpath if needed)
        annotations = dict(self.config.ingress.annotations)
        
        # Add default path rewrite for NGINX subpath deployment
        if self.config.ingress.pathPrefix and self.config.ingress.className == "nginx":
            if "nginx.ingress.kubernetes.io/rewrite-target" not in annotations:
                annotations["nginx.ingress.kubernetes.io/rewrite-target"] = "/$2"
            if "nginx.ingress.kubernetes.io/configuration-snippet" not in annotations:
                annotations["nginx.ingress.kubernetes.io/configuration-snippet"] = \
                    f'rewrite ^({self.config.ingress.pathPrefix})$ $1/ redirect;'
        
        if annotations:
            ingress["metadata"]["annotations"] = annotations
        
        # Add TLS configuration
        if self.config.ingress.tls and self.config.ingress.tls.enabled:
            if not self.config.ingress.tls.secretName:
                logger.warning("Grafana ingress TLS enabled but no secretName specified")
            else:
                ingress["spec"]["tls"] = [
                    {
                        "hosts": [self.config.ingress.host],
                        "secretName": self.config.ingress.tls.secretName
                    }
                ]
        
        return ingress
    
    def _build_configmap(self) -> Dict:
        """Build ConfigMap with Grafana configuration"""
        config = super()._build_configmap()
        
        # Add subpath configuration if pathPrefix is set
        if self.config.ingress and self.config.ingress.pathPrefix:
            root_url = f"https://{self.config.ingress.host}{self.config.ingress.pathPrefix}"
            
            # Add to grafana.ini
            grafana_ini = config["data"].get("grafana.ini", "")
            grafana_ini += f"\n[server]\n"
            grafana_ini += f"root_url = {root_url}\n"
            grafana_ini += f"serve_from_sub_path = true\n"
            config["data"]["grafana.ini"] = grafana_ini
        
        return config
```

## Security Considerations

### TLS/SSL
1. **Certificate Management**
   - Option 1: Manual certificate creation (user provides secret)
   - Option 2: cert-manager integration (automatic certificate issuance)
   - Support both approaches

2. **Certificate Validation**
   - Verify secret exists before creating ingress
   - Warn if TLS is enabled but secret is missing
   - Consider cert-manager annotations for automatic issuance

### Authentication
1. **Gateway**
   - mTLS between agents and gateway (handled by Traefik)
   - Basic auth can be added via annotations
   - OAuth/OIDC can be configured via ingress annotations

2. **Grafana**
   - Built-in Grafana authentication
   - Can add additional auth via ingress (OAuth proxy)

### Network Policies
- Consider NetworkPolicy resources to restrict access
- Allow traffic from ingress controller to services
- Document security best practices

## Performance Considerations

### Gateway Ingress
1. **Connection Pooling**: Ingress controller should maintain connection pools
2. **Timeout Configuration**: Long timeouts for query operations
3. **Body Size**: Large payload support for bulk metric ingestion
4. **Keep-Alive**: Enable HTTP keep-alive for agent connections

### Grafana Ingress
1. **Static Asset Caching**: Configure cache headers
2. **Compression**: Enable gzip for faster page loads
3. **Session Affinity**: May improve performance for authenticated sessions

## Monitoring and Observability

### Metrics to Track
1. **Ingress Controller Metrics**
   - Request rate per ingress
   - Response times
   - Error rates
   - TLS handshake metrics

2. **Resource Status**
   - Ingress creation success/failure
   - TLS certificate expiration
   - Backend health

### Logging
- Log ingress creation/update/deletion events
- Log configuration validation errors
- Access logs in ingress controller

## References

### Official Documentation
- [Kubernetes Ingress](https://kubernetes.io/docs/concepts/services-networking/ingress/)
- [NGINX Ingress Controller](https://kubernetes.github.io/ingress-nginx/)
- [Traefik Kubernetes Ingress](https://doc.traefik.io/traefik/routing/providers/kubernetes-ingress/)
- [Grafana Behind Reverse Proxy](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/#root_url)
- [Traefik Static Configuration](https://doc.traefik.io/traefik/getting-started/configuration-overview/)

### Best Practices
- Keep ingress configuration simple when possible
- Use annotations sparingly (prefer ingress controller defaults)
- Test with actual ingress controller before production
- Document required ingress controller features
- Provide examples for multiple ingress controllers

