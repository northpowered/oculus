# Consul Cluster Recovery Runbook

**Purpose**: Step-by-step procedures for recovering Consul cluster from various failure scenarios  
**Audience**: Operations team, SREs, DevOps engineers  
**Last Updated**: January 19, 2026

## Overview

This runbook provides disaster recovery procedures for Consul cluster failures in the Oculus platform. Follow these procedures in order based on the failure scenario.

## Prerequisites

- `kubectl` access to the cluster
- Namespace where Oculus is deployed
- Consul recovery script: `scripts/fix-consul-rejoin-issue.sh`

## Failure Scenarios

### Scenario 1: Single Pod Failure (Automatic Recovery)

**Detection**:
- One Consul pod is not ready
- Other 2 pods are healthy
- Cluster has a leader

**Impact**: Low - Cluster maintains quorum and operations continue

**Recovery** (Automatic):
1. OrderedReady policy ensures sequential startup
2. Startup probe allows 5 minutes for pod to join
3. No manual intervention required

**Verification**:
```bash
# Check pod status
kubectl get pods -n <namespace> -l app=consul

# Verify cluster members
kubectl exec -n <namespace> consul-0 -- consul members

# Expected: 3 alive servers
```

**Manual Intervention** (if automatic recovery fails after 10 minutes):
```bash
# Force delete and recreate pod
kubectl delete pod <consul-pod> -n <namespace> --force --grace-period=0

# Wait for pod to restart
kubectl wait --for=condition=ready pod/<consul-pod> -n <namespace> --timeout=300s
```

---

### Scenario 2: Two Pods Down (Quorum Loss)

**Detection**:
- Two or more Consul pods are not ready
- No leader elected (quorum lost)
- Dependent components (Loki/Mimir) failing

**Impact**: High - Cluster non-operational, all components affected

**Recovery Steps**:

1. **Identify the healthy pod** (if any):
```bash
kubectl get pods -n <namespace> -l app=consul -o wide
```

2. **Scale down the StatefulSet**:
```bash
kubectl scale statefulset consul -n <namespace> --replicas=0
```

3. **Wait for all pods to terminate**:
```bash
kubectl wait --for=delete pod -l app=consul -n <namespace> --timeout=120s
```

4. **Delete PVCs** (if data is corrupted):
```bash
# Only if necessary - this wipes cluster state
kubectl delete pvc -n <namespace> data-consul-0 data-consul-1 data-consul-2
```

5. **Scale up the StatefulSet**:
```bash
kubectl scale statefulset consul -n <namespace> --replicas=3
```

6. **Monitor sequential startup**:
```bash
# Watch pods start in order
kubectl get pods -n <namespace> -l app=consul -w

# Expected order: consul-0 → consul-1 → consul-2
```

7. **Verify cluster formation**:
```bash
# Wait for all pods to be ready
kubectl wait --for=condition=ready pod -l app=consul -n <namespace> --timeout=600s

# Check leader
kubectl exec -n <namespace> consul-0 -- curl -s http://localhost:8500/v1/status/leader

# Check members
kubectl exec -n <namespace> consul-0 -- consul members
```

8. **Verify dependent components**:
```bash
# Check Loki pods
kubectl get pods -n <namespace> -l app=loki

# Check Mimir pods
kubectl get pods -n <namespace> -l app=mimir
```

**Estimated Recovery Time**: 5-10 minutes

---

### Scenario 3: "Server Rejoin Age Too Old" Error

**Detection**:
- Consul pods repeatedly restart
- Error in logs: `refusing to rejoin cluster because server has been offline for more than the configured server_rejoin_age_max`
- Cluster was offline for extended period (>30 days)

**Impact**: Critical - Cluster cannot start, all components blocked

**Automated Recovery**:
```bash
# Run the automated recovery script
./scripts/fix-consul-rejoin-issue.sh <namespace>
```

**Manual Recovery**:

1. **Confirm the issue**:
```bash
kubectl logs -n <namespace> consul-0 | grep "rejoin_age_max"
```

2. **Scale down Consul**:
```bash
kubectl scale statefulset consul -n <namespace> --replicas=0
```

3. **Delete stale PVCs**:
```bash
kubectl delete pvc -n <namespace> \
  data-consul-0 \
  data-consul-1 \
  data-consul-2
```

4. **Verify PVCs are deleted**:
```bash
kubectl get pvc -n <namespace> | grep consul
# Should return no results
```

5. **Scale up Consul**:
```bash
kubectl scale statefulset consul -n <namespace> --replicas=3
```

6. **Monitor startup**:
```bash
# Watch sequential startup
watch kubectl get pods -n <namespace> -l app=consul
```

7. **Verify cluster health**:
```bash
# Check leader election
kubectl exec -n <namespace> consul-0 -- consul operator raft list-peers

# Check all members
kubectl exec -n <namespace> consul-0 -- consul members
```

**Data Loss**: Safe - Consul only stores coordination metadata (ring membership), which is rebuilt automatically

**Estimated Recovery Time**: 10-15 minutes

---

### Scenario 4: Split-Brain Scenario

**Detection**:
- Multiple leaders reported
- Inconsistent cluster state across pods
- Network partition detected

**Impact**: Critical - Data inconsistency possible

**Recovery Steps**:

1. **Identify the partition**:
```bash
# Check leader from each pod
for i in 0 1 2; do
  echo "consul-$i:"
  kubectl exec -n <namespace> consul-$i -- curl -s http://localhost:8500/v1/status/leader
done
```

2. **Force immediate recovery**:
```bash
# Scale down completely
kubectl scale statefulset consul -n <namespace> --replicas=0

# Delete all PVCs to ensure clean state
kubectl delete pvc -n <namespace> data-consul-{0,1,2}

# Scale up with fresh state
kubectl scale statefulset consul -n <namespace> --replicas=3
```

3. **Verify no split-brain**:
```bash
# All pods should report same leader
for i in 0 1 2; do
  kubectl exec -n <namespace> consul-$i -- consul info | grep "leader_addr"
done
```

**Prevention**: Network policies and proper subnet configuration

**Estimated Recovery Time**: 15-20 minutes

---

### Scenario 5: Cascading Failure (All Components Down)

**Detection**:
- All Consul pods failing
- All Loki components failing
- All Mimir components failing
- Tempo may still be working (uses memberlist)

**Impact**: Critical - Complete observability platform outage

**Recovery Steps**:

1. **Recover Consul first** (follow Scenario 2 or 3)

2. **Wait for Consul cluster to stabilize**:
```bash
# Ensure 3/3 Consul servers are ready
kubectl get pods -n <namespace> -l app=consul
```

3. **Restart dependent components** (if needed):
```bash
# Loki
kubectl rollout restart deployment -n <namespace> -l app=loki
kubectl rollout restart statefulset -n <namespace> -l app=loki

# Mimir
kubectl rollout restart deployment -n <namespace> -l app=mimir
kubectl rollout restart statefulset -n <namespace> -l app=mimir
```

4. **Monitor init containers**:
```bash
# Check init container execution
kubectl logs -n <namespace> <pod-name> -c wait-for-consul
# Should show: "Consul cluster is ready!"
```

5. **Verify all components**:
```bash
# Run comprehensive check
./scripts/verify-consul-startup.sh <namespace>
```

**Estimated Recovery Time**: 20-30 minutes

---

## Post-Recovery Validation

### 1. Consul Health Checks
```bash
# Leader election
kubectl exec -n <namespace> consul-0 -- curl -s http://localhost:8500/v1/status/leader

# Cluster members (expect 3 alive)
kubectl exec -n <namespace> consul-0 -- consul members

# Raft status
kubectl exec -n <namespace> consul-0 -- consul operator raft list-peers
```

### 2. Ring Coordination Checks
```bash
# Loki ring
kubectl exec -n <namespace> loki-ingester-0 -- wget -qO- http://localhost:3100/ring | jq

# Mimir ingester ring
kubectl exec -n <namespace> mimir-ingester-0 -- wget -qO- http://localhost:8080/ingester/ring | jq
```

### 3. End-to-End Validation
```bash
# Write test metrics to Mimir
curl -X POST http://mimir-distributor.<namespace>.svc.cluster.local:8080/api/v1/push \
  -H "Content-Type: application/json" \
  -d '{"series":[{"labels":[{"name":"__name__","value":"test_metric"}],"samples":[{"value":123,"timestamp_ms":'$(date +%s000)'}]}]}'

# Query test metrics
curl http://mimir-query-frontend.<namespace>.svc.cluster.local:8080/prometheus/api/v1/query?query=test_metric
```

---

## Rollback Procedures

If the new reliability features cause issues:

### Rollback Step 1: Remove Pod Management Policy
```bash
kubectl patch statefulset consul -n <namespace> --type=strategic -p '
spec:
  podManagementPolicy: Parallel
'
```

### Rollback Step 2: Remove Startup Probe
```bash
# Manually edit StatefulSet
kubectl edit statefulset consul -n <namespace>
# Remove the startupProbe section
```

### Rollback Step 3: Remove Init Containers
```bash
# Redeploy with older operator version
# Or manually edit deployments to remove wait-for-consul init containers
```

---

## Emergency Contacts

| Role | Contact | Escalation Time |
|------|---------|----------------|
| Primary On-Call | [Your team contact] | Immediate |
| Secondary On-Call | [Backup contact] | After 15 minutes |
| Platform Team Lead | [Lead contact] | After 30 minutes |

---

## Incident Documentation Template

After recovery, document the incident:

```markdown
## Incident Report

**Date/Time**: [When incident occurred]
**Duration**: [Total downtime]
**Scenario**: [Which scenario from runbook]
**Root Cause**: [What caused the failure]

### Timeline
- [Time] - Issue detected
- [Time] - Recovery started
- [Time] - Service restored

### Actions Taken
1. [Step 1]
2. [Step 2]
...

### Lessons Learned
- [What went well]
- [What could be improved]

### Follow-up Actions
- [ ] [Action item 1]
- [ ] [Action item 2]
```

---

## Appendix

### Useful Commands

```bash
# Complete cluster health check
./scripts/verify-consul-startup.sh <namespace>

# Collect diagnostic logs
kubectl logs -n <namespace> -l app=consul --tail=200 > consul-logs.txt

# Export cluster configuration
kubectl get statefulset consul -n <namespace> -o yaml > consul-config.yaml

# Monitor events in real-time
kubectl get events -n <namespace> --watch --sort-by='.lastTimestamp'
```

### Configuration References

- Pod Management Policy: `OrderedReady`
- Startup Probe Timeout: 5 minutes (30 failures × 10s)
- Server Rejoin Age Max: 720h (30 days)
- Bootstrap Expect: 3 servers

### Related Documentation

- [Troubleshooting Guide](../troubleshooting/consul-startup-issues.md)
- [Implementation Summary](../../CONSUL_STARTUP_RELIABILITY_IMPLEMENTATION.md)
- [Original Bug Report](../../BUGFIX_CONSUL_REJOIN_AGE.md)
