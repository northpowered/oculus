# Webhook Quick Start - cert-manager with Self-Signed Certificates

## 🎯 Problem You're Solving

Error: `x509: certificate signed by unknown authority` when creating OculusPlatform resources.

## ✅ Solution: Enable cert-manager CA Injection

The operator now supports automatic CA injection from cert-manager for self-signed certificates!

## 🚀 Quick Setup (5 minutes)

### Step 1: Verify cert-manager is installed

```bash
kubectl get pods -n cert-manager

# Expected: 3 pods running (controller, webhook, cainjector)
```

### Step 2: Apply cert-manager resources

```bash
cd /Users/northpowered/projects/oculus

# Create the self-signed Issuer and Certificate
kubectl apply -f helm/oculus-operator/templates/cert-manager.yaml
```

This creates:
- `Issuer/oculus-operator-selfsigned-issuer` - Self-signed certificate issuer
- `Certificate/oculus-operator-webhook-certs` - Webhook TLS certificate

### Step 3: Verify certificate is ready

```bash
kubectl get certificate -n oculus-operator

# Wait for READY = True
# NAME                            READY   SECRET                          AGE
# oculus-operator-webhook-certs   True    oculus-operator-webhook-certs   10s
```

### Step 4: Apply webhook configurations with CA injection

```bash
# Apply the updated webhook configurations
kubectl apply -f helm/oculus-operator/templates/webhook.yaml
```

**What changed**: Added cert-manager annotation for automatic CA injection:
```yaml
annotations:
  cert-manager.io/inject-ca-from: oculus-operator/oculus-operator-webhook-certs
```

### Step 5: Verify CA bundle was injected

Wait ~5-10 seconds for cert-manager's cainjector to populate the CA:

```bash
# Check that caBundle is populated (not empty)
kubectl get validatingwebhookconfiguration oculus-platform-validator.oculus.io \
  -o jsonpath='{.webhooks[0].clientConfig.caBundle}' | wc -c

# Expected: A number > 0 (e.g., 1500)
# If you get 0, wait a few more seconds
```

### Step 6: Restart the operator

```bash
kubectl rollout restart deployment oculus-operator -n oculus-operator

# Wait for ready
kubectl rollout status deployment oculus-operator -n oculus-operator
```

### Step 7: Test!

```bash
# Try to create your OculusPlatform
kubectl apply -f examples/tests/oculus-platform.yaml

# Should succeed without certificate errors! 🎉
```

## 📊 What Was Changed

### File: `helm/oculus-operator/templates/webhook.yaml`

**Before:**
```yaml
metadata:
  name: oculus-platform-validator.oculus.io
  labels:
    app: oculus-operator
webhooks:
```

**After:**
```yaml
metadata:
  name: oculus-platform-validator.oculus.io
  labels:
    app: oculus-operator
  annotations:
    # Enable automatic CA injection from cert-manager
    cert-manager.io/inject-ca-from: oculus-operator/oculus-operator-webhook-certs
webhooks:
```

### File: `helm/oculus-operator/templates/cert-manager.yaml`

**Enhanced with**:
- Duration and renewal settings
- Proper certificate usages
- Better defaults

## 🔍 Troubleshooting

### CA bundle still empty after 30 seconds

```bash
# Check cert-manager cainjector is running
kubectl get pods -n cert-manager -l app.kubernetes.io/component=cainjector

# Check cainjector logs
kubectl logs -n cert-manager -l app.kubernetes.io/component=cainjector --tail=50

# Force update by recreating webhook
kubectl delete validatingwebhookconfiguration oculus-platform-validator.oculus.io tenant-validator.oculus.io
kubectl apply -f helm/oculus-operator/templates/webhook.yaml
```

### Certificate not ready

```bash
# Check certificate status
kubectl describe certificate oculus-operator-webhook-certs -n oculus-operator

# Check cert-manager controller logs
kubectl logs -n cert-manager -l app.kubernetes.io/component=controller --tail=100
```

### Still getting certificate errors

```bash
# Verify secret exists and has all keys
kubectl get secret oculus-operator-webhook-certs -n oculus-operator -o yaml

# Should have: tls.crt, tls.key, ca.crt

# Restart operator
kubectl rollout restart deployment oculus-operator -n oculus-operator
```

## 📚 More Information

See the full documentation: [WEBHOOK_CERTIFICATES.md](WEBHOOK_CERTIFICATES.md)

## ✅ Success Checklist

- [ ] cert-manager installed and running
- [ ] Certificate resource shows READY=True
- [ ] Secret `oculus-operator-webhook-certs` exists with ca.crt
- [ ] Webhook configurations have non-empty caBundle
- [ ] Operator pod is running
- [ ] Can create OculusPlatform without certificate errors

---

**Time to complete**: ~5 minutes  
**Difficulty**: Easy  
**Prerequisites**: cert-manager installed

