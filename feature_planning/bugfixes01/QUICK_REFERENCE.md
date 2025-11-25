# Bugfixes #01 - Quick Reference Guide

## 🚀 Quick Start

```bash
# 1. Fix Mimir S3 field naming
cd /Users/northpowered/projects/oculus/operator
# Change s3_force_path_style to s3forcepathstyle in mimir_config.py

# 2. Fix Tempo DNS
# Change minio.minio to minio.{namespace} in tempo_builder.py

# 3. Fix Loki credentials
# Add AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY to loki_builder.py

# 4. Rebuild and deploy
docker build -t northpowered/oculus-operator:latest .
kubectl rollout restart deployment oculus-operator -n oculus-operator
kubectl delete oculusplatform oculus-local -n oculus-01
kubectl apply -f /Users/northpowered/projects/oculus/examples/tests/oculus-platform.yaml
```

---

## 📋 Issues Summary

| # | Component | Error | Fix | Priority |
|---|-----------|-------|-----|----------|
| 1 | **Mimir** (all) | `field s3_force_path_style not found` | Change to `s3forcepathstyle` | **Critical** |
| 2 | **Tempo** (3 pods) | `no such host: minio.minio.svc.cluster.local` | Use namespace-aware DNS | **Critical** |
| 3 | **Loki** (2 pods) | `NoCredentialProviders` | Add AWS env vars | **Critical** |

---

## 🔍 Quick Diagnostics

### Check Pod Status
```bash
kubectl get pods -n oculus-01 | grep -E 'CrashLoopBackOff|Error'
```

### Check Specific Component Logs
```bash
# Mimir
kubectl logs -n oculus-01 $(kubectl get pod -n oculus-01 -l app=mimir-distributor -o name | head -1) --tail=20

# Tempo
kubectl logs -n oculus-01 $(kubectl get pod -n oculus-01 -l app=tempo-distributor -o name | head -1) --tail=20

# Loki
kubectl logs -n oculus-01 loki-compactor-0 --tail=20
kubectl logs -n oculus-01 $(kubectl get pod -n oculus-01 -l app=loki-querier -o name | head -1) --tail=20
```

### Check All Failing Pods at Once
```bash
for pod in $(kubectl get pods -n oculus-01 --field-selector=status.phase!=Running -o name); do
  echo "=== $pod ==="
  kubectl logs -n oculus-01 $pod --tail=5 2>&1 | head -10
  echo ""
done
```

---

## 🛠️ Fix Templates

### Fix #1: Mimir S3 Field (mimir_config.py)

**Find:**
```yaml
s3_force_path_style: ${S3_FORCE_PATH_STYLE}
```

**Replace with:**
```yaml
s3forcepathstyle: ${S3_FORCE_PATH_STYLE}
```

**Command:**
```bash
cd /Users/northpowered/projects/oculus/operator
sed -i '' 's/s3_force_path_style:/s3forcepathstyle:/g' oculus_operator/templates/mimir_config.py
```

---

### Fix #2: Tempo DNS (tempo_builder.py)

**Find:**
```python
value="http://minio.minio.svc.cluster.local:9000"
```

**Replace with:**
```python
value=f"http://minio.{self.namespace}.svc.cluster.local:9000"
```

**Search command:**
```bash
cd /Users/northpowered/projects/oculus/operator
grep -n "minio.minio" oculus_operator/builders/tempo_builder.py
```

---

### Fix #3: Loki Credentials (loki_builder.py)

**Add these environment variables:**
```python
EnvVar(
    name="AWS_ACCESS_KEY_ID",
    value_from=EnvVarSource(
        secret_key_ref=SecretKeySelector(
            name="minio-credentials",
            key="access-key"
        )
    )
),
EnvVar(
    name="AWS_SECRET_ACCESS_KEY",
    value_from=EnvVarSource(
        secret_key_ref=SecretKeySelector(
            name="minio-credentials",
            key="secret-key"
        )
    )
),
```

---

## ✅ Verification Commands

### Verify Fix #1 (Mimir)
```bash
# Should show "s3forcepathstyle" (no underscores)
grep "s3forcepathstyle" /Users/northpowered/projects/oculus/operator/oculus_operator/templates/mimir_config.py

# Should return nothing
grep "s3_force_path_style:" /Users/northpowered/projects/oculus/operator/oculus_operator/templates/mimir_config.py
```

### Verify Fix #2 (Tempo)
```bash
# Should NOT find minio.minio
grep "minio.minio" /Users/northpowered/projects/oculus/operator/oculus_operator/builders/tempo_builder.py

# Should find namespace-aware DNS
grep "minio\.{" /Users/northpowered/projects/oculus/operator/oculus_operator/builders/tempo_builder.py
```

### Verify Fix #3 (Loki)
```bash
# Should find AWS credentials
grep "AWS_ACCESS_KEY_ID" /Users/northpowered/projects/oculus/operator/oculus_operator/builders/loki_builder.py
grep "AWS_SECRET_ACCESS_KEY" /Users/northpowered/projects/oculus/operator/oculus_operator/builders/loki_builder.py
```

### Verify Deployment Success
```bash
# All pods should be Running
kubectl get pods -n oculus-01 | grep -v Running | wc -l
# Expected: 1 (just the header line)

# No CrashLoopBackOff
kubectl get pods -n oculus-01 | grep CrashLoopBackOff | wc -l
# Expected: 0

# OculusPlatform status
kubectl get oculusplatform oculus-local -n oculus-01 -o jsonpath='{.status.phase}'
# Expected: Running
```

---

## 🎯 Success Indicators

### Mimir Fixed ✅
```bash
kubectl logs -n oculus-01 $(kubectl get pod -n oculus-01 -l app=mimir-distributor -o name | head -1) 2>&1 | grep -i "error"
# Expected: No "field s3_force_path_style not found" errors
```

### Tempo Fixed ✅
```bash
kubectl logs -n oculus-01 $(kubectl get pod -n oculus-01 -l app=tempo-distributor -o name | head -1) 2>&1 | grep "no such host"
# Expected: No output (no DNS errors)
```

### Loki Fixed ✅
```bash
kubectl logs -n oculus-01 loki-compactor-0 2>&1 | grep "NoCredentialProviders"
# Expected: No output (no credential errors)
```

---

## 🔄 Rebuild & Restart Workflow

### Standard Workflow
```bash
# 1. Make code changes
cd /Users/northpowered/projects/oculus/operator

# 2. Run linter
poetry run ruff check oculus_operator/

# 3. Rebuild image
docker build -t northpowered/oculus-operator:latest .

# 4. Restart operator
kubectl rollout restart deployment oculus-operator -n oculus-operator

# 5. Wait for operator ready
kubectl wait --for=condition=available --timeout=60s deployment/oculus-operator -n oculus-operator

# 6. Delete old platform
kubectl delete oculusplatform oculus-local -n oculus-01

# 7. Recreate platform
kubectl apply -f /Users/northpowered/projects/oculus/examples/tests/oculus-platform.yaml

# 8. Watch pods
watch -n 2 'kubectl get pods -n oculus-01'
```

### Fast Rebuild (skip linter)
```bash
cd /Users/northpowered/projects/oculus/operator && \
docker build -t northpowered/oculus-operator:latest . && \
kubectl rollout restart deployment oculus-operator -n oculus-operator && \
sleep 10 && \
kubectl delete oculusplatform oculus-local -n oculus-01 && \
kubectl apply -f /Users/northpowered/projects/oculus/examples/tests/oculus-platform.yaml
```

---

## 🐛 Troubleshooting Quick Fixes

### Operator Not Restarting
```bash
kubectl delete pod -n oculus-operator -l app=oculus-operator
```

### Pods Stuck in Pending
```bash
kubectl describe pod -n oculus-01 <pod-name>
# Check Events section for issues
```

### ConfigMap Not Updating
```bash
kubectl delete configmap -n oculus-01 -l app=<component>
kubectl delete oculusplatform oculus-local -n oculus-01
kubectl apply -f /Users/northpowered/projects/oculus/examples/tests/oculus-platform.yaml
```

### Image Pull Issues
```bash
# Verify image exists
docker images | grep oculus-operator

# Manually load image (k3d)
k3d image import northpowered/oculus-operator:latest -c local-01
```

### Check Operator Logs
```bash
kubectl logs -n oculus-operator deployment/oculus-operator --tail=50 -f
```

---

## 📊 Monitoring Dashboard

### Pod Count Summary
```bash
echo "=== Pod Status Summary ==="
echo "Total pods: $(kubectl get pods -n oculus-01 --no-headers | wc -l)"
echo "Running: $(kubectl get pods -n oculus-01 --field-selector=status.phase=Running --no-headers | wc -l)"
echo "Pending: $(kubectl get pods -n oculus-01 --field-selector=status.phase=Pending --no-headers | wc -l)"
echo "Failed: $(kubectl get pods -n oculus-01 --field-selector=status.phase=Failed --no-headers | wc -l)"
echo "CrashLoopBackOff: $(kubectl get pods -n oculus-01 | grep CrashLoopBackOff | wc -l)"
```

### Component Health Matrix
```bash
cat <<'EOF' | bash
#!/bin/bash
echo "Component | Pods | Running | Failed"
echo "----------|------|---------|-------"
for comp in loki mimir tempo consul minio grafana gateway; do
  total=$(kubectl get pods -n oculus-01 | grep -c "^$comp" || echo 0)
  running=$(kubectl get pods -n oculus-01 | grep "^$comp" | grep -c " Running " || echo 0)
  failed=$(kubectl get pods -n oculus-01 | grep "^$comp" | grep -cE "CrashLoopBackOff|Error" || echo 0)
  echo "$comp | $total | $running | $failed"
done
EOF
```

---

## 🔗 Quick Links

### Documentation
- [Main README](README.md) - Full overview
- [Prompt 01](prompts/01_fix_mimir_s3_field.md) - Mimir fix details
- [Prompt 02](prompts/02_fix_tempo_dns.md) - Tempo fix details
- [Prompt 03](prompts/03_fix_loki_credentials.md) - Loki fix details
- [Prompt 04](prompts/04_verify_deployment.md) - Verification guide
- [Checklist](CHECKLIST.md) - Implementation checklist

### External Resources
- [Loki S3 Config Docs](https://grafana.com/docs/loki/latest/configure/storage/)
- [Mimir S3 Config Docs](https://grafana.com/docs/mimir/latest/configure/configure-s3-object-storage/)
- [Tempo S3 Config Docs](https://grafana.com/docs/tempo/latest/configuration/s3/)
- [K8s Service DNS](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/)

---

## 📞 Support

### Common Error Messages

| Error | Component | Fix # | Status |
|-------|-----------|-------|--------|
| `field s3_force_path_style not found` | Mimir | Fix #1 | See prompt 01 |
| `no such host: minio.minio` | Tempo | Fix #2 | See prompt 02 |
| `NoCredentialProviders` | Loki | Fix #3 | See prompt 03 |

### Need Help?
1. Check the detailed prompts in `prompts/` directory
2. Review the full checklist in `CHECKLIST.md`
3. Check operator logs for additional context
4. Verify all prerequisites are met

---

**Last Updated:** 2025-11-11
**Version:** 1.0
**Status:** Ready for implementation

