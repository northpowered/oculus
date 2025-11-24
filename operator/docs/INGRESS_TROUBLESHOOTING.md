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
   kubectl get pods -n oculus -l app.kubernetes.io/name=gateway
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
   Expected output for NGINX with subpath: `/grafana(/|$)(.*)`

2. **Verify annotations**:
   ```bash
   kubectl get ingress oculus-grafana-ingress -n oculus -o jsonpath='{.metadata.annotations}' | jq
   ```
   Should contain NGINX rewrite annotations for subpath deployments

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

5. **Verify NGINX ingress controller logs**:
   ```bash
   kubectl logs -n ingress-nginx -l app.kubernetes.io/component=controller --tail=100 | grep grafana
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

### Issue: Path Conflicts (Shared Hostname)

**Symptoms**:
- Multiple ingresses on same host not routing correctly
- One service shadows another

**Debugging**:

1. **List all ingresses for the host**:
   ```bash
   kubectl get ingress -n oculus -o json | \
     jq '.items[] | select(.spec.rules[0].host=="oculus.example.com") | {name: .metadata.name, path: .spec.rules[0].http.paths[0].path}'
   ```

2. **Verify paths don't overlap**:
   - Gateway: `/api` or `/api(/|$)(.*)`
   - Grafana: `/grafana(/|$)(.*)`
   - Ensure paths are distinct

3. **Check path matching order**:
   ```bash
   kubectl logs -n ingress-nginx -l app.kubernetes.io/component=controller | grep -i "path\|route"
   ```

**Solution**:
Use distinct path prefixes:
```yaml
spec:
  gateway:
    ingress:
      pathPrefix: /api
  grafana:
    ingress:
      pathPrefix: /grafana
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

# Get ingress IP/hostname
kubectl get ingress <name> -n oculus -o jsonpath='{.status.loadBalancer.ingress[0].ip}'
```

### Check Backend Services

```bash
# List services
kubectl get svc -n oculus

# Check endpoints
kubectl get endpoints -n oculus

# Describe service
kubectl describe svc oculus-gateway -n oculus

# Check service selector
kubectl get svc oculus-gateway -n oculus -o jsonpath='{.spec.selector}'
```

### Check Ingress Controller

```bash
# NGINX ingress controller logs
kubectl logs -n ingress-nginx -l app.kubernetes.io/component=controller --tail=100

# Traefik logs
kubectl logs -n traefik -l app.kubernetes.io/name=traefik --tail=100

# Check ingress controller status
kubectl get pods -n ingress-nginx
kubectl get svc -n ingress-nginx
```

### Test Connectivity

```bash
# Port-forward to service (bypass ingress)
kubectl port-forward -n oculus svc/oculus-gateway 8080:80

# Test service directly
curl localhost:8080/ready

# Test ingress (with DNS configured)
curl -v https://gateway.oculus.example.com/ready

# Test with specific Host header (without DNS)
INGRESS_IP=$(kubectl get ingress oculus-gateway-ingress -n oculus -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
curl -v -H "Host: gateway.oculus.example.com" http://$INGRESS_IP/ready
```

### Debug DNS

```bash
# Check DNS resolution
nslookup gateway.oculus.example.com
dig gateway.oculus.example.com

# Get ingress IP
kubectl get ingress oculus-gateway-ingress -n oculus -o jsonpath='{.status.loadBalancer.ingress[0].ip}'

# Verify DNS points to ingress IP
host gateway.oculus.example.com
```

### Check Operator Logs

```bash
# View operator logs
kubectl logs -n oculus-operator deployment/oculus-operator --tail=100

# Follow operator logs
kubectl logs -n oculus-operator deployment/oculus-operator -f

# Search for ingress-related messages
kubectl logs -n oculus-operator deployment/oculus-operator | grep -i ingress

# Check for errors
kubectl logs -n oculus-operator deployment/oculus-operator | grep -i error
```

### Inspect Ingress Configuration

```bash
# View generated ingress resource
kubectl get ingress oculus-gateway-ingress -n oculus -o yaml

# Check annotations
kubectl get ingress oculus-gateway-ingress -n oculus -o jsonpath='{.metadata.annotations}' | jq

# Check labels
kubectl get ingress oculus-gateway-ingress -n oculus -o jsonpath='{.metadata.labels}' | jq

# Check TLS configuration
kubectl get ingress oculus-gateway-ingress -n oculus -o jsonpath='{.spec.tls}' | jq

# Check backend configuration
kubectl get ingress oculus-gateway-ingress -n oculus -o jsonpath='{.spec.rules[0].http.paths[0].backend}' | jq
```

## Advanced Debugging

### NGINX Ingress Controller Configuration

```bash
# Get ingress controller pod name
NGINX_POD=$(kubectl get pods -n ingress-nginx -l app.kubernetes.io/component=controller -o jsonpath='{.items[0].metadata.name}')

# Exec into NGINX controller
kubectl exec -it -n ingress-nginx $NGINX_POD -- /bin/bash

# Inside pod: View nginx.conf
cat /etc/nginx/nginx.conf | grep -A30 "oculus"

# Check if upstream is defined
cat /etc/nginx/nginx.conf | grep -A10 "upstream.*oculus"

# View access logs
tail -f /var/log/nginx/access.log

# View error logs
tail -f /var/log/nginx/error.log
```

### Test TLS Certificate

```bash
# Check certificate details
openssl s_client -connect gateway.oculus.example.com:443 -servername gateway.oculus.example.com </dev/null 2>/dev/null | openssl x509 -noout -text

# Check certificate expiration
openssl s_client -connect gateway.oculus.example.com:443 -servername gateway.oculus.example.com </dev/null 2>/dev/null | openssl x509 -noout -dates

# Verify certificate matches secret
kubectl get secret gateway-tls -n oculus -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -noout -text
```

### Network Debugging

```bash
# Deploy debug pod
kubectl run -it --rm debug --image=nicolaka/netshoot --restart=Never -- /bin/bash

# Inside debug pod:
# Test DNS resolution
nslookup gateway.oculus.example.com

# Test connectivity to service
curl http://oculus-gateway.oculus.svc.cluster.local/ready

# Test connectivity to ingress
curl -H "Host: gateway.oculus.example.com" http://<INGRESS_IP>/ready

# Trace route
traceroute gateway.oculus.example.com
```

## Common Pitfalls

1. **Missing TLS Secret**: Ingress with TLS enabled but secret doesn't exist
   - Solution: Create the secret before applying the OculusPlatform CR

2. **DNS Not Configured**: Hostname doesn't resolve to ingress IP
   - Solution: Add DNS A record or update /etc/hosts for testing

3. **Ingress Controller Not Installed**: No ingress controller in cluster
   - Solution: Install NGINX or Traefik ingress controller

4. **Wrong Ingress Class**: Ingress class doesn't match installed controller
   - Solution: Verify `ingressClassName` matches your controller (e.g., "nginx", "traefik")

5. **Service Not Ready**: Backend service or pods not running
   - Solution: Check pod status and logs

6. **Path Regex Errors**: Incorrect regex in Grafana subpath
   - Solution: Verify path is `/grafana(/|$)(.*)` for NGINX with subpath

7. **Missing Annotations**: Required controller-specific annotations missing
   - Solution: Add appropriate annotations for your ingress controller

## Getting Help

If issues persist:

1. **Check operator logs** for errors:
   ```bash
   kubectl logs -n oculus-operator deployment/oculus-operator | grep -i error
   ```

2. **Review ingress controller logs**:
   ```bash
   kubectl logs -n ingress-nginx -l app.kubernetes.io/component=controller --tail=200
   ```

3. **Verify CRD configuration**:
   ```bash
   kubectl get oculusplatform -n oculus -o yaml
   ```

4. **Open GitHub issue** with:
   - OculusPlatform YAML
   - Operator logs
   - Ingress resource YAML
   - Ingress controller logs
   - Output of debug commands

## Related Documentation

- [Ingress Configuration Guide](INGRESS_CONFIGURATION.md)
- [Kubernetes Ingress Documentation](https://kubernetes.io/docs/concepts/services-networking/ingress/)
- [NGINX Ingress Troubleshooting](https://kubernetes.github.io/ingress-nginx/troubleshooting/)
- [Traefik Troubleshooting](https://doc.traefik.io/traefik/getting-started/faq/)

