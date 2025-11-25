# Prompt 06: Documentation

## Objective

Create comprehensive documentation for the Ingress feature, including configuration guides, examples, troubleshooting, and best practices.

## Context

The ingress feature is implemented and tested. Now we need to create user-facing documentation that helps users configure and troubleshoot ingress resources for their Oculus deployments.

## Documentation Files to Create/Update

1. `operator/README.md` - Add ingress overview
2. `operator/docs/INGRESS_CONFIGURATION.md` - Comprehensive guide (new file)
3. `operator/docs/INGRESS_TROUBLESHOOTING.md` - Troubleshooting guide (new file)
4. `helm/oculus-operator/README.md` - Update Helm chart docs

## 1. Update Operator README

**File**: `operator/README.md`

Add a new section about Ingress configuration:

```markdown
## Ingress Configuration

The Oculus operator supports Kubernetes Ingress resources to provide external access to the Gateway and Grafana components.

### Gateway Ingress

Expose the Oculus Gateway for external agent connections and API access:

\`\`\`yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-platform
spec:
  gateway:
    enabled: true
    ingress:
      enabled: true
      host: gateway.oculus.example.com
      className: nginx
      tls:
        enabled: true
        secretName: gateway-tls-secret
\`\`\`

### Grafana Ingress

Expose Grafana UI for web browser access:

\`\`\`yaml
spec:
  grafana:
    enabled: true
    ingress:
      enabled: true
      host: grafana.oculus.example.com
      className: nginx
      tls:
        enabled: true
        secretName: grafana-tls-secret
\`\`\`

### Subpath Deployment

Deploy Grafana under a path prefix (e.g., `/grafana`):

\`\`\`yaml
spec:
  grafana:
    ingress:
      enabled: true
      host: oculus.example.com
      pathPrefix: /grafana
      className: nginx
\`\`\`

For detailed configuration options, see the [Ingress Configuration Guide](docs/INGRESS_CONFIGURATION.md).
```

## 2. Create Comprehensive Configuration Guide

**File**: `operator/docs/INGRESS_CONFIGURATION.md`

```markdown
# Ingress Configuration Guide

## Overview

The Oculus operator can automatically create and manage Kubernetes Ingress resources for external access to:
- **Gateway**: For external agent connections (Alloy, Prometheus, etc.) and API access
- **Grafana**: For web UI access via browser

## Prerequisites

Before configuring ingress:

1. **Ingress Controller Installed**: Your cluster must have an ingress controller installed:
   - NGINX Ingress Controller (recommended)
   - Traefik Ingress Controller
   - Other compatible controllers

2. **TLS Certificates**: If using TLS (recommended), create TLS secrets before deploying:
   \`\`\`bash
   kubectl create secret tls gateway-tls \\
     --cert=path/to/cert.pem \\
     --key=path/to/key.pem \\
     -n oculus
   \`\`\`

3. **DNS Configuration**: Ensure DNS points to your ingress controller's external IP

## Gateway Ingress Configuration

### Basic Configuration

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-platform
  namespace: oculus
spec:
  gateway:
    enabled: true
    ingress:
      enabled: true                      # Enable ingress
      host: gateway.oculus.example.com   # Hostname (required)
      className: nginx                   # Ingress class (default: nginx)
\`\`\`

### With TLS

```yaml
spec:
  gateway:
    ingress:
      enabled: true
      host: gateway.oculus.example.com
      className: nginx
      tls:
        enabled: true                    # Enable TLS
        secretName: gateway-tls-secret   # TLS secret name
\`\`\`

### With Custom Annotations (NGINX)

```yaml
spec:
  gateway:
    ingress:
      enabled: true
      host: gateway.oculus.example.com
      className: nginx
      annotations:
        nginx.ingress.kubernetes.io/proxy-body-size: "100m"
        nginx.ingress.kubernetes.io/proxy-read-timeout: "300"
        nginx.ingress.kubernetes.io/proxy-send-timeout: "300"
        cert-manager.io/cluster-issuer: "letsencrypt-prod"
\`\`\`

### With Path Prefix

```yaml
spec:
  gateway:
    ingress:
      enabled: true
      host: oculus.example.com
      pathPrefix: /api                   # Gateway at /api/*
      className: nginx
\`\`\`

## Grafana Ingress Configuration

### Basic Configuration (Root Path)

```yaml
spec:
  grafana:
    enabled: true
    ingress:
      enabled: true
      host: grafana.oculus.example.com
      className: nginx
      tls:
        enabled: true
        secretName: grafana-tls-secret
\`\`\`

### Subpath Deployment

Deploy Grafana under a path prefix (e.g., `https://oculus.example.com/grafana`):

```yaml
spec:
  grafana:
    ingress:
      enabled: true
      host: oculus.example.com
      pathPrefix: /grafana              # Grafana at /grafana/*
      className: nginx
      tls:
        enabled: true
        secretName: oculus-tls
\`\`\`

**Important**: When using `pathPrefix`, the operator automatically configures Grafana with:
- `root_url = https://oculus.example.com/grafana`
- `serve_from_sub_path = true`

For NGINX ingress, path rewriting annotations are added automatically.

## Configuration Parameters

### Common Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `enabled` | bool | `false` (grafana), `true` (gateway) | Enable ingress creation |
| `host` | string | - | Hostname for ingress (required if enabled) |
| `className` | string | `"nginx"` | Ingress class name |
| `pathPrefix` | string | `""` | Optional path prefix (must start with `/`, no trailing `/`) |
| `pathType` | string | `"Prefix"` | Path type: `Prefix`, `Exact`, or `ImplementationSpecific` |
| `annotations` | object | `{}` | Custom annotations |
| `labels` | object | `{}` | Custom labels |

### TLS Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `tls.enabled` | bool | `true` | Enable TLS |
| `tls.secretName` | string | - | Name of TLS secret |

## Ingress Controller Specific Configuration

### NGINX Ingress Controller

**Recommended Annotations for Gateway**:
```yaml
annotations:
  # Large payloads for metrics ingestion
  nginx.ingress.kubernetes.io/proxy-body-size: "100m"
  
  # Long timeouts for queries
  nginx.ingress.kubernetes.io/proxy-read-timeout: "300"
  nginx.ingress.kubernetes.io/proxy-send-timeout: "300"
  
  # WebSocket support
  nginx.ingress.kubernetes.io/websocket-services: "oculus-gateway"
  
  # SSL redirect
  nginx.ingress.kubernetes.io/ssl-redirect: "true"
  
  # cert-manager (optional)
  cert-manager.io/cluster-issuer: "letsencrypt-prod"
\`\`\`

**Subpath Path Rewriting** (Grafana):
The operator automatically adds these for NGINX + subpath:
```yaml
annotations:
  nginx.ingress.kubernetes.io/rewrite-target: "/$2"
  nginx.ingress.kubernetes.io/configuration-snippet: |
    rewrite ^(/grafana)$ $1/ redirect;
\`\`\`

### Traefik Ingress Controller

```yaml
spec:
  gateway:
    ingress:
      enabled: true
      host: gateway.example.com
      className: traefik
      annotations:
        traefik.ingress.kubernetes.io/router.entrypoints: "websecure"
        traefik.ingress.kubernetes.io/router.tls: "true"
\`\`\`

For subpath with Traefik, you may need to create middleware resources separately.

## Complete Example

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-platform
  namespace: oculus
spec:
  # Gateway with ingress
  gateway:
    enabled: true
    replicas: 3
    ingress:
      enabled: true
      host: gateway.oculus.example.com
      className: nginx
      tls:
        enabled: true
        secretName: gateway-tls
      annotations:
        nginx.ingress.kubernetes.io/proxy-body-size: "100m"
        nginx.ingress.kubernetes.io/proxy-read-timeout: "300"
        cert-manager.io/cluster-issuer: "letsencrypt-prod"
      labels:
        monitoring: "enabled"
        environment: "production"
  
  # Grafana with subpath ingress
  grafana:
    enabled: true
    replicas: 2
    ingress:
      enabled: true
      host: oculus.example.com
      pathPrefix: /grafana
      className: nginx
      tls:
        enabled: true
        secretName: oculus-tls
      annotations:
        cert-manager.io/cluster-issuer: "letsencrypt-prod"
      labels:
        monitoring: "enabled"
\`\`\`

## Best Practices

1. **Use TLS**: Always enable TLS in production
2. **cert-manager**: Use cert-manager for automatic certificate management
3. **Separate Hosts**: Use separate hosts for gateway and grafana in production
4. **Path Prefixes**: Only use path prefixes if sharing hostnames is required
5. **Timeouts**: Configure appropriate timeouts for gateway (long-running queries)
6. **Body Size**: Increase body size limits for bulk metric ingestion
7. **Labels**: Add labels for monitoring and organization

## Testing Ingress

After applying the configuration:

```bash
# Check ingress resources
kubectl get ingress -n oculus

# Describe ingress
kubectl describe ingress oculus-gateway-ingress -n oculus

# Test access (after DNS is configured)
curl -k https://gateway.oculus.example.com/ready
curl -k https://oculus.example.com/grafana/
\`\`\`

## See Also

- [Ingress Troubleshooting Guide](INGRESS_TROUBLESHOOTING.md)
- [Kubernetes Ingress Documentation](https://kubernetes.io/docs/concepts/services-networking/ingress/)
- [NGINX Ingress Controller](https://kubernetes.github.io/ingress-nginx/)
- [Traefik Documentation](https://doc.traefik.io/traefik/)
```

## 3. Create Troubleshooting Guide

**File**: `operator/docs/INGRESS_TROUBLESHOOTING.md`

```markdown
# Ingress Troubleshooting Guide

## Common Issues

### Issue: Ingress Not Created

**Symptoms**:
- No ingress resource appears after applying OculusPlatform
- `kubectl get ingress -n oculus` shows no results

**Possible Causes**:

1. **Ingress is disabled**:
   ```bash
   kubectl get oculusplatform oculus-platform -n oculus -o yaml | grep -A5 "ingress:"
   ```
   Solution: Set `enabled: true` in ingress configuration

2. **Host not specified**:
   Check operator logs:
   ```bash
   kubectl logs -n oculus-operator -l app=oculus-operator | grep "no host specified"
   ```
   Solution: Add `host` field to ingress configuration

3. **Operator error**:
   ```bash
   kubectl logs -n oculus-operator -l app=oculus-operator
   ```
   Check for errors in operator logs

### Issue: Ingress Created But Not Accessible

**Symptoms**:
- Ingress exists but returns 503 or connection refused
- `kubectl get ingress` shows no ADDRESS

**Debugging Steps**:

1. **Check ingress controller**:
   ```bash
   # NGINX ingress controller
   kubectl get pods -n ingress-nginx
   kubectl logs -n ingress-nginx -l app.kubernetes.io/component=controller
   ```

2. **Check ingress status**:
   ```bash
   kubectl describe ingress oculus-gateway-ingress -n oculus
   ```

3. **Verify backend service exists**:
   ```bash
   kubectl get svc oculus-gateway -n oculus
   kubectl get endpoints oculus-gateway -n oculus
   ```

4. **Check backend pods**:
   ```bash
   kubectl get pods -n oculus -l app.kubernetes.io/name=oculus-gateway
   ```

5. **Test service directly**:
   ```bash
   kubectl port-forward -n oculus svc/oculus-gateway 8080:80
   curl localhost:8080/ready
   ```

### Issue: TLS Certificate Errors

**Symptoms**:
- Browser shows certificate errors
- `curl` returns SSL errors

**Debugging**:

1. **Verify secret exists**:
   ```bash
   kubectl get secret gateway-tls -n oculus
   ```

2. **Check secret contents**:
   ```bash
   kubectl get secret gateway-tls -n oculus -o yaml
   ```

3. **Verify cert-manager annotations** (if using cert-manager):
   ```bash
   kubectl describe ingress oculus-gateway-ingress -n oculus | grep -i cert
   kubectl get certificate -n oculus
   kubectl describe certificate gateway-tls -n oculus
   ```

### Issue: Grafana Subpath Not Working

**Symptoms**:
- Grafana loads but UI is broken
- Assets (CSS, JS) return 404
- Login redirects to root path

**Debugging**:

1. **Check path in ingress**:
   ```bash
   kubectl get ingress oculus-grafana-ingress -n oculus -o jsonpath='{.spec.rules[0].http.paths[0].path}'
   ```

2. **Verify annotations**:
   ```bash
   kubectl get ingress oculus-grafana-ingress -n oculus -o jsonpath='{.metadata.annotations}'
   ```

3. **Check Grafana configuration**:
   ```bash
   kubectl get configmap oculus-grafana-config -n oculus -o yaml
   ```
   
   Verify it contains:
   ```ini
   [server]
   root_url = https://oculus.example.com/grafana
   serve_from_sub_path = true
   ```

4. **Check Grafana logs**:
   ```bash
   kubectl logs -n oculus -l app.kubernetes.io/name=grafana
   ```

### Issue: 413 Request Entity Too Large

**Symptoms**:
- Large metric/log ingestion fails with 413 error
- Bulk writes fail

**Solution**:
Add annotation to increase body size:
```yaml
spec:
  gateway:
    ingress:
      annotations:
        nginx.ingress.kubernetes.io/proxy-body-size: "100m"
```

### Issue: 504 Gateway Timeout

**Symptoms**:
- Long-running queries timeout
- Streaming queries fail

**Solution**:
Increase timeouts:
```yaml
spec:
  gateway:
    ingress:
      annotations:
        nginx.ingress.kubernetes.io/proxy-read-timeout: "300"
        nginx.ingress.kubernetes.io/proxy-send-timeout: "300"
        nginx.ingress.kubernetes.io/proxy-connect-timeout: "300"
```

## Useful Commands

### Check Ingress Status
```bash
# List all ingresses
kubectl get ingress -n oculus

# Describe ingress
kubectl describe ingress <name> -n oculus

# Get ingress YAML
kubectl get ingress <name> -n oculus -o yaml
```

### Check Backend Services
```bash
# List services
kubectl get svc -n oculus

# Check endpoints
kubectl get endpoints -n oculus

# Describe service
kubectl describe svc oculus-gateway -n oculus
```

### Check Ingress Controller
```bash
# NGINX ingress controller logs
kubectl logs -n ingress-nginx -l app.kubernetes.io/component=controller --tail=100

# Traefik logs
kubectl logs -n traefik -l app.kubernetes.io/name=traefik --tail=100
```

### Test Connectivity
```bash
# Port-forward to service
kubectl port-forward -n oculus svc/oculus-gateway 8080:80

# Test service directly
curl localhost:8080/ready

# Test ingress (with DNS configured)
curl -v https://gateway.oculus.example.com/ready

# Test with specific Host header
curl -v -H "Host: gateway.oculus.example.com" http://<INGRESS_IP>/ready
```

### Debug DNS
```bash
# Check DNS resolution
nslookup gateway.oculus.example.com

# Get ingress IP
kubectl get ingress oculus-gateway-ingress -n oculus -o jsonpath='{.status.loadBalancer.ingress[0].ip}'
```

## Getting Help

If issues persist:
1. Check operator logs for errors
2. Review ingress controller logs
3. Verify CRD configuration
4. Open GitHub issue with:
   - OculusPlatform YAML
   - Operator logs
   - Ingress resource YAML
   - Ingress controller logs
```

## 4. Update Helm Chart README

Add a section to `helm/oculus-operator/README.md` documenting the ingress configuration values.

## Expected Outcome

- Updated operator README with ingress overview
- Comprehensive configuration guide created
- Troubleshooting guide created
- All documentation reviewed and tested
- Examples are accurate and work

## Next Steps

After completing this task:
1. Review all documentation for accuracy
2. Test all examples
3. Commit: `git commit -m "docs(ingress): Add comprehensive documentation"`
4. Proceed to final release preparation

