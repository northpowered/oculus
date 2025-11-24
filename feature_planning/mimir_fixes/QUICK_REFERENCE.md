# Mimir Fixes - Quick Reference Guide

## Quick Status Check

```bash
# Check all Mimir pods
kubectl -n oculus-01 get pods | grep mimir

# Check for errors in all Mimir logs
kubectl -n oculus-01 logs -l component=mimir --tail=50 | grep -i error

# Check specific component
kubectl -n oculus-01 logs mimir-ingester-0 --tail=20
```

## Common Commands

### Operator Management

```bash
# Rebuild operator
cd /Users/northpowered/projects/oculus/operator && make build

# Restart operator
kubectl -n oculus-operator delete pod -l app=oculus-operator

# Force reconciliation
kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local \
  force-reconcile="$(date +%s)" --overwrite

# Check operator logs
kubectl -n oculus-operator logs -l app=oculus-operator --tail=100
```

### ConfigMap Management

```bash
# Delete all Mimir ConfigMaps
kubectl -n oculus-01 delete configmap -l component=mimir

# Delete specific ConfigMap
kubectl -n oculus-01 delete configmap mimir-querier-config

# View ConfigMap content
kubectl -n oculus-01 get configmap mimir-ingester-config -o yaml | less

# Check specific config section
kubectl -n oculus-01 get configmap mimir-querier-config -o yaml | grep -A 10 "querier:"
```

### Pod Management

```bash
# Delete all Mimir pods
kubectl -n oculus-01 delete pod -l component=mimir

# Delete specific pod
kubectl -n oculus-01 delete pod mimir-ingester-0

# Delete StatefulSet (forces recreation)
kubectl -n oculus-01 delete statefulset mimir-ingester
kubectl -n oculus-01 delete statefulset mimir-compactor
kubectl -n oculus-01 delete statefulset mimir-store-gateway

# Watch pod restart
watch kubectl -n oculus-01 get pods | grep mimir
```

### Log Analysis

```bash
# Recent errors in all pods
kubectl -n oculus-01 logs -l component=mimir --tail=100 | grep -i "error\|failed\|permission denied"

# Configuration errors
kubectl -n oculus-01 logs -l component=mimir --tail=100 | grep -i "field.*not found\|unmarshal"

# Startup messages
kubectl -n oculus-01 logs -l component=mimir --tail=100 | grep "Application started\|Starting application"

# TSDB status
kubectl -n oculus-01 logs mimir-ingester-0 | grep -i "tsdb\|wal"

# Ring status
kubectl -n oculus-01 logs -l component=mimir | grep -i "ring\|registered\|ACTIVE"

# Follow logs real-time
kubectl -n oculus-01 logs -f mimir-ingester-0
```

### Testing Commands

```bash
# Port forward to distributor
kubectl -n oculus-01 port-forward svc/mimir-distributor 8080:8080 &

# Port forward to query frontend
kubectl -n oculus-01 port-forward svc/mimir-query-frontend 8081:8080 &

# Send test metric
curl -X POST http://localhost:8080/api/v1/push \
  -H "Content-Type: application/json" \
  -d '{"series":[{"labels":[{"name":"__name__","value":"test_metric"}],"samples":[{"timestamp":'$(date +%s%N | cut -b1-13)',"value":42}]}]}'

# Query test metric
curl -s "http://localhost:8081/prometheus/api/v1/query?query=test_metric" | jq

# Health checks
curl -s http://localhost:8080/ready && echo " - Distributor ready"
curl -s http://localhost:8081/ready && echo " - Query Frontend ready"

# Kill port forwards
pkill -f "port-forward"
```

### Volume and Storage

```bash
# Check volume mounts in pod
kubectl -n oculus-01 get pod mimir-ingester-0 -o jsonpath='{.spec.volumes}' | jq
kubectl -n oculus-01 get pod mimir-ingester-0 -o jsonpath='{.spec.containers[0].volumeMounts}' | jq

# Check data directory
kubectl -n oculus-01 exec mimir-ingester-0 -- ls -lah /data/tsdb/
kubectl -n oculus-01 exec mimir-compactor-0 -- ls -lah /data/compactor/

# Check disk usage
kubectl -n oculus-01 exec mimir-ingester-0 -- df -h /data
kubectl -n oculus-01 exec mimir-compactor-0 -- df -h /data

# Test write permissions
kubectl -n oculus-01 exec mimir-ingester-0 -- touch /data/test && echo "Writable!"
```

### Resource Monitoring

```bash
# CPU and memory usage
kubectl -n oculus-01 top pods | grep mimir

# Events
kubectl -n oculus-01 get events --sort-by='.lastTimestamp' | grep mimir | tail -20

# Describe pod (full details)
kubectl -n oculus-01 describe pod mimir-ingester-0
```

## Component-Specific Checks

### Distributor

```bash
# Status
kubectl -n oculus-01 get pod -l microservice=distributor,component=mimir

# Logs
kubectl -n oculus-01 logs -l microservice=distributor,component=mimir --tail=20

# Ring status
kubectl -n oculus-01 logs -l microservice=distributor,component=mimir | grep "ring\|ACTIVE"

# Ingestion activity
kubectl -n oculus-01 logs -l microservice=distributor,component=mimir --tail=50 | grep -i "push\|sample"
```

### Ingester

```bash
# Status
kubectl -n oculus-01 get pod mimir-ingester-0

# Logs
kubectl -n oculus-01 logs mimir-ingester-0 --tail=20

# TSDB status
kubectl -n oculus-01 logs mimir-ingester-0 | grep "TSDB opened\|tsdb"

# Data directory
kubectl -n oculus-01 exec mimir-ingester-0 -- ls -lah /data/tsdb/

# Ring status
kubectl -n oculus-01 logs mimir-ingester-0 | grep "ring\|ACTIVE\|registered"
```

### Querier

```bash
# Status
kubectl -n oculus-01 get pod -l microservice=querier,component=mimir

# Logs
kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=20

# Config errors
kubectl -n oculus-01 logs -l microservice=querier,component=mimir | grep -i "field.*not found\|error"

# Query activity
kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=50 | grep -i "query\|execute"
```

### Query Frontend

```bash
# Status
kubectl -n oculus-01 get pod -l microservice=query-frontend,component=mimir

# Logs
kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir --tail=20

# Querier connections
kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir | grep "queriers connected"

# Query activity
kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir --tail=50 | grep -i "query"
```

### Store Gateway

```bash
# Status
kubectl -n oculus-01 get pod mimir-store-gateway-0

# Logs
kubectl -n oculus-01 logs mimir-store-gateway-0 --tail=20

# S3 sync status
kubectl -n oculus-01 logs mimir-store-gateway-0 | grep -i "s3\|storage\|blocks\|sync"

# Config errors
kubectl -n oculus-01 logs mimir-store-gateway-0 | grep -i "field.*not found\|error"
```

### Compactor

```bash
# Status
kubectl -n oculus-01 get pod mimir-compactor-0

# Logs
kubectl -n oculus-01 logs mimir-compactor-0 --tail=20

# Compaction activity
kubectl -n oculus-01 logs mimir-compactor-0 | grep -i "compact\|merge\|blocks"

# Data directory
kubectl -n oculus-01 exec mimir-compactor-0 -- ls -lah /data/compactor/

# S3 connectivity
kubectl -n oculus-01 logs mimir-compactor-0 | grep -i "s3\|storage"
```

## Troubleshooting Workflows

### Pod CrashLoopBackOff

```bash
# 1. Check pod events
kubectl -n oculus-01 describe pod <pod-name> | grep -A 20 "Events:"

# 2. Check logs
kubectl -n oculus-01 logs <pod-name> --tail=100

# 3. Check previous instance logs (if restarted)
kubectl -n oculus-01 logs <pod-name> --previous --tail=100

# 4. Check ConfigMap
kubectl -n oculus-01 get configmap <config-name> -o yaml | less

# 5. Force recreate
kubectl -n oculus-01 delete configmap <config-name>
kubectl -n oculus-01 delete pod <pod-name>
```

### Configuration Not Updating

```bash
# 1. Verify operator image is updated
kubectl -n oculus-operator get pod -l app=oculus-operator \
  -o jsonpath='{.items[0].status.containerStatuses[0].imageID}'

# 2. Check operator logs
kubectl -n oculus-operator logs -l app=oculus-operator --tail=100

# 3. Delete ConfigMap
kubectl -n oculus-01 delete configmap <config-name>

# 4. Force reconciliation
kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local \
  force-reconcile="$(date +%s)" --overwrite

# 5. Wait and verify
sleep 10
kubectl -n oculus-01 get configmap <config-name> -o yaml
```

### Permission Denied Errors

```bash
# 1. Check pod security context
kubectl -n oculus-01 get pod <pod-name> \
  -o jsonpath='{.spec.securityContext}' | jq

kubectl -n oculus-01 get pod <pod-name> \
  -o jsonpath='{.spec.containers[0].securityContext}' | jq

# 2. Check volume mounts
kubectl -n oculus-01 get pod <pod-name> \
  -o jsonpath='{.spec.containers[0].volumeMounts}' | jq

# 3. Check inside pod
kubectl -n oculus-01 exec -it <pod-name> -- /bin/sh
$ id  # Check user ID
$ ls -la /data  # Check permissions
$ touch /data/test  # Test write
$ exit

# 4. Verify volumes in StatefulSet/Deployment
kubectl -n oculus-01 get sts <sts-name> -o yaml | grep -A 30 "volumes:"
```

### Query Not Working

```bash
# 1. Check all components are running
kubectl -n oculus-01 get pods | grep mimir

# 2. Check querier is connected to frontend
kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir | grep "queriers connected"

# 3. Check ingester has data
kubectl -n oculus-01 exec mimir-ingester-0 -- ls -lah /data/tsdb/

# 4. Try query with curl
kubectl -n oculus-01 port-forward svc/mimir-query-frontend 8081:8080 &
curl -s "http://localhost:8081/prometheus/api/v1/query?query=up" | jq
pkill -f "port-forward"

# 5. Check logs for errors
kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=50
kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir --tail=50
```

### S3 Connection Issues

```bash
# 1. Check MinIO is running
kubectl -n oculus-01 get pod -l app=minio

# 2. Check secret exists
kubectl -n oculus-01 get secret mimir-secret
kubectl -n oculus-01 get secret mimir-secret -o jsonpath='{.data}' | jq

# 3. Check S3 connectivity from pod
kubectl -n oculus-01 exec mimir-ingester-0 -- wget -O- http://minio.oculus-01.svc.cluster.local:9000

# 4. Check component logs for S3 errors
kubectl -n oculus-01 logs mimir-ingester-0 | grep -i "s3\|endpoint\|error"

# 5. Verify S3 config in ConfigMap
kubectl -n oculus-01 get configmap mimir-ingester-config -o yaml | grep -A 10 "s3:"
```

## File Quick Reference

### Files Modified

```
operator/
├── oculus_operator/
│   ├── templates/
│   │   └── mimir_config.py          # Config templates for all components
│   └── builders/
│       └── mimir_builder.py          # StatefulSet/Deployment generation
```

### Backup Commands

```bash
# Before changes
cp operator/oculus_operator/templates/mimir_config.py operator/oculus_operator/templates/mimir_config.py.backup
cp operator/oculus_operator/builders/mimir_builder.py operator/oculus_operator/builders/mimir_builder.py.backup

# Restore if needed
cp operator/oculus_operator/templates/mimir_config.py.backup operator/oculus_operator/templates/mimir_config.py
cp operator/oculus_operator/builders/mimir_builder.py.backup operator/oculus_operator/builders/mimir_builder.py
```

## One-Liners

```bash
# Complete rebuild and redeploy
cd /Users/northpowered/projects/oculus/operator && make build && \
kubectl -n oculus-01 delete configmap -l component=mimir && \
kubectl -n oculus-operator delete pod -l app=oculus-operator && \
sleep 15 && \
kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local force-reconcile="$(date +%s)" --overwrite

# Check all components healthy
kubectl -n oculus-01 get pods | grep mimir | grep -v Running && echo "❌ Issues found" || echo "✅ All running"

# Tail all Mimir logs
kubectl -n oculus-01 logs -f -l component=mimir --max-log-requests=10

# Export all Mimir state
kubectl -n oculus-01 get all,configmap,secret -l component=mimir -o yaml > mimir-state-$(date +%s).yaml
```

## Emergency Procedures

### Complete Mimir Reset

```bash
# WARNING: This deletes all Mimir data!

# 1. Delete all Mimir resources
kubectl -n oculus-01 delete statefulset -l component=mimir
kubectl -n oculus-01 delete deployment -l component=mimir
kubectl -n oculus-01 delete configmap -l component=mimir
kubectl -n oculus-01 delete pod -l component=mimir

# 2. Wait for cleanup
sleep 30

# 3. Force reconciliation
kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local \
  force-reconcile="$(date +%s)" --overwrite

# 4. Wait for recreation
sleep 60

# 5. Verify
kubectl -n oculus-01 get pods | grep mimir
```

### Operator Rollback

```bash
# 1. Revert code
cd /Users/northpowered/projects/oculus
git checkout HEAD~1 operator/

# 2. Rebuild
cd operator && make build

# 3. Restart operator
kubectl -n oculus-operator delete pod -l app=oculus-operator

# 4. Force full redeploy
kubectl -n oculus-01 delete configmap -l component=mimir
kubectl -n oculus-01 delete statefulset -l component=mimir
kubectl -n oculus-01 delete deployment -l component=mimir

# 5. Trigger reconciliation
sleep 15
kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local \
  force-reconcile="$(date +%s)" --overwrite
```

---

**Keep this handy during implementation!** 🚀

