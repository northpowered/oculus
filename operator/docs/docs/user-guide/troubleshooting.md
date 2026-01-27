# Troubleshooting

Common issues and solutions for Oculus deployments.

## General Troubleshooting Approach

When encountering issues:

1. **Check operator logs**: Start with the operator logs
2. **Check component logs**: Look at specific component logs
3. **Check events**: Review Kubernetes events
4. **Check metrics**: Use Prometheus/Grafana metrics
5. **Check connectivity**: Test network connectivity

## Operator Issues

### Operator Not Starting

**Symptoms**: Operator pod in CrashLoopBackOff

**Check logs**:
```bash
kubectl logs -n oculus-system -l app=oculus-operator --tail=100
```

**Common causes**:
- Missing or invalid CRDs
- RBAC permission issues
- Image pull errors

**Solutions**:

```bash
# Check CRDs are installed
kubectl get crds | grep oculus.io

# Reinstall CRDs if needed
kubectl apply -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/crd.yaml

# Check RBAC
kubectl auth can-i --list --as=system:serviceaccount:oculus-system:oculus-operator
```

### Operator Not Reconciling

**Symptoms**: Platform created but no components deployed

**Check events**:
```bash
kubectl describe oculusplatform <name>
kubectl get events -n <namespace> --sort-by='.lastTimestamp'
```

**Check operator logs**:
```bash
kubectl logs -n oculus-system -l app=oculus-operator -f | grep ERROR
```

## Component Issues

### Pods Not Starting

**Symptoms**: Pods stuck in Pending, ImagePullBackOff, or CrashLoopBackOff

**Diagnose**:
```bash
# Check pod status
kubectl get pods -n oculus

# Check specific pod
kubectl describe pod -n oculus <pod-name>

# Check logs
kubectl logs -n oculus <pod-name> --tail=100
```

**Common issues**:

=== "Pending"

    **Cause**: Insufficient resources

    **Solution**:
    ```bash
    # Check node resources
    kubectl describe nodes | grep -A 5 "Allocated resources"
    
    # Reduce resource requests or add nodes
    kubectl edit oculusplatform <name>
    ```

=== "ImagePullBackOff"

    **Cause**: Cannot pull container image

    **Solution**:
    ```bash
    # Check image name
    kubectl get pod -n oculus <pod-name> -o yaml | grep image:
    
    # Verify image exists
    docker pull <image-name>
    
    # Check image pull secrets
    kubectl get secrets -n oculus
    ```

=== "CrashLoopBackOff"

    **Cause**: Container crashes on startup

    **Solution**:
    ```bash
    # Check logs for error
    kubectl logs -n oculus <pod-name> --previous
    
    # Common issues:
    # - Configuration error
    # - Missing dependencies
    # - Storage connectivity
    ```

### Pods Constantly Restarting

**Symptoms**: High restart count

**Check**:
```bash
kubectl get pods -n oculus
kubectl describe pod -n oculus <pod-name>
kubectl logs -n oculus <pod-name> --previous
```

**Common causes**:
- Out of memory (OOMKilled)
- Failing health checks
- Configuration errors

**Solutions**:

```bash
# Check if OOMKilled
kubectl get pod -n oculus <pod-name> -o jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}'

# If OOM, increase memory
kubectl edit oculusplatform <name>
# Increase resources.limits.memory
```

## Storage Issues

### S3 Connection Errors

**Symptoms**: Components can't connect to S3

**Check logs**:
```bash
kubectl logs -n oculus -l app=mimir | grep -i s3
kubectl logs -n oculus -l app=loki | grep -i s3
```

**Common errors**:

=== "Connection Refused"

    **Cause**: Network connectivity

    **Test**:
    ```bash
    kubectl run -it --rm debug --image=curlimages/curl --restart=Never -- \
      curl http://minio.oculus.svc.cluster.local:9000/minio/health/live
    ```

=== "Access Denied"

    **Cause**: Invalid credentials or permissions

    **Test**:
    ```bash
    # Test with AWS CLI
    aws s3 ls s3://bucket-name --endpoint-url https://s3.amazonaws.com
    
    # Check credentials in config
    kubectl get oculusplatform <name> -o yaml | grep -A 10 storage
    ```

=== "Bucket Not Found"

    **Cause**: Bucket doesn't exist

    **Solution**:
    ```bash
    # Create bucket
    aws s3 mb s3://bucket-name
    
    # Or enable auto-creation for MinIO
    kubectl edit oculusplatform <name>
    # Set minio.autoCreateBuckets: true
    ```

### MinIO Issues

**MinIO pod not starting**:

```bash
# Check logs
kubectl logs -n oculus minio-0

# Check PVC
kubectl get pvc -n oculus
kubectl describe pvc -n oculus minio-pvc

# Check storage class
kubectl get storageclass
```

**MinIO out of space**:

```bash
# Check usage
kubectl exec -n oculus minio-0 -- df -h /data

# Solutions:
# 1. Increase PVC size (if supported)
# 2. Clean old data
# 3. Implement lifecycle policies
```

## Gateway Issues

### Gateway Not Routing

**Symptoms**: Cannot send data through gateway

**Check gateway status**:
```bash
kubectl get pods -n oculus -l app=gateway
kubectl logs -n oculus -l app=gateway --tail=50
```

**Test routing**:
```bash
# Test health endpoint
curl http://gateway.oculus.svc.cluster.local/health

# Test Prometheus endpoint
curl http://gateway.oculus.svc.cluster.local/prometheus/api/v1/status/config

# Test with data
curl -X POST http://gateway.oculus.svc.cluster.local/prometheus/api/v1/push \
  -H "Content-Type: application/x-protobuf" \
  -H "X-Scope-OrgID: default"
```

### mTLS Errors

**Symptoms**: Certificate validation errors

**Check certificates**:
```bash
# Check certificate expiration
kubectl get secret -n oculus gateway-client-certs -o json | \
  jq -r '.data."tls.crt"' | base64 -d | \
  openssl x509 -noout -dates

# Verify CA cert
kubectl get secret -n oculus gateway-ca -o json | \
  jq -r '.data."ca.crt"' | base64 -d | \
  openssl x509 -noout -text
```

## Query Issues

### Slow Queries

**Symptoms**: Grafana queries timing out or slow

**Check query performance**:

```promql
# Mimir query duration
histogram_quantile(0.99, 
  rate(mimir_query_frontend_duration_seconds_bucket[5m])
)

# Loki query duration
histogram_quantile(0.99,
  rate(loki_request_duration_seconds_bucket{route="loki_api_v1_query_range"}[5m])
)
```

**Solutions**:

1. **Reduce query range**: Query shorter time periods
2. **Use recording rules**: Pre-compute expensive queries
3. **Add replicas**: Scale query components
4. **Optimize queries**: Simplify PromQL/LogQL
5. **Check cardinality**: Reduce high-cardinality metrics

### No Data in Grafana

**Symptoms**: Grafana shows "No data"

**Check datasource**:
```bash
# Test datasource connection in Grafana
# Configuration -> Data sources -> Select datasource -> Save & test
```

**Check data is being ingested**:

```promql
# Check if metrics are being received
rate(mimir_distributor_samples_in_total[5m])

# Check if logs are being received
rate(loki_distributor_lines_received_total[5m])

# Check if traces are being received
rate(tempo_distributor_spans_received_total[5m])
```

**Check tenant header**:
```bash
# Verify correct tenant in datasource configuration
kubectl get configmap -n oculus grafana-datasources -o yaml
```

## Multi-tenancy Issues

### Tenant Data Not Appearing

**Check tenant exists**:
```bash
kubectl get tenants
kubectl describe tenant <tenant-name>
```

**Check tenant header**:
```bash
# Verify header is correct
curl -v http://gateway.oculus.svc.cluster.local/prometheus/api/v1/query \
  -H "X-Scope-OrgID: <tenant-id>" \
  --data-urlencode 'query=up'
```

### 401 Unauthorized Errors

**Cause**: Tenant validation failing

**Check configuration**:
```bash
kubectl get oculusplatform -o yaml | grep -A 10 multitenancy
```

**Solutions**:
- Verify tenant exists: `kubectl get tenant <tenant-id>`
- Check authEnabled setting
- Verify tenantHeader matches what clients send

## Performance Issues

### High Memory Usage

**Identify culprit**:
```bash
kubectl top pods -n oculus --sort-by=memory
```

**Check specific component**:
```bash
# Check Mimir
kubectl logs -n oculus -l app=mimir | grep -i memory

# Check cardinality (often cause of high memory)
curl http://mimir.oculus.svc.cluster.local:8080/prometheus/api/v1/status/tsdb | jq .
```

**Solutions**:
1. Increase memory limits
2. Reduce cardinality
3. Scale horizontally (add replicas)
4. Enable HPA

### High CPU Usage

**Check**:
```bash
kubectl top pods -n oculus --sort-by=cpu
```

**Solutions**:
1. Increase CPU limits
2. Add replicas
3. Enable HPA
4. Optimize queries

### Disk Space Issues

**For MinIO**:
```bash
kubectl exec -n oculus minio-0 -- df -h /data
```

**Solutions**:
1. Increase PVC size
2. Implement lifecycle policies
3. Clean old data

## Network Issues

### DNS Resolution Failures

**Test**:
```bash
kubectl run -it --rm debug --image=nicolaka/netshoot --restart=Never -- \
  nslookup mimir.oculus.svc.cluster.local
```

**Check CoreDNS**:
```bash
kubectl get pods -n kube-system -l k8s-app=kube-dns
kubectl logs -n kube-system -l k8s-app=kube-dns
```

### Service Not Accessible

**Check service**:
```bash
kubectl get svc -n oculus
kubectl describe svc -n oculus <service-name>
```

**Check endpoints**:
```bash
kubectl get endpoints -n oculus <service-name>
```

### Network Policies Blocking Traffic

**Check network policies**:
```bash
kubectl get networkpolicies -n oculus
kubectl describe networkpolicy -n oculus <policy-name>
```

## Debugging Commands

### Quick Health Check

```bash
#!/bin/bash
# Quick health check script

echo "=== Operator Status ==="
kubectl get pods -n oculus-system

echo -e "\n=== Platform Status ==="
kubectl get oculusplatforms --all-namespaces

echo -e "\n=== Component Pods ==="
kubectl get pods -n oculus

echo -e "\n=== Services ==="
kubectl get svc -n oculus

echo -e "\n=== Recent Events ==="
kubectl get events -n oculus --sort-by='.lastTimestamp' | tail -20

echo -e "\n=== Resource Usage ==="
kubectl top pods -n oculus
```

### Component Logs

```bash
# Operator logs
kubectl logs -n oculus-system -l app=oculus-operator --tail=100

# Mimir logs
kubectl logs -n oculus -l app=mimir --tail=50

# Loki logs
kubectl logs -n oculus -l app=loki --tail=50

# Tempo logs
kubectl logs -n oculus -l app=tempo --tail=50

# Gateway logs
kubectl logs -n oculus -l app=gateway --tail=50

# Grafana logs
kubectl logs -n oculus -l app=grafana --tail=50
```

### Metrics Checks

```bash
# Check ingestion rates
curl -s http://mimir.oculus.svc.cluster.local:8080/metrics | grep distributor_samples_in_total

# Check active series
curl -s http://mimir.oculus.svc.cluster.local:8080/metrics | grep ingester_active_series

# Check storage
curl -s http://mimir.oculus.svc.cluster.local:8080/metrics | grep tsdb_storage
```

## Getting Help

### Collect Diagnostic Information

```bash
# Collect diagnostic bundle
kubectl cluster-info dump -n oculus > oculus-diagnostics.txt
kubectl get all -n oculus -o yaml > oculus-resources.yaml
kubectl logs -n oculus-system -l app=oculus-operator --tail=500 > operator-logs.txt
kubectl describe oculusplatform -A > platforms.txt
```

### Community Support

- **GitHub Issues**: [github.com/oculus/oculus-operator/issues](https://github.com/oculus/oculus-operator/issues)
- **Documentation**: [docs.oculus.io](https://docs.oculus.io)
- **Slack Community**: Join our Slack channel

### Bug Reports

When reporting bugs, include:

1. **Version information**:
   ```bash
   kubectl get deployment -n oculus-system oculus-operator -o yaml | grep image:
   ```

2. **Platform configuration**:
   ```bash
   kubectl get oculusplatform <name> -o yaml
   ```

3. **Error logs**:
   ```bash
   kubectl logs -n oculus-system -l app=oculus-operator --tail=200
   ```

4. **Component status**:
   ```bash
   kubectl get pods -n oculus
   kubectl describe pod -n oculus <failing-pod>
   ```

## Common Error Messages

| Error Message | Component | Solution |
|---------------|-----------|----------|
| "failed to create bucket" | MinIO | Check MinIO is running, autoCreateBuckets enabled |
| "context deadline exceeded" | Any | Increase timeouts, check network |
| "too many open files" | Mimir/Loki | Increase file descriptor limits |
| "OOMKilled" | Any | Increase memory limits |
| "ImagePullBackOff" | Any | Check image name and registry access |
| "tenant not found" | Gateway | Create tenant or disable authEnabled |
| "permission denied" | S3 | Check IAM permissions |

## Next Steps

- :material-book: [User Guide](index.md) - Back to user guide
- :material-cog: [Configuration](configuration.md) - Review configuration
- :material-github: [GitHub Issues](https://github.com/oculus/oculus-operator/issues) - Report bugs

