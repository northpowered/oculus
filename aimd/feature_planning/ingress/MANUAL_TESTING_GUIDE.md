# Ingress Feature - Manual Testing Guide

This guide provides comprehensive manual testing procedures for the ingress feature.

## Prerequisites

### 1. Kubernetes Cluster

```bash
# Verify cluster access
kubectl cluster-info
kubectl get nodes

# Cluster should be running and accessible
```

### 2. Install NGINX Ingress Controller

```bash
# Install NGINX Ingress Controller
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.8.1/deploy/static/provider/cloud/deploy.yaml

# Wait for it to be ready
kubectl wait --namespace ingress-nginx \
  --for=condition=ready pod \
  --selector=app.kubernetes.io/component=controller \
  --timeout=120s

# Verify installation
kubectl get pods -n ingress-nginx
kubectl get svc -n ingress-nginx
```

### 3. Create Test Namespace

```bash
kubectl create namespace oculus
```

### 4. Create Test TLS Secrets

```bash
# Generate self-signed certificates for testing
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /tmp/tls.key -out /tmp/tls.crt \
  -subj "/CN=*.oculus.test/O=oculus"

# Create secrets for different components
kubectl create secret tls gateway-tls \
  --key /tmp/tls.key \
  --cert /tmp/tls.crt \
  -n oculus

kubectl create secret tls grafana-tls \
  --key /tmp/tls.key \
  --cert /tmp/tls.crt \
  -n oculus

kubectl create secret tls oculus-tls \
  --key /tmp/tls.key \
  --cert /tmp/tls.crt \
  -n oculus

# Verify secrets
kubectl get secrets -n oculus
```

### 5. Deploy MinIO (if not already deployed)

```bash
# For testing, deploy MinIO as S3-compatible storage
kubectl apply -f - <<EOF
apiVersion: v1
kind: Service
metadata:
  name: minio
  namespace: oculus
spec:
  ports:
  - port: 9000
    targetPort: 9000
  selector:
    app: minio
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: minio
  namespace: oculus
spec:
  replicas: 1
  selector:
    matchLabels:
      app: minio
  template:
    metadata:
      labels:
        app: minio
    spec:
      containers:
      - name: minio
        image: minio/minio:latest
        args:
        - server
        - /data
        env:
        - name: MINIO_ROOT_USER
          value: minioadmin
        - name: MINIO_ROOT_PASSWORD
          value: minioadmin
        ports:
        - containerPort: 9000
EOF

# Wait for MinIO to be ready
kubectl wait --for=condition=ready pod -l app=minio -n oculus --timeout=120s
```

## Test Scenarios

### Scenario 1: Gateway Ingress - Root Path

**Objective**: Test Gateway with ingress at root path with TLS

**Test File**: `examples/crd/manual-test-gateway-ingress.yaml`

```bash
# Apply the configuration
kubectl apply -f examples/crd/manual-test-gateway-ingress.yaml

# Verify ingress created
kubectl get ingress -n oculus
kubectl describe ingress oculus-gateway-ingress -n oculus

# Check ingress details
kubectl get ingress oculus-gateway-ingress -n oculus -o yaml

# Get ingress IP/hostname
INGRESS_IP=$(kubectl get ingress oculus-gateway-ingress -n oculus -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
echo "Ingress IP: $INGRESS_IP"

# Add to /etc/hosts for local testing
echo "$INGRESS_IP gateway.oculus.test" | sudo tee -a /etc/hosts

# Test HTTP access (should redirect to HTTPS)
curl -v http://gateway.oculus.test

# Test HTTPS access
curl -kv https://gateway.oculus.test

# Verify TLS configuration
openssl s_client -connect gateway.oculus.test:443 -servername gateway.oculus.test

# Check custom annotations
kubectl get ingress oculus-gateway-ingress -n oculus -o jsonpath='{.metadata.annotations}' | jq

# Cleanup
kubectl delete -f examples/crd/manual-test-gateway-ingress.yaml
sudo sed -i '/gateway.oculus.test/d' /etc/hosts
```

**Expected Results**:
- ✅ Ingress resource created successfully
- ✅ Host set to `gateway.oculus.test`
- ✅ Path set to `/`
- ✅ TLS enabled with correct secret
- ✅ Custom annotations present
- ✅ Service backend correctly configured
- ✅ HTTPS connection successful

---

### Scenario 2: Grafana Ingress - Root Path

**Objective**: Test Grafana with ingress at root path with TLS

**Test File**: `examples/crd/manual-test-grafana-ingress.yaml`

```bash
# Apply the configuration
kubectl apply -f examples/crd/manual-test-grafana-ingress.yaml

# Verify ingress and pods
kubectl get ingress oculus-grafana-ingress -n oculus
kubectl get pods -n oculus -l app.kubernetes.io/name=grafana

# Wait for Grafana pod to be ready
kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=grafana -n oculus --timeout=120s

# Get ingress IP
INGRESS_IP=$(kubectl get ingress oculus-grafana-ingress -n oculus -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
echo "Ingress IP: $INGRESS_IP"

# Add to /etc/hosts
echo "$INGRESS_IP grafana.oculus.test" | sudo tee -a /etc/hosts

# Test HTTPS access
curl -kv https://grafana.oculus.test

# Access Grafana UI in browser
# Navigate to: https://grafana.oculus.test
# Default credentials: admin/admin

# Check Grafana ConfigMap (should not have subpath config)
kubectl get configmap oculus-grafana-config -n oculus -o jsonpath='{.data.grafana\.ini}'

# Verify no [server] section for subpath
kubectl get configmap oculus-grafana-config -n oculus -o jsonpath='{.data.grafana\.ini}' | grep -c "\[server\]" || echo "No server section (expected for root path)"

# Cleanup
kubectl delete -f examples/crd/manual-test-grafana-ingress.yaml
sudo sed -i '/grafana.oculus.test/d' /etc/hosts
```

**Expected Results**:
- ✅ Ingress resource created successfully
- ✅ Grafana pod running
- ✅ TLS enabled
- ✅ Grafana UI accessible at root path
- ✅ No subpath configuration in ConfigMap
- ✅ All assets load correctly

---

### Scenario 3: Grafana Ingress - Subpath Deployment

**Objective**: Test Grafana with subpath `/grafana` including NGINX rewrite rules

**Test File**: `examples/crd/manual-test-grafana-subpath.yaml`

```bash
# Apply the configuration
kubectl apply -f examples/crd/manual-test-grafana-subpath.yaml

# Verify ingress path configuration
kubectl get ingress oculus-grafana-ingress -n oculus -o jsonpath='{.spec.rules[0].http.paths[0].path}'
# Expected: /grafana(/|$)(.*)

# Check NGINX rewrite annotations
kubectl get ingress oculus-grafana-ingress -n oculus -o jsonpath='{.metadata.annotations}' | jq
# Should contain:
# - nginx.ingress.kubernetes.io/rewrite-target: /$2
# - nginx.ingress.kubernetes.io/configuration-snippet

# Check Grafana ConfigMap for subpath configuration
kubectl get configmap oculus-grafana-config -n oculus -o jsonpath='{.data.grafana\.ini}' | grep -A5 "\[server\]"
# Expected output:
# [server]
# root_url = https://oculus.test/grafana
# serve_from_sub_path = true

# Get ingress IP
INGRESS_IP=$(kubectl get ingress oculus-grafana-ingress -n oculus -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
echo "Ingress IP: $INGRESS_IP"

# Add to /etc/hosts
echo "$INGRESS_IP oculus.test" | sudo tee -a /etc/hosts

# Wait for Grafana to be ready
kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=grafana -n oculus --timeout=120s

# Test access at subpath
curl -kv https://oculus.test/grafana/
curl -kv https://oculus.test/grafana/api/health

# Access Grafana UI in browser
# Navigate to: https://oculus.test/grafana/
# Note the trailing slash is important for initial access

# Check in browser:
# 1. UI loads correctly
# 2. All CSS/JS assets load
# 3. API calls use /grafana prefix
# 4. No console errors
# 5. Login works
# 6. Navigation works

# Test without trailing slash (should redirect)
curl -kv https://oculus.test/grafana

# Check pod logs for any errors
kubectl logs -n oculus -l app.kubernetes.io/name=grafana --tail=50

# Cleanup
kubectl delete -f examples/crd/manual-test-grafana-subpath.yaml
sudo sed -i '/oculus.test/d' /etc/hosts
```

**Expected Results**:
- ✅ Ingress created with regex path `/grafana(/|$)(.*)`
- ✅ NGINX rewrite annotations present
- ✅ Grafana ConfigMap has `[server]` section
- ✅ `root_url` set to `https://oculus.test/grafana`
- ✅ `serve_from_sub_path = true` in ConfigMap
- ✅ Grafana accessible at `/grafana/`
- ✅ All assets load correctly
- ✅ No 404 errors in browser
- ✅ API calls work correctly

---

### Scenario 4: Both Ingresses - Shared Hostname

**Objective**: Test Gateway and Grafana sharing same hostname with different paths

**Test File**: `examples/crd/manual-test-shared-hostname.yaml`

```bash
# Apply the configuration
kubectl apply -f examples/crd/manual-test-shared-hostname.yaml

# Verify both ingresses created
kubectl get ingress -n oculus
# Should show:
# - oculus-gateway-ingress
# - oculus-grafana-ingress

# Check Gateway ingress path
kubectl get ingress oculus-gateway-ingress -n oculus -o jsonpath='{.spec.rules[0].http.paths[0].path}'
# Expected: /api

# Check Grafana ingress path
kubectl get ingress oculus-grafana-ingress -n oculus -o jsonpath='{.spec.rules[0].http.paths[0].path}'
# Expected: /grafana(/|$)(.*)

# Verify both use same TLS secret
kubectl get ingress oculus-gateway-ingress -n oculus -o jsonpath='{.spec.tls[0].secretName}'
kubectl get ingress oculus-grafana-ingress -n oculus -o jsonpath='{.spec.tls[0].secretName}'
# Both should output: oculus-tls

# Get ingress IP
INGRESS_IP=$(kubectl get ingress oculus-gateway-ingress -n oculus -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
echo "Ingress IP: $INGRESS_IP"

# Add to /etc/hosts
echo "$INGRESS_IP oculus.test" | sudo tee -a /etc/hosts

# Wait for pods to be ready
kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=gateway -n oculus --timeout=120s
kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=grafana -n oculus --timeout=120s

# Test both endpoints
curl -kv https://oculus.test/api/
curl -kv https://oculus.test/grafana/

# Test in browser:
# 1. Navigate to https://oculus.test/api/ - should reach Gateway
# 2. Navigate to https://oculus.test/grafana/ - should reach Grafana
# 3. Verify both use same TLS certificate
# 4. Check browser certificate details

# Verify TLS certificate covers both paths
openssl s_client -connect oculus.test:443 -servername oculus.test </dev/null 2>/dev/null | openssl x509 -noout -text | grep -A1 "Subject Alternative Name"

# Test path isolation (requests should not interfere)
curl -kv https://oculus.test/api/health
curl -kv https://oculus.test/grafana/api/health

# Check logs for both components
kubectl logs -n oculus -l app.kubernetes.io/name=gateway --tail=20
kubectl logs -n oculus -l app.kubernetes.io/name=grafana --tail=20

# Cleanup
kubectl delete -f examples/crd/manual-test-shared-hostname.yaml
sudo sed -i '/oculus.test/d' /etc/hosts
```

**Expected Results**:
- ✅ Both ingresses created successfully
- ✅ Same hostname on both ingresses
- ✅ Different paths (/api and /grafana)
- ✅ Shared TLS secret used by both
- ✅ Gateway accessible at /api
- ✅ Grafana accessible at /grafana
- ✅ No path conflicts
- ✅ Both services work independently

---

## Validation Checklist

Use this checklist to verify all aspects of the ingress implementation:

### Gateway Ingress
- [ ] Ingress resource created successfully
- [ ] Hostname configured correctly
- [ ] Path configured correctly
- [ ] IngressClassName set correctly
- [ ] TLS section present when enabled
- [ ] TLS secret referenced correctly
- [ ] Custom annotations applied
- [ ] Custom labels applied
- [ ] Backend service reference correct
- [ ] Backend port correct (80)
- [ ] Component label present (`gateway-ingress`)
- [ ] HTTPS connection successful

### Grafana Ingress
- [ ] Ingress resource created successfully
- [ ] Hostname configured correctly
- [ ] Path configured correctly (root or subpath)
- [ ] IngressClassName set correctly
- [ ] TLS section present when enabled
- [ ] TLS secret referenced correctly
- [ ] Custom annotations applied
- [ ] Custom labels applied
- [ ] Backend service reference correct
- [ ] Backend port correct (3000)
- [ ] Component label present (`grafana-ingress`)

### Grafana Subpath Deployment
- [ ] Ingress path is regex pattern `/grafana(/|$)(.*)`
- [ ] NGINX rewrite annotation present
- [ ] NGINX configuration snippet present
- [ ] ConfigMap has `[server]` section
- [ ] `root_url` set correctly with protocol and path
- [ ] `serve_from_sub_path = true` in ConfigMap
- [ ] Grafana UI loads at subpath
- [ ] CSS/JS assets load correctly
- [ ] No 404 errors in browser console
- [ ] API calls work correctly
- [ ] Login functionality works
- [ ] Dashboard navigation works

### Shared Hostname Scenario
- [ ] Both ingresses created
- [ ] Same hostname on both ingresses
- [ ] Different paths configured
- [ ] No path conflicts
- [ ] Both services accessible
- [ ] TLS works for both paths
- [ ] Services don't interfere with each other

## Troubleshooting

### Common Issues and Solutions

#### 1. Ingress Not Created

```bash
# Check operator logs
kubectl logs -n oculus-operator -l app.kubernetes.io/name=oculus-operator

# Check OculusPlatform status
kubectl get oculusplatform -n oculus -o yaml

# Verify ingress config is valid
kubectl get oculusplatform -n oculus -o jsonpath='{.spec.gateway.ingress}'
kubectl get oculusplatform -n oculus -o jsonpath='{.spec.grafana.ingress}'
```

#### 2. Ingress Created But No IP/Hostname

```bash
# Check ingress controller is running
kubectl get pods -n ingress-nginx

# Check ingress events
kubectl describe ingress <name> -n oculus

# Check service endpoints
kubectl get endpoints -n oculus
```

#### 3. TLS Not Working

```bash
# Verify secret exists
kubectl get secret <tls-secret-name> -n oculus

# Check secret contents
kubectl get secret <tls-secret-name> -n oculus -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -text -noout

# Verify ingress TLS configuration
kubectl get ingress <name> -n oculus -o jsonpath='{.spec.tls}'

# Test TLS connection
openssl s_client -connect <host>:443 -servername <host>
```

#### 4. Grafana Subpath Not Working

```bash
# Check ingress path
kubectl get ingress oculus-grafana-ingress -n oculus -o jsonpath='{.spec.rules[0].http.paths[0].path}'

# Check annotations
kubectl get ingress oculus-grafana-ingress -n oculus -o jsonpath='{.metadata.annotations}' | jq

# Check ConfigMap
kubectl get configmap oculus-grafana-config -n oculus -o jsonpath='{.data.grafana\.ini}' | grep -A5 "\[server\]"

# Check Grafana logs
kubectl logs -n oculus -l app.kubernetes.io/name=grafana

# Check NGINX ingress controller logs
kubectl logs -n ingress-nginx -l app.kubernetes.io/component=controller --tail=100 | grep grafana
```

#### 5. 404 or 502 Errors

```bash
# Verify service exists and has endpoints
kubectl get svc -n oculus
kubectl get endpoints -n oculus

# Check if pods are running
kubectl get pods -n oculus

# Verify service selector matches pod labels
kubectl get svc <service-name> -n oculus -o jsonpath='{.spec.selector}'
kubectl get pods -n oculus --show-labels

# Check ingress backend
kubectl get ingress <name> -n oculus -o jsonpath='{.spec.rules[0].http.paths[0].backend}'
```

#### 6. Path Conflicts (Shared Hostname)

```bash
# List all ingresses for the host
kubectl get ingress -n oculus -o json | jq '.items[] | select(.spec.rules[0].host=="<hostname>") | {name: .metadata.name, path: .spec.rules[0].http.paths[0].path}'

# Verify paths don't overlap
# Gateway: /api
# Grafana: /grafana(/|$)(.*)
# These should not conflict

# Check path matching order in NGINX
kubectl logs -n ingress-nginx -l app.kubernetes.io/component=controller | grep -i "path\|route"
```

### Debug Commands

```bash
# Get all ingress resources
kubectl get ingress -A

# Describe ingress
kubectl describe ingress <name> -n oculus

# Get ingress YAML
kubectl get ingress <name> -n oculus -o yaml

# Check ingress controller logs
kubectl logs -n ingress-nginx -l app.kubernetes.io/component=controller --tail=100

# Check operator logs
kubectl logs -n oculus-operator -l app.kubernetes.io/name=oculus-operator --tail=100

# Port-forward to test service directly (bypass ingress)
kubectl port-forward -n oculus svc/oculus-grafana 3000:3000
# Then test: curl http://localhost:3000

# Test DNS resolution
nslookup <hostname>
dig <hostname>

# Check endpoints
kubectl get endpoints -n oculus

# Check services
kubectl get svc -n oculus

# Exec into NGINX controller for debugging
kubectl exec -it -n ingress-nginx <nginx-controller-pod> -- /bin/bash
# Inside pod: cat /etc/nginx/nginx.conf | grep -A20 "oculus"
```

## Test Results Template

Use this template to document your test results:

```markdown
## Manual Test Results

**Tester**: [Your Name]
**Date**: [Date]
**Cluster**: [Cluster Name/Type]
**Ingress Controller**: [NGINX/Traefik] Version [X.Y.Z]

### Scenario 1: Gateway Ingress - Root Path
- [ ] PASS / [ ] FAIL
- Notes: 

### Scenario 2: Grafana Ingress - Root Path
- [ ] PASS / [ ] FAIL
- Notes:

### Scenario 3: Grafana Ingress - Subpath
- [ ] PASS / [ ] FAIL
- Notes:

### Scenario 4: Both Ingresses - Shared Hostname
- [ ] PASS / [ ] FAIL
- Notes:

### Issues Found
1. [Issue description]
2. [Issue description]

### Recommendations
1. [Recommendation]
2. [Recommendation]
```

## Next Steps

After completing manual testing:
1. Document all test results
2. Report any bugs found
3. Create GitHub issues for problems
4. Update documentation with findings
5. Proceed to final documentation phase

