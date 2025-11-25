# Gateway Troubleshooting Guide

## Quick Diagnostics

### Check Gateway Status

```bash
# Check gateway pods
kubectl get pods -n oculus -l component=gateway

# Check pod health
kubectl get pods -n oculus -l component=gateway -o wide

# Check pod events
kubectl get events -n oculus --field-selector involvedObject.kind=Pod --sort-by='.lastTimestamp' | grep gateway
```

Expected output: All gateway pods should be in `Running` state with `READY` showing `1/1`.

### View Logs

```bash
# View recent logs
kubectl logs -n oculus -l component=gateway --tail=100

# Stream logs
kubectl logs -n oculus -l component=gateway -f

# View logs from specific pod
kubectl logs -n oculus <gateway-pod-name>

# View previous container logs (if crashed)
kubectl logs -n oculus <gateway-pod-name> --previous
```

### Test Connectivity

```bash
# Port-forward gateway service
kubectl port-forward -n oculus svc/oculus-gateway 8080:80 &

# Test HTTP endpoint
curl http://localhost:8080/ping

# Test with mTLS (if enabled)
kubectl port-forward -n oculus svc/oculus-gateway 8443:443 &
curl --cacert ca-cert.pem \
  --cert client-cert.pem \
  --key client-key.pem \
  https://localhost:8443/ping

# Test backend routing
curl -X POST http://localhost:8080/api/v1/push \
  -H "Content-Type: application/x-protobuf" \
  -H "X-Scope-OrgID: test" \
  --data-binary @test-metrics.pb

# Clean up port-forward
pkill -f "port-forward.*oculus-gateway"
```

## Common Issues

### Issue 1: Gateway Pods Not Starting

#### Symptoms
- Pods stuck in `Pending`, `CrashLoopBackOff`, or `Error` state
- Events show image pull errors or configuration errors
- Gateway unavailable

#### Diagnosis

```bash
# Check pod status and events
kubectl describe pod -n oculus <gateway-pod-name>

# Check image pull status
kubectl get pods -n oculus -l component=gateway -o jsonpath='{.items[*].status.containerStatuses[*].state}'

# Check ConfigMaps
kubectl get configmap -n oculus | grep gateway
kubectl describe configmap -n oculus oculus-gateway-static-config
kubectl describe configmap -n oculus oculus-gateway-dynamic-config

# Check RBAC
kubectl auth can-i get pods --as=system:serviceaccount:oculus:oculus-gateway -n oculus
```

#### Solutions

**1. Image Pull Error**
```bash
# Verify image name
kubectl get deployment -n oculus oculus-gateway -o jsonpath='{.spec.template.spec.containers[0].image}'

# Check image pull secret (if using private registry)
kubectl get secrets -n oculus

# Solution: Update image or add image pull secret
kubectl patch deployment oculus-gateway -n oculus -p '
spec:
  template:
    spec:
      imagePullSecrets:
      - name: regcred'
```

**2. Invalid Configuration**
```bash
# Validate ConfigMap YAML
kubectl get configmap oculus-gateway-static-config -n oculus -o yaml | yq eval '.'

# Check for syntax errors in configuration
kubectl logs -n oculus <gateway-pod-name> | grep -i error

# Solution: Fix ConfigMap and restart
kubectl edit configmap oculus-gateway-static-config -n oculus
kubectl rollout restart deployment/oculus-gateway -n oculus
```

**3. Insufficient Resources**
```bash
# Check node resources
kubectl top nodes
kubectl describe nodes | grep -A 5 "Allocated resources"

# Solution: Adjust resource requests or add nodes
kubectl patch oculusplatform oculus-platform -n oculus --type=merge -p '
spec:
  gateway:
    resources:
      requests:
        cpu: 500m
        memory: 512Mi'
```

### Issue 2: 502 Bad Gateway Errors

#### Symptoms
- Clients receive HTTP 502 responses
- Gateway logs show backend connection errors
- Intermittent failures

#### Diagnosis

```bash
# Check backend service availability
kubectl get svc -n oculus | grep -E "mimir|loki|tempo"
kubectl get pods -n oculus | grep -E "mimir|loki|tempo"

# Test backend connectivity from gateway pod
kubectl exec -n oculus <gateway-pod> -- wget -O- http://mimir-distributor.oculus.svc:8080/ready

# Check gateway error logs
kubectl logs -n oculus -l component=gateway | grep -i "502\|bad gateway\|connection refused"

# Check backend health
kubectl get pods -n oculus -l app.kubernetes.io/component=distributor -o wide
```

#### Solutions

**1. Backend Service Not Ready**
```bash
# Wait for backend to be ready
kubectl wait --for=condition=ready pod -l app.kubernetes.io/component=distributor -n oculus --timeout=300s

# Check backend logs
kubectl logs -n oculus -l app.kubernetes.io/component=distributor --tail=50
```

**2. Backend Service DNS Issues**
```bash
# Test DNS resolution from gateway pod
kubectl exec -n oculus <gateway-pod> -- nslookup mimir-distributor.oculus.svc.cluster.local

# Solution: Verify service names in dynamic config
kubectl get configmap oculus-gateway-dynamic-config -n oculus -o yaml
```

**3. Backend Health Check Failing**
```bash
# Check health check configuration
kubectl get configmap oculus-gateway-dynamic-config -n oculus -o yaml | grep -A 5 healthCheck

# Adjust health check settings
kubectl patch oculusplatform oculus-platform -n oculus --type=merge -p '
spec:
  gateway:
    healthCheck:
      interval: 30s
      timeout: 10s'
```

### Issue 3: mTLS Handshake Failures

#### Symptoms
- Clients cannot connect when mTLS is enabled
- Error: `SSL routines:ssl3_read_bytes:sslv3 alert handshake failure`
- TLS verification errors in logs

#### Diagnosis

```bash
# Check mTLS configuration
kubectl get oculusplatform oculus-platform -n oculus -o yaml | grep -A 10 mtls

# Verify secrets exist
kubectl get secret -n oculus oculus-ca
kubectl get secret -n oculus oculus-server-cert

# Check secret contents
kubectl get secret oculus-ca -n oculus -o jsonpath='{.data.ca\.crt}' | base64 -d | openssl x509 -text -noout
kubectl get secret oculus-server-cert -n oculus -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -text -noout

# Check TLS logs
kubectl logs -n oculus -l component=gateway | grep -i "tls\|certificate\|handshake"
```

#### Solutions

**1. Certificate Expired**
```bash
# Check expiration
kubectl get secret oculus-server-cert -n oculus -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -noout -dates

# Solution: Rotate certificates (see GATEWAY_MTLS_SETUP.md)
```

**2. CA Mismatch**
```bash
# Verify client cert is signed by correct CA
openssl verify -CAfile ca-cert.pem client-cert.pem

# Solution: Regenerate client certificate with correct CA
```

**3. Wrong Client Auth Mode**
```bash
# Check client auth setting
kubectl get oculusplatform oculus-platform -n oculus -o jsonpath='{.spec.gateway.mtls.clientAuth}'

# Solution: Adjust for your use case
kubectl patch oculusplatform oculus-platform -n oculus --type=merge -p '
spec:
  gateway:
    mtls:
      clientAuth: VerifyClientCertIfGiven'
```

### Issue 4: Routing Not Working

#### Symptoms
- Requests to specific paths return 404
- Metrics/logs/traces not reaching backends
- Incorrect backend receives requests

#### Diagnosis

```bash
# Check dynamic configuration
kubectl get configmap oculus-gateway-dynamic-config -n oculus -o yaml

# Test specific routes
curl -v http://<gateway-ip>/api/v1/push -H "X-Scope-OrgID: test"
curl -v http://<gateway-ip>/loki/api/v1/push -H "X-Scope-OrgID: test"
curl -v http://<gateway-ip>/tempo/api/push -H "X-Scope-OrgID: test"

# Check Traefik dashboard (if enabled)
kubectl port-forward -n oculus svc/oculus-gateway 9000:9000
# Visit http://localhost:9000/dashboard/
```

#### Solutions

**1. Component Disabled**
```bash
# Check if backend component is enabled
kubectl get oculusplatform oculus-platform -n oculus -o yaml | grep -A 2 "mimir:\|loki:\|tempo:"

# Solution: Enable required component
kubectl patch oculusplatform oculus-platform -n oculus --type=merge -p '
spec:
  mimir:
    enabled: true'
```

**2. Incorrect Path Prefix**
```bash
# Verify path configuration in client
# Mimir: /api/v1/push or /prometheus/*
# Loki: /loki/api/v1/push or /loki/*
# Tempo: /tempo/api/push or /tempo/*

# Check middleware is stripping prefix correctly
kubectl logs -n oculus -l component=gateway | grep -i "middleware\|strip"
```

**3. Middleware Configuration Issue**
```bash
# Check middleware is attached to routers
kubectl get configmap oculus-gateway-dynamic-config -n oculus -o yaml | grep -A 3 middlewares

# Solution: Verify routing configuration template
```

### Issue 5: High Latency

#### Symptoms
- Slow response times
- Timeouts
- High request duration metrics

#### Diagnosis

```bash
# Check gateway metrics
kubectl port-forward -n oculus svc/oculus-gateway-metrics 9100:9100
curl http://localhost:9100/metrics | grep duration

# Check resource usage
kubectl top pods -n oculus -l component=gateway

# Check backend latency
kubectl logs -n oculus -l component=gateway | grep -i "duration\|latency"

# Check network latency
kubectl exec -n oculus <gateway-pod> -- ping mimir-distributor.oculus.svc
```

#### Solutions

**1. Insufficient Resources**
```bash
# Increase resource limits
kubectl patch oculusplatform oculus-platform -n oculus --type=merge -p '
spec:
  gateway:
    resources:
      limits:
        cpu: 4000m
        memory: 2Gi'
```

**2. Need More Replicas**
```bash
# Scale up manually
kubectl scale deployment oculus-gateway -n oculus --replicas=5

# Enable HPA for auto-scaling
kubectl patch oculusplatform oculus-platform -n oculus --type=merge -p '
spec:
  gateway:
    hpa:
      enabled: true
      minReplicas: 5
      maxReplicas: 20'
```

**3. Backend Performance Issue**
```bash
# Check backend resource usage
kubectl top pods -n oculus | grep -E "mimir|loki|tempo"

# Scale backends if needed
kubectl patch oculusplatform oculus-platform -n oculus --type=merge -p '
spec:
  mimir:
    distributor:
      replicas: 5'
```

**4. Timeout Too Low**
```bash
# Increase timeouts
kubectl patch oculusplatform oculus-platform -n oculus --type=merge -p '
spec:
  gateway:
    routing:
      timeouts:
        read: 60s
        write: 60s
        idle: 300s'
```

## Debugging Procedures

### Debugging Routing Issues

1. **Enable access logs**:
```bash
kubectl patch oculusplatform oculus-platform -n oculus --type=merge -p '
spec:
  gateway:
    routing:
      enableAccessLog: true'
```

2. **Check access logs**:
```bash
kubectl logs -n oculus -l component=gateway | grep -v "GET /metrics"
```

3. **Verify router configuration**:
```bash
kubectl exec -n oculus <gateway-pod> -- cat /etc/traefik/dynamic-config.yaml
```

4. **Test routing manually**:
```bash
# Test each route
curl -v -X POST http://<gateway-ip>/api/v1/push -d '{}'
curl -v http://<gateway-ip>/prometheus/api/v1/query?query=up
```

### Debugging Backend Connectivity

1. **Test from gateway pod**:
```bash
# Enter gateway pod
kubectl exec -it -n oculus <gateway-pod> -- /bin/sh

# Test backend connectivity
wget -O- http://mimir-distributor.oculus.svc:8080/ready
wget -O- http://loki-distributor.oculus.svc:3100/ready
wget -O- http://tempo-distributor.oculus.svc:3200/ready
```

2. **Check network policies**:
```bash
kubectl get networkpolicies -n oculus
kubectl describe networkpolicy <policy-name> -n oculus
```

3. **Check service endpoints**:
```bash
kubectl get endpoints -n oculus mimir-distributor
kubectl get endpoints -n oculus loki-distributor
kubectl get endpoints -n oculus tempo-distributor
```

### Debugging TLS Issues

1. **Test TLS handshake**:
```bash
# Without client cert
openssl s_client -connect <gateway-ip>:443 -CAfile ca-cert.pem

# With client cert
openssl s_client -connect <gateway-ip>:443 \
  -CAfile ca-cert.pem \
  -cert client-cert.pem \
  -key client-key.pem
```

2. **Check certificate details**:
```bash
# Check server cert in secret
kubectl get secret oculus-server-cert -n oculus -o jsonpath='{.data.tls\.crt}' | \
  base64 -d | openssl x509 -text -noout

# Verify SAN entries
kubectl get secret oculus-server-cert -n oculus -o jsonpath='{.data.tls\.crt}' | \
  base64 -d | openssl x509 -text -noout | grep -A1 "Subject Alternative Name"
```

3. **Test certificate validation**:
```bash
# Extract certs from secrets
kubectl get secret oculus-ca -n oculus -o jsonpath='{.data.ca\.crt}' | base64 -d > ca.crt
kubectl get secret oculus-server-cert -n oculus -o jsonpath='{.data.tls\.crt}' | base64 -d > server.crt

# Verify chain
openssl verify -CAfile ca.crt server.crt
```

### Debugging Performance

1. **Collect metrics**:
```bash
# Port-forward metrics endpoint
kubectl port-forward -n oculus svc/oculus-gateway-metrics 9100:9100

# Collect key metrics
curl -s http://localhost:9100/metrics | grep -E "traefik_entrypoint_requests_total|traefik_entrypoint_request_duration|traefik_entrypoint_open_connections"
```

2. **Profile resource usage**:
```bash
# CPU and memory over time
kubectl top pods -n oculus -l component=gateway --containers

# Watch for changes
watch -n 5 'kubectl top pods -n oculus -l component=gateway'
```

3. **Check for bottlenecks**:
```bash
# Connection limits
kubectl get deployment oculus-gateway -n oculus -o yaml | grep -A 10 resources

# Backend response times
kubectl logs -n oculus -l component=gateway | grep -o "duration=[0-9.]*" | sort -n
```

## Log Analysis

### Understanding Gateway Logs

Gateway logs include:
- **Access logs**: HTTP request details (if enabled)
- **Error logs**: Connection failures, backend errors
- **Debug logs**: Detailed routing and middleware processing

Log format:
```
time="2024-01-15T10:30:45Z" level=info msg="Request received" 
  method=POST path=/api/v1/push remote_addr=10.244.1.15 
  backend=mimir-distributor duration=0.125s status=200
```

### Common Error Messages

**"backend connection refused"**
- Backend service not ready or not running
- Check backend pod status

**"certificate verification failed"**
- mTLS certificate issue
- Verify CA and certificate configuration

**"context deadline exceeded"**
- Timeout exceeded
- Increase timeout or investigate backend performance

**"too many open files"**
- Resource limit reached
- Increase file descriptor limits or scale gateway

### Log Levels

Adjust log level for more detail:

```bash
kubectl patch oculusplatform oculus-platform -n oculus --type=merge -p '
spec:
  gateway:
    routing:
      logLevel: DEBUG'
```

Available levels: `DEBUG`, `INFO`, `WARN`, `ERROR`

## Performance Issues

### High Latency

**Causes**:
- Insufficient gateway resources
- Backend slowness
- Network latency
- Too few replicas

**Solutions**:
1. Scale gateway replicas
2. Increase CPU/memory limits
3. Enable HPA
4. Optimize backend performance
5. Review timeout settings

### High Memory Usage

**Causes**:
- Large request bodies
- Memory leaks (rare in Traefik)
- Insufficient memory limits

**Solutions**:
```bash
# Increase memory limits
kubectl patch oculusplatform oculus-platform -n oculus --type=merge -p '
spec:
  gateway:
    resources:
      limits:
        memory: 4Gi'

# Monitor for leaks
kubectl top pods -n oculus -l component=gateway --containers
```

### High CPU Usage

**Causes**:
- High request rate
- CPU-intensive operations (TLS, compression)
- Insufficient CPU allocation

**Solutions**:
```bash
# Enable HPA
kubectl patch oculusplatform oculus-platform -n oculus --type=merge -p '
spec:
  gateway:
    hpa:
      enabled: true
      targetCpuUtilization: 70'

# Increase CPU limits
kubectl patch oculusplatform oculus-platform -n oculus --type=merge -p '
spec:
  gateway:
    resources:
      limits:
        cpu: 8000m'
```

## Health Checks

### Gateway Health Endpoints

**Ping Endpoint**:
```bash
curl http://<gateway-ip>/ping
# Expected: 200 OK
```

**Metrics Endpoint**:
```bash
curl http://<gateway-ip>:9100/metrics
# Expected: Prometheus metrics
```

### Backend Health Status

Check backend health through gateway:

```bash
# Mimir health
curl http://<gateway-ip>/prometheus/api/v1/status/buildinfo

# Loki health
curl http://<gateway-ip>/loki/ready

# Tempo health
curl http://<gateway-ip>/tempo/ready
```

### Health Check Configuration

Adjust health check sensitivity:

```yaml
spec:
  gateway:
    healthCheck:
      enabled: true
      path: /health
      interval: 10s    # How often to check
      timeout: 5s      # Max time for health check
```

## Support Information

When requesting support, include:

1. **Gateway status**:
```bash
kubectl get pods -n oculus -l component=gateway -o wide
kubectl get oculusplatform oculus-platform -n oculus -o yaml
```

2. **Recent logs**:
```bash
kubectl logs -n oculus -l component=gateway --tail=200 > gateway-logs.txt
```

3. **Configuration**:
```bash
kubectl get configmap -n oculus oculus-gateway-static-config -o yaml > static-config.yaml
kubectl get configmap -n oculus oculus-gateway-dynamic-config -o yaml > dynamic-config.yaml
```

4. **Events**:
```bash
kubectl get events -n oculus --sort-by='.lastTimestamp' | grep gateway > gateway-events.txt
```

5. **Metrics snapshot**:
```bash
kubectl port-forward -n oculus svc/oculus-gateway-metrics 9100:9100 &
curl http://localhost:9100/metrics > gateway-metrics.txt
```

6. **Environment details**:
- Kubernetes version
- Oculus operator version
- Gateway configuration (sanitize sensitive data)
- Symptoms and timeline

## See Also

- [Gateway Documentation](GATEWAY.md) - Main gateway documentation
- [mTLS Setup Guide](GATEWAY_MTLS_SETUP.md) - Detailed mTLS configuration
- [Traefik Documentation](https://doc.traefik.io/traefik/) - Official Traefik docs
- [Kubernetes Debugging](https://kubernetes.io/docs/tasks/debug/) - Kubernetes debugging guide

