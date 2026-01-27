# Troubleshooting Consul Startup Issues

This guide helps diagnose and resolve Consul startup and leader election issues in the Oculus platform.

## Common Issues

### 1. "No cluster leader" Error

**Symptoms**:
- Consul pods are running but not ready
- Loki/Mimir components crash with connection errors
- Error in logs: `Unexpected response code: 500 (No cluster leader)`

**Diagnosis**:
```bash
# Check Consul pod status
kubectl get pods -n <namespace> -l app=consul

# Check Consul leader
kubectl exec -n <namespace> consul-0 -- curl -s http://localhost:8500/v1/status/leader

# Check cluster members
kubectl exec -n <namespace> consul-0 -- consul members
```

**Solutions**:

#### Solution 1: Wait for Leader Election (Automatic)
With the new reliability features, Consul should elect a leader automatically. The startup probe allows up to 5 minutes for initial cluster formation.

```bash
# Monitor startup progress
kubectl logs -n <namespace> consul-0 -f

# Watch pod readiness
kubectl get pods -n <namespace> -l app=consul -w
```

#### Solution 2: Check Pod Management Policy
Ensure the StatefulSet uses OrderedReady for sequential startup:

```bash
kubectl get statefulset consul -n <namespace> -o jsonpath='{.spec.podManagementPolicy}'
# Should output: OrderedReady
```

If not set correctly:
```bash
kubectl patch statefulset consul -n <namespace> -p '{"spec":{"podManagementPolicy":"OrderedReady"}}'
```

#### Solution 3: Manual Recovery (Last Resort)
If automatic recovery fails after 10 minutes, use the recovery script:

```bash
./scripts/fix-consul-rejoin-issue.sh <namespace>
```

### 2. Server Rejoin Age Too Old

**Symptoms**:
- Error: `refusing to rejoin cluster because server has been offline for more than the configured server_rejoin_age_max`
- Consul pods restart repeatedly

**Diagnosis**:
```bash
# Check pod logs
kubectl logs -n <namespace> consul-0 | grep "rejoin"

# Check PVC age
kubectl get pvc -n <namespace> -l app=consul
```

**Solutions**:

#### Solution 1: Automatic Rejoin (New Feature)
With `server_rejoin_age_max: 720h` (30 days), Consul now allows rejoining after extended downtime automatically.

#### Solution 2: Manual Recovery
If cluster was offline for >30 days:

```bash
# Use the automated recovery script
./scripts/fix-consul-rejoin-issue.sh <namespace>
```

Or manual steps:
```bash
# 1. Scale down Consul
kubectl scale statefulset consul -n <namespace> --replicas=0

# 2. Delete stale PVCs
kubectl delete pvc -n <namespace> data-consul-0 data-consul-1 data-consul-2

# 3. Scale up Consul
kubectl scale statefulset consul -n <namespace> --replicas=3

# 4. Wait for cluster formation
kubectl wait --for=condition=ready pod -l app=consul -n <namespace> --timeout=600s
```

### 3. Dependent Components Start Before Consul

**Symptoms**:
- Loki/Mimir pods crash immediately after starting
- Init container logs missing or show errors
- Error: `connection refused` to Consul

**Diagnosis**:
```bash
# Check if init containers exist
kubectl get pod <loki-pod> -n <namespace> -o jsonpath='{.spec.initContainers[*].name}'
# Should include: wait-for-consul

# Check init container logs
kubectl logs <loki-pod> -n <namespace> -c wait-for-consul
```

**Solutions**:

#### Solution 1: Verify Init Containers
Init containers should be automatically added by the operator. Verify they exist:

```bash
# Check Loki distributor
kubectl get deployment loki-distributor -n <namespace> -o yaml | grep -A5 initContainers

# Check Mimir ingester
kubectl get statefulset mimir-ingester -n <namespace> -o yaml | grep -A5 initContainers
```

#### Solution 2: Redeploy if Missing
If init containers are missing, the operator needs to be updated:

```bash
# Redeploy the OculusPlatform CR
kubectl apply -f your-oculus-platform.yaml
```

### 4. Pods Start in Parallel Instead of Sequentially

**Symptoms**:
- All Consul pods start at the same time
- Leader election takes longer than expected
- Intermittent leader election failures

**Diagnosis**:
```bash
# Check pod start times
kubectl get pods -n <namespace> -l app=consul -o custom-columns=NAME:.metadata.name,START_TIME:.status.startTime
```

**Solutions**:

#### Solution 1: Verify Pod Management Policy
```bash
kubectl get statefulset consul -n <namespace> -o jsonpath='{.spec.podManagementPolicy}'
```

Should output: `OrderedReady`

If not, update the StatefulSet:
```bash
kubectl patch statefulset consul -n <namespace> --type=strategic -p '
spec:
  podManagementPolicy: OrderedReady
'

# Restart StatefulSet
kubectl rollout restart statefulset consul -n <namespace>
```

### 5. Startup Probe Fails Repeatedly

**Symptoms**:
- Consul pods stuck in "not ready" state
- Startup probe failures in pod events
- Pods restart before leader election completes

**Diagnosis**:
```bash
# Check pod events
kubectl describe pod consul-0 -n <namespace> | grep -A10 Events

# Check probe configuration
kubectl get pod consul-0 -n <namespace> -o jsonpath='{.spec.containers[0].startupProbe}'
```

**Solutions**:

#### Solution 1: Verify Probe Configuration
Startup probe should have:
- `failureThreshold: 30` (5 minutes total)
- `periodSeconds: 10`
- `path: /v1/status/leader`

#### Solution 2: Check Consul HTTP API
```bash
# Manually check if Consul API is responding
kubectl exec -n <namespace> consul-0 -- curl -v http://localhost:8500/v1/status/leader
```

## Verification Commands

### Check Cluster Health
```bash
# Run comprehensive verification
./scripts/verify-consul-startup.sh <namespace>
```

### Manual Checks
```bash
# 1. Check leader
kubectl exec -n <namespace> consul-0 -- curl -s http://localhost:8500/v1/status/leader

# 2. Check members
kubectl exec -n <namespace> consul-0 -- consul members

# 3. Check Raft peers
kubectl exec -n <namespace> consul-0 -- consul operator raft list-peers

# 4. Check pod management policy
kubectl get statefulset consul -n <namespace> -o jsonpath='{.spec.podManagementPolicy}'

# 5. Check startup probe
kubectl get pod consul-0 -n <namespace> -o jsonpath='{.spec.containers[0].startupProbe}' | jq

# 6. Check init containers on dependents
kubectl get deployment loki-distributor -n <namespace> -o jsonpath='{.spec.template.spec.initContainers[*].name}'
```

## Prevention

### 1. Monitor Consul Health
Add alerts for Consul cluster health:

```yaml
# Prometheus alert example
- alert: ConsulNoLeader
  expr: consul_raft_leader == 0
  for: 5m
  annotations:
    summary: "Consul has no leader"
    description: "Consul cluster has no elected leader for 5 minutes"
```

### 2. Regular Backups
Although Consul KV data is ephemeral for Oculus use case, consider periodic snapshots:

```bash
# Take snapshot
kubectl exec -n <namespace> consul-0 -- consul snapshot save /tmp/backup.snap

# Copy snapshot
kubectl cp <namespace>/consul-0:/tmp/backup.snap ./consul-backup-$(date +%Y%m%d).snap
```

### 3. Test Recovery Procedures
Regularly test recovery scenarios:

```bash
# Test 1: Single pod failure
kubectl delete pod consul-1 -n <namespace>
# Verify automatic recovery

# Test 2: Full cluster restart
kubectl rollout restart statefulset consul -n <namespace>
# Verify sequential startup and leader election
```

## Getting Help

If issues persist:

1. Collect diagnostic information:
```bash
# Get all Consul pod logs
kubectl logs -n <namespace> -l app=consul --tail=100 > consul-logs.txt

# Get pod descriptions
kubectl describe pods -n <namespace> -l app=consul > consul-pods.txt

# Get StatefulSet configuration
kubectl get statefulset consul -n <namespace> -o yaml > consul-statefulset.yaml

# Get events
kubectl get events -n <namespace> --sort-by='.lastTimestamp' > events.txt
```

2. Check the implementation documentation:
   - `CONSUL_STARTUP_RELIABILITY_IMPLEMENTATION.md`
   - `BUGFIX_CONSUL_REJOIN_AGE.md`

3. Review Consul documentation:
   - [Consul Architecture](https://developer.hashicorp.com/consul/docs/architecture)
   - [Consul on Kubernetes](https://developer.hashicorp.com/consul/docs/k8s)
