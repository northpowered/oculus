# Webhook Certificate Management

## Overview

The Oculus operator uses admission webhooks for validating OculusPlatform and Tenant resources. These webhooks require TLS certificates to secure communication between the Kubernetes API server and the operator.

## Certificate Options

You have three options for managing webhook certificates:

1. **cert-manager with self-signed certificates** (Recommended for development/testing)
2. **cert-manager with a real CA** (Recommended for production)
3. **Manual certificate generation** (For environments without cert-manager)

---

## Option 1: cert-manager with Self-Signed Certificates ✅

This is the **easiest and recommended approach** for development and testing environments.

### Prerequisites

1. **Install cert-manager**:
```bash
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml

# Wait for cert-manager to be ready
kubectl wait --for=condition=ready pod -l app.kubernetes.io/instance=cert-manager -n cert-manager --timeout=300s
```

2. **Verify cert-manager is running**:
```bash
kubectl get pods -n cert-manager
```

### Setup Steps

#### 1. Apply the cert-manager resources

The operator includes pre-configured cert-manager resources:

```bash
# Deploy the Issuer and Certificate
kubectl apply -f helm/oculus-operator/templates/cert-manager.yaml
```

This creates:
- **Issuer**: `oculus-operator-selfsigned-issuer` (self-signed issuer)
- **Certificate**: `oculus-operator-webhook-certs` (webhook TLS certificate)

#### 2. Verify the certificate is ready

```bash
# Check certificate status
kubectl get certificate -n oculus-operator

# Expected output:
# NAME                            READY   SECRET                          AGE
# oculus-operator-webhook-certs   True    oculus-operator-webhook-certs   10s

# Check the secret was created
kubectl get secret oculus-operator-webhook-certs -n oculus-operator
```

#### 3. Apply the webhook configurations with CA injection

The webhook configurations now include the cert-manager annotation:

```bash
kubectl apply -f helm/oculus-operator/templates/webhook.yaml
```

The key annotation that enables automatic CA injection:
```yaml
annotations:
  cert-manager.io/inject-ca-from: oculus-operator/oculus-operator-webhook-certs
```

#### 4. Verify CA bundle was injected

Wait a few seconds for cert-manager's cainjector to populate the CA bundle:

```bash
# Check that caBundle is no longer empty
kubectl get validatingwebhookconfiguration oculus-platform-validator.oculus.io -o yaml | grep caBundle

# Expected: A long base64-encoded string (not empty)
# caBundle: LS0tLS1CRUdJTiBDRVJUSUZJQ0FURS0tLS0t...
```

#### 5. Deploy/Restart the operator

```bash
# If operator is already running, restart it
kubectl rollout restart deployment oculus-operator -n oculus-operator

# Wait for it to be ready
kubectl rollout status deployment oculus-operator -n oculus-operator
```

#### 6. Test webhook validation

```bash
# Try to create an OculusPlatform
kubectl apply -f examples/tests/oculus-platform.yaml

# Should succeed without certificate errors
```

### How It Works

```
┌─────────────────────────────────────────────────────────────┐
│                    cert-manager Flow                         │
└─────────────────────────────────────────────────────────────┘

1. Issuer (selfSigned)
        ↓
2. Certificate Resource
        ↓
3. cert-manager generates:
   - tls.crt (server certificate)
   - tls.key (private key)
   - ca.crt (CA certificate)
        ↓
4. Secret created: oculus-operator-webhook-certs
        ↓
5. cert-manager cainjector watches ValidatingWebhookConfiguration
        ↓
6. cainjector reads annotation:
   cert-manager.io/inject-ca-from: oculus-operator/oculus-operator-webhook-certs
        ↓
7. cainjector extracts ca.crt from Secret
        ↓
8. cainjector injects ca.crt into webhook's caBundle field
        ↓
9. Kubernetes API server trusts the webhook! ✅
```

### Troubleshooting

#### CA bundle not populated

**Symptom**: `caBundle` is still empty after applying webhook configuration

**Solutions**:

1. Check cert-manager cainjector is running:
```bash
kubectl get pods -n cert-manager -l app.kubernetes.io/component=cainjector
```

2. Check cainjector logs:
```bash
kubectl logs -n cert-manager -l app.kubernetes.io/component=cainjector --tail=50
```

3. Verify annotation is correct:
```bash
kubectl get validatingwebhookconfiguration oculus-platform-validator.oculus.io -o yaml | grep inject-ca-from
```

4. Force reconciliation:
```bash
# Delete and recreate the webhook configuration
kubectl delete validatingwebhookconfiguration oculus-platform-validator.oculus.io tenant-validator.oculus.io
kubectl apply -f helm/oculus-operator/templates/webhook.yaml
```

#### Certificate not ready

**Symptom**: `kubectl get certificate` shows `READY=False`

**Solutions**:

1. Check certificate status:
```bash
kubectl describe certificate oculus-operator-webhook-certs -n oculus-operator
```

2. Check cert-manager logs:
```bash
kubectl logs -n cert-manager -l app.kubernetes.io/component=controller --tail=100
```

3. Verify the Issuer exists:
```bash
kubectl get issuer -n oculus-operator
```

#### Webhook still failing after setup

**Symptom**: Still getting "certificate signed by unknown authority"

**Solutions**:

1. Verify secret contains all required keys:
```bash
kubectl get secret oculus-operator-webhook-certs -n oculus-operator -o yaml
# Should contain: tls.crt, tls.key, ca.crt
```

2. Restart the operator:
```bash
kubectl rollout restart deployment oculus-operator -n oculus-operator
```

3. Check operator logs:
```bash
kubectl logs -n oculus-operator -l app=oculus-operator --tail=50
```

---

## Option 2: cert-manager with Real CA (Production)

For production environments, use a trusted CA like Let's Encrypt.

### Prerequisites

- cert-manager installed
- ClusterIssuer configured (Let's Encrypt, internal CA, etc.)

### Setup

1. **Update the Certificate to use your ClusterIssuer**:

Edit `helm/oculus-operator/templates/cert-manager.yaml`:

```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: oculus-operator-webhook-certs
  namespace: oculus-operator
spec:
  secretName: oculus-operator-webhook-certs
  duration: 8760h # 1 year
  renewBefore: 720h # 30 days
  issuerRef:
    name: letsencrypt-prod  # Your ClusterIssuer name
    kind: ClusterIssuer      # Changed from Issuer to ClusterIssuer
  dnsNames:
    - oculus-operator-webhook.oculus-operator.svc.cluster.local
  usages:
    - digital signature
    - key encipherment
    - server auth
```

2. **Apply and follow same steps as Option 1**

---

## Option 3: Manual Certificate Generation

For environments without cert-manager, generate certificates manually.

### Generate Certificates

Use the provided script:

```bash
cd operator
bash scripts/generate-webhook-certs.sh
```

This script:
1. Generates CA certificate
2. Generates webhook TLS certificate
3. Creates Kubernetes secret
4. **Automatically patches webhook configurations with CA bundle**

### Manual Steps (if script doesn't work)

```bash
# 1. Generate CA
openssl genrsa -out ca.key 2048
openssl req -new -x509 -days 365 -key ca.key -out ca.crt -subj "/CN=oculus-operator-ca"

# 2. Generate server certificate
openssl genrsa -out tls.key 2048
openssl req -new -key tls.key -out tls.csr \
  -subj "/CN=oculus-operator-webhook.oculus-operator.svc" \
  -addext "subjectAltName=DNS:oculus-operator-webhook,DNS:oculus-operator-webhook.oculus-operator,DNS:oculus-operator-webhook.oculus-operator.svc,DNS:oculus-operator-webhook.oculus-operator.svc.cluster.local"

openssl x509 -req -days 365 -in tls.csr -CA ca.crt -CAkey ca.key \
  -CAcreateserial -out tls.crt -extensions v3_req \
  -extfile <(echo "[v3_req]"; echo "subjectAltName=DNS:oculus-operator-webhook,DNS:oculus-operator-webhook.oculus-operator,DNS:oculus-operator-webhook.oculus-operator.svc,DNS:oculus-operator-webhook.oculus-operator.svc.cluster.local")

# 3. Create secret
kubectl create secret tls oculus-operator-webhook-certs \
  --cert=tls.crt --key=tls.key -n oculus-operator

# 4. Add CA to secret
kubectl patch secret oculus-operator-webhook-certs -n oculus-operator \
  --type='json' \
  -p="[{\"op\": \"add\", \"path\": \"/data/ca.crt\", \"value\": \"$(cat ca.crt | base64 | tr -d '\n')\"}]"

# 5. Patch webhook configurations
CA_BUNDLE=$(cat ca.crt | base64 | tr -d '\n')

kubectl patch validatingwebhookconfiguration oculus-platform-validator.oculus.io \
  --type='json' \
  -p="[{\"op\": \"replace\", \"path\": \"/webhooks/0/clientConfig/caBundle\", \"value\": \"${CA_BUNDLE}\"}]"

kubectl patch validatingwebhookconfiguration tenant-validator.oculus.io \
  --type='json' \
  -p="[{\"op\": \"replace\", \"path\": \"/webhooks/0/clientConfig/caBundle\", \"value\": \"${CA_BUNDLE}\"}]"
```

---

## Comparison Table

| Method | Pros | Cons | Use Case |
|--------|------|------|----------|
| **cert-manager self-signed** | ✅ Easy setup<br>✅ Auto-renewal<br>✅ Auto CA injection | ⚠️ Not trusted outside cluster | Development/Testing |
| **cert-manager + real CA** | ✅ Trusted certificates<br>✅ Auto-renewal<br>✅ Auto CA injection | ⚠️ Requires CA setup | Production |
| **Manual generation** | ✅ No dependencies<br>✅ Full control | ❌ Manual renewal<br>❌ Manual CA updates | Air-gapped/restricted |

---

## Quick Reference

### Check Certificate Status
```bash
# cert-manager Certificate
kubectl get certificate -n oculus-operator

# Kubernetes Secret
kubectl get secret oculus-operator-webhook-certs -n oculus-operator

# Webhook CA bundle
kubectl get validatingwebhookconfiguration oculus-platform-validator.oculus.io \
  -o jsonpath='{.webhooks[0].clientConfig.caBundle}' | base64 -d | openssl x509 -noout -text
```

### Force CA Injection Update
```bash
# Trigger cert-manager cainjector
kubectl annotate validatingwebhookconfiguration oculus-platform-validator.oculus.io \
  cert-manager.io/inject-ca-from-

kubectl annotate validatingwebhookconfiguration oculus-platform-validator.oculus.io \
  cert-manager.io/inject-ca-from=oculus-operator/oculus-operator-webhook-certs
```

### Restart Operator
```bash
kubectl rollout restart deployment oculus-operator -n oculus-operator
kubectl rollout status deployment oculus-operator -n oculus-operator
```

---

## See Also

- [cert-manager Documentation](https://cert-manager.io/docs/)
- [Kubernetes Admission Webhooks](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/)
- [Operator Deployment Guide](../DEPLOYMENT_PLAN.md)

