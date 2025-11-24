# Oculus Operator Deployment Plan

This document provides a comprehensive step-by-step guide for deploying the Oculus operator and managing Oculus platform clusters in Kubernetes.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Deploy Operator CRDs](#deploy-operator-crds)
3. [Deploy Operator](#deploy-operator)
4. [Check Operator Status](#check-operator-status)
5. [Deploy Oculus Cluster with Operator](#deploy-oculus-cluster-with-operator)
6. [Check and Troubleshoot Oculus Cluster Deployment](#check-and-troubleshoot-oculus-cluster-deployment)
7. [Common Issues and Solutions](#common-issues-and-solutions)

## Prerequisites

### Kubernetes Cluster Requirements

- **Kubernetes version**: 1.24 or higher
- **kubectl**: Configured and authenticated to your cluster
- **Cluster resources**: 
  - At least 8 CPU cores available
  - At least 32GB RAM available
  - StorageClass configured for persistent volumes (if using StatefulSets)

### External Requirements

- **S3-Compatible Object Storage** (Required for production):
  - AWS S3, Google Cloud Storage, Azure Blob Storage, or MinIO
  - Access credentials (access key ID and secret access key)
  - Bucket names for each component (Mimir, Loki, Tempo)

### Optional Requirements

- **cert-manager**: For automatic webhook certificate management (recommended for production)
- **Prometheus Operator**: For ServiceMonitor support (optional)

## Deploy Operator CRDs

Custom Resource Definitions (CRDs) define the custom resources that the operator manages. These must be deployed before the operator.

### Step 1: Verify Cluster Access

```bash
# Verify kubectl is configured correctly
kubectl cluster-info

# Verify you have cluster admin permissions
kubectl auth can-i '*' '*' --all-namespaces
```

### Step 2: Deploy CRDs

```bash
# Deploy CRDs
kubectl apply -f operator/k8s/crd.yaml

# Verify CRDs are installed
kubectl get crd | grep oculus.io
```

**Expected Output:**
```
oculusplatforms.oculus.io   2024-01-15T10:00:00Z
tenants.oculus.io           2024-01-15T10:00:00Z
```

### Step 3: Verify CRD Installation

```bash
# Check CRD details
kubectl describe crd oculusplatforms.oculus.io
kubectl describe crd tenants.oculus.io

# Verify CRD schema
kubectl get crd oculusplatforms.oculus.io -o yaml | grep -A 5 "openAPIV3Schema"
```

**Troubleshooting CRD Installation:**

If CRDs fail to install:

```bash
# Check for validation errors
kubectl get crd oculusplatforms.oculus.io -o yaml | grep -i error

# Check API server logs (if you have access)
kubectl logs -n kube-system -l component=kube-apiserver | grep oculus

# Verify CRD file is valid YAML
kubectl apply --dry-run=client -f operator/k8s/crd.yaml
```

## Deploy Operator

The operator manages Oculus platform deployments and tenants. It must be deployed after CRDs are installed.

### Step 1: Prepare Webhook Certificates

The operator uses validating admission webhooks that require TLS certificates.

#### Option A: Using cert-manager (Recommended for Production)

```bash
# Install cert-manager (if not already installed)
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml

# Wait for cert-manager to be ready
kubectl wait --for=condition=ready pod -l app.kubernetes.io/instance=cert-manager -n cert-manager --timeout=300s

# Deploy cert-manager resources for operator
kubectl apply -f operator/k8s/cert-manager.yaml

# Verify Certificate is issued
kubectl get certificate -n oculus-operator
kubectl get secret -n oculus-operator oculus-operator-webhook-certs
```

#### Option B: Self-Signed Certificates (For Development/Testing)

```bash
# Generate self-signed certificates
cd operator
chmod +x scripts/generate-webhook-certs.sh
./scripts/generate-webhook-certs.sh

# Verify certificates were created
kubectl get secret -n oculus-operator oculus-operator-webhook-certs
```

### Step 2: Build Operator Image (Optional)

If you're using a custom operator image or building from source:

```bash
# Build operator Docker image
cd operator
docker build -t oculus-operator:latest .

# Tag for your registry (if pushing)
docker tag oculus-operator:latest <your-registry>/oculus-operator:latest

# Push to registry (if needed)
docker push <your-registry>/oculus-operator:latest
```

**Note**: If using a pre-built image, skip this step and ensure the image reference in `operator/k8s/deployment.yaml` is correct.

### Step 3: Deploy Operator

```bash
# Deploy operator using kustomize
kubectl apply -k operator/k8s/

# Or deploy individual resources
kubectl apply -f operator/k8s/namespace.yaml
kubectl apply -f operator/k8s/rbac.yaml
kubectl apply -f operator/k8s/service.yaml
kubectl apply -f operator/k8s/deployment.yaml
kubectl apply -f operator/k8s/webhook.yaml
```

### Step 4: Verify Operator Deployment

```bash
# Check operator namespace
kubectl get namespace oculus-operator

# Check operator pod status
kubectl get pods -n oculus-operator

# Wait for operator to be ready
kubectl wait --for=condition=ready pod -l app=oculus-operator -n oculus-operator --timeout=300s
```

**Expected Output:**
```
NAME                                READY   STATUS    RESTARTS   AGE
oculus-operator-xxxxxxxxxx-xxxxx   1/1     Running   0          30s
```

## Check Operator Status

After deploying the operator, verify it's functioning correctly.

### Step 1: Check Operator Pod Status

```bash
# Check pod status
kubectl get pods -n oculus-operator

# Check pod details
kubectl describe pod -n oculus-operator -l app=oculus-operator

# Check pod logs
kubectl logs -n oculus-operator -l app=oculus-operator --tail=100

# Follow logs in real-time
kubectl logs -n oculus-operator -l app=oculus-operator -f
```

**Expected Log Output:**
```
INFO - Starting Oculus Operator
INFO - CRDs loaded successfully
INFO - Webhook server started on port 9443
INFO - Operator ready
```

### Step 2: Check CRDs

```bash
# Verify CRDs are available
kubectl get crd | grep oculus.io

# Test CRD API
kubectl api-resources | grep oculus
```

### Step 3: Check Webhook Configuration

```bash
# Check validating webhook configurations
kubectl get validatingwebhookconfiguration | grep oculus

# Verify webhook details
kubectl get validatingwebhookconfiguration oculus-platform-validator.oculus.io -o yaml
kubectl get validatingwebhookconfiguration tenant-validator.oculus.io -o yaml

# Check webhook service
kubectl get svc -n oculus-operator oculus-operator-webhook

# Test webhook connectivity (from within cluster)
kubectl run -it --rm webhook-test --image=curlimages/curl --restart=Never -- \
  curl -k https://oculus-operator-webhook.oculus-operator.svc:443/validate-oculusplatforms
```

### Step 4: Check RBAC Permissions

```bash
# Check ClusterRole
kubectl get clusterrole oculus-operator

# Check ClusterRoleBinding
kubectl get clusterrolebinding oculus-operator

# Verify permissions
kubectl auth can-i create deployments --as=system:serviceaccount:oculus-operator:oculus-operator --all-namespaces
kubectl auth can-i create statefulsets --as=system:serviceaccount:oculus-operator:oculus-operator --all-namespaces
```

### Step 5: Check Operator Metrics (Optional)

```bash
# Port-forward to metrics endpoint
kubectl port-forward -n oculus-operator deployment/oculus-operator 9090:9090 &

# Query metrics
curl http://localhost:9090/metrics

# Check specific metrics
curl http://localhost:9090/metrics | grep oculus_operator

# Stop port-forward
pkill -f "port-forward.*oculus-operator"
```

### Step 6: Test Operator Functionality

```bash
# Test webhook validation with invalid resource
kubectl apply -f - <<EOF
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-validation
spec:
  namespace: oculus
  storage:
    s3:
      endpoint: "s3.amazonaws.com"
      # Missing bucketName - should be rejected
EOF

# Expected: Validation error, resource not created
```

## Deploy Oculus Cluster with Operator

Once the operator is running, you can deploy Oculus platform clusters using the `OculusPlatform` CRD.

### Step 1: Prepare S3 Storage Configuration

Before deploying, ensure you have S3 storage configured:

#### For Production (External S3)

```bash
# Set your S3 credentials
export S3_ENDPOINT="s3.amazonaws.com"
export S3_REGION="us-east-1"
export S3_ACCESS_KEY_ID="your-access-key-id"
export S3_SECRET_ACCESS_KEY="your-secret-access-key"
export S3_BUCKET_NAME="oculus-data"
```

#### For Testing (MinIO)

If using MinIO for local testing, deploy MinIO first:

```bash
# Deploy MinIO
kubectl apply -k k8s/minio/

# Wait for MinIO to be ready
kubectl wait --for=condition=ready pod -l app=minio -n minio --timeout=300s

# Get MinIO credentials
kubectl get secret -n minio minio-secret -o jsonpath='{.data.root-user}' | base64 -d
kubectl get secret -n minio minio-secret -o jsonpath='{.data.root-password}' | base64 -d
```

### Step 2: Create OculusPlatform Resource

Create an `OculusPlatform` CRD resource:

```bash
# Using example file
kubectl apply -f examples/crd/oculus-platform.yaml

# Or create custom configuration
cat <<EOF | kubectl apply -f -
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-prod
  namespace: default
spec:
  namespace: oculus
  useDynamicGeneration: true
  multitenancy:
    enabled: true
    tenantHeader: X-Scope-OrgID
    defaultTenant: default
    authEnabled: true
  storage:
    backend: s3
    s3:
      endpoint: ${S3_ENDPOINT}
      region: ${S3_REGION}
      bucketName: ${S3_BUCKET_NAME}
      accessKeyId: ${S3_ACCESS_KEY_ID}
      secretAccessKey: ${S3_SECRET_ACCESS_KEY}
      forcePathStyle: false
  mimir:
    enabled: true
    replicas: 3
    version: "2.15.0"
    resources:
      requests:
        cpu: "200m"
        memory: "512Mi"
      limits:
        cpu: "1000m"
        memory: "2Gi"
  loki:
    enabled: true
    replicas: 3
    version: "2.9.0"
  tempo:
    enabled: true
    replicas: 3
    version: "2.3.0"
  grafana:
    enabled: true
    replicas: 2
    version: "10.2.0"
  consul:
    enabled: true
    replicas: 3
    version: "1.18.0"
EOF
```

### Step 3: Verify OculusPlatform Resource

```bash
# Check OculusPlatform resource
kubectl get oculusplatform

# Get detailed status
kubectl get oculusplatform oculus-prod -o yaml

# Watch status changes
kubectl get oculusplatform oculus-prod -w

# Check events
kubectl describe oculusplatform oculus-prod
```

**Expected Status Phases:**
- `Pending`: Initial state, resources being created
- `Deploying`: Components are being deployed
- `PartiallyReady`: Some components are ready
- `Ready`: All components are ready

### Step 4: Monitor Deployment Progress

```bash
# Watch operator logs
kubectl logs -n oculus-operator -l app=oculus-operator -f

# Check namespace creation
kubectl get namespace oculus

# Check resources being created
kubectl get all -n oculus

# Check component status
kubectl get oculusplatform oculus-prod -o jsonpath='{.status.components}' | jq
```

### Step 5: Wait for Deployment Completion

```bash
# Wait for all components to be ready
kubectl wait --for=condition=Ready oculusplatform/oculus-prod --timeout=600s

# Or check status manually
while true; do
  STATUS=$(kubectl get oculusplatform oculus-prod -o jsonpath='{.status.phase}')
  echo "Current status: $STATUS"
  if [ "$STATUS" == "Ready" ]; then
    echo "Deployment complete!"
    break
  fi
  sleep 10
done
```

## Check and Troubleshoot Oculus Cluster Deployment

After deploying an Oculus cluster, verify all components are functioning correctly.

### Step 1: Check Overall Cluster Status

```bash
# Check OculusPlatform status
kubectl get oculusplatform -o wide

# Get detailed status
kubectl get oculusplatform <name> -o yaml | grep -A 20 "status:"

# Check component status
kubectl get oculusplatform <name> -o jsonpath='{.status.components}' | jq
```

**Expected Component Statuses:**
- `Ready`: All replicas are ready
- `PartiallyReady`: Some replicas are ready
- `NotReady`: No replicas are ready
- `NotDeployed`: Component not deployed

### Step 2: Check Namespace and Resources

```bash
# Check namespace exists
kubectl get namespace oculus

# Check all resources in namespace
kubectl get all -n oculus

# Check specific resource types
kubectl get deployments -n oculus
kubectl get statefulsets -n oculus
kubectl get services -n oculus
kubectl get configmaps -n oculus
kubectl get secrets -n oculus
kubectl get pods -n oculus
```

### Step 3: Check Component Pods

```bash
# Check all pods
kubectl get pods -n oculus -o wide

# Check pod status by component
kubectl get pods -n oculus -l app=mimir
kubectl get pods -n oculus -l app=loki
kubectl get pods -n oculus -l app=tempo
kubectl get pods -n oculus -l app=grafana
kubectl get pods -n oculus -l app=consul

# Check pod readiness
kubectl get pods -n oculus -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.status.phase}{"\t"}{.status.containerStatuses[0].ready}{"\n"}{end}'
```

**Expected Pod States:**
- `Running`: Pod is running
- `Pending`: Pod is being scheduled
- `CrashLoopBackOff`: Pod is crashing
- `Error`: Pod encountered an error

### Step 4: Check Component Health

#### Check Mimir

```bash
# Port-forward Mimir service
kubectl port-forward -n oculus svc/mimir-querier 8080:8080 &

# Check readiness
curl http://localhost:8080/ready

# Check health
curl http://localhost:8080/healthy

# Check metrics
curl http://localhost:8080/metrics | head -20

# Stop port-forward
pkill -f "port-forward.*mimir"
```

#### Check Loki

```bash
# Port-forward Loki service
kubectl port-forward -n oculus svc/loki-querier 3100:3100 &

# Check readiness
curl http://localhost:3100/ready

# Check health
curl http://localhost:3100/healthy

# Stop port-forward
pkill -f "port-forward.*loki"
```

#### Check Tempo

```bash
# Port-forward Tempo service
kubectl port-forward -n oculus svc/tempo-querier 3200:3200 &

# Check readiness
curl http://localhost:3200/ready

# Check health
curl http://localhost:3200/healthy

# Stop port-forward
pkill -f "port-forward.*tempo"
```

#### Check Grafana

```bash
# Port-forward Grafana service
kubectl port-forward -n oculus svc/grafana 3000:3000 &

# Check readiness
curl http://localhost:3000/api/health

# Open in browser
# http://localhost:3000
# Default credentials: admin/admin

# Stop port-forward
pkill -f "port-forward.*grafana"
```

### Step 5: Check Logs

```bash
# Check operator logs
kubectl logs -n oculus-operator -l app=oculus-operator --tail=100

# Check component logs
kubectl logs -n oculus -l app=mimir --tail=50
kubectl logs -n oculus -l app=loki --tail=50
kubectl logs -n oculus -l app=tempo --tail=50
kubectl logs -n oculus -l app=grafana --tail=50

# Check specific pod logs
kubectl logs -n oculus <pod-name>

# Follow logs in real-time
kubectl logs -n oculus -l app=mimir -f
```

### Step 6: Check Events

```bash
# Check namespace events
kubectl get events -n oculus --sort-by='.lastTimestamp'

# Check recent events
kubectl get events -n oculus --sort-by='.lastTimestamp' | tail -20

# Check events for specific resource
kubectl describe pod -n oculus <pod-name> | grep -A 10 "Events:"
```

### Step 7: Check Resource Usage

```bash
# Check resource usage (if metrics-server is installed)
kubectl top pods -n oculus

# Check resource requests/limits
kubectl describe pod -n oculus <pod-name> | grep -A 5 "Limits\|Requests"

# Check node resources
kubectl top nodes
```

### Step 8: Check Storage Configuration

```bash
# Check S3 secrets
kubectl get secret -n oculus | grep -E "mimir|loki|tempo"

# Verify secret content (base64 encoded)
kubectl get secret -n oculus mimir-secret -o yaml

# Check ConfigMaps
kubectl get configmap -n oculus

# Check ConfigMap content
kubectl get configmap -n oculus mimir-distributor-config -o yaml
```

## Common Issues and Solutions

### Issue 1: Operator Not Starting

**Symptoms:**
- Operator pod in `CrashLoopBackOff` or `Error` state
- No operator logs

**Diagnosis:**
```bash
# Check pod status
kubectl describe pod -n oculus-operator -l app=oculus-operator

# Check logs
kubectl logs -n oculus-operator -l app=oculus-operator --previous

# Check events
kubectl get events -n oculus-operator --sort-by='.lastTimestamp'
```

**Solutions:**
1. **CRDs not installed**: Install CRDs first
   ```bash
   kubectl apply -f operator/k8s/crd.yaml
   ```

2. **RBAC permissions**: Check ClusterRole and ClusterRoleBinding
   ```bash
   kubectl get clusterrole oculus-operator
   kubectl get clusterrolebinding oculus-operator
   ```

3. **Image pull errors**: Check image reference and registry access
   ```bash
   kubectl describe pod -n oculus-operator -l app=oculus-operator | grep -i image
   ```

4. **Webhook certificate issues**: Regenerate certificates
   ```bash
   cd operator
   ./scripts/generate-webhook-certs.sh
   ```

### Issue 2: Webhook Validation Failing

**Symptoms:**
- Resources rejected with validation errors
- Webhook connection errors

**Diagnosis:**
```bash
# Check webhook configuration
kubectl get validatingwebhookconfiguration | grep oculus

# Check webhook service
kubectl get svc -n oculus-operator oculus-operator-webhook

# Check webhook endpoints
kubectl get validatingwebhookconfiguration oculus-platform-validator.oculus.io -o yaml | grep -A 5 "clientConfig"
```

**Solutions:**
1. **Certificate expired or invalid**: Regenerate certificates
   ```bash
   cd operator
   ./scripts/generate-webhook-certs.sh
   kubectl rollout restart deployment/oculus-operator -n oculus-operator
   ```

2. **Service not accessible**: Check service and endpoints
   ```bash
   kubectl get endpoints -n oculus-operator oculus-operator-webhook
   ```

3. **Network policies blocking**: Check NetworkPolicy resources

### Issue 3: OculusPlatform Stuck in Pending/Deploying

**Symptoms:**
- Status phase not progressing
- Components not being created

**Diagnosis:**
```bash
# Check OculusPlatform status
kubectl get oculusplatform <name> -o yaml | grep -A 10 "status:"

# Check operator logs
kubectl logs -n oculus-operator -l app=oculus-operator | grep -i error

# Check events
kubectl describe oculusplatform <name>
```

**Solutions:**
1. **Invalid spec**: Check validation errors
   ```bash
   kubectl get oculusplatform <name> -o yaml | grep -i error
   ```

2. **Missing required fields**: Verify spec has all required fields
   ```bash
   kubectl get oculusplatform <name> -o yaml | grep -A 5 "storage:"
   ```

3. **Operator not processing**: Check operator logs for errors
   ```bash
   kubectl logs -n oculus-operator -l app=oculus-operator | tail -50
   ```

### Issue 4: Components Not Starting

**Symptoms:**
- Pods in `Pending`, `CrashLoopBackOff`, or `Error` state
- Components not ready

**Diagnosis:**
```bash
# Check pod status
kubectl get pods -n oculus

# Check pod details
kubectl describe pod -n oculus <pod-name>

# Check pod logs
kubectl logs -n oculus <pod-name>

# Check events
kubectl get events -n oculus --sort-by='.lastTimestamp' | grep <pod-name>
```

**Solutions:**
1. **Image pull errors**: Check image references and registry access
   ```bash
   kubectl describe pod -n oculus <pod-name> | grep -i image
   ```

2. **Resource constraints**: Check node resources and adjust resource requests/limits
   ```bash
   kubectl top nodes
   kubectl describe node <node-name>
   ```

3. **ConfigMap/Secret issues**: Verify ConfigMaps and Secrets exist
   ```bash
   kubectl get configmap -n oculus
   kubectl get secret -n oculus
   ```

4. **Storage issues**: Check S3 connectivity and credentials
   ```bash
   kubectl get secret -n oculus mimir-secret -o yaml
   ```

### Issue 5: S3 Connection Failures

**Symptoms:**
- Components failing to connect to S3
- Storage-related errors in logs

**Diagnosis:**
```bash
# Check S3 secrets
kubectl get secret -n oculus | grep -E "mimir|loki|tempo"

# Test S3 connectivity from pod
kubectl run -it --rm s3test --image=minio/mc --restart=Never -n oculus -- \
  mc alias set test http://<s3-endpoint>:9000 <access-key> <secret-key> && \
  mc ls test/
```

**Solutions:**
1. **Invalid credentials**: Update secrets with correct credentials
   ```bash
   kubectl create secret generic mimir-secret -n oculus \
     --from-literal=S3_ACCESS_KEY_ID=<access-key> \
     --from-literal=S3_SECRET_ACCESS_KEY=<secret-key> \
     --dry-run=client -o yaml | kubectl apply -f -
   ```

2. **Network connectivity**: Check network policies and firewall rules
   ```bash
   kubectl get networkpolicies -n oculus
   ```

3. **Endpoint configuration**: Verify S3 endpoint is correct
   ```bash
   kubectl get oculusplatform <name> -o yaml | grep endpoint
   ```

### Issue 6: Status Not Updating

**Symptoms:**
- OculusPlatform status not reflecting actual state
- Component status not updating

**Diagnosis:**
```bash
# Check operator logs for reconciliation
kubectl logs -n oculus-operator -l app=oculus-operator | grep -i reconcile

# Check if timer is running
kubectl logs -n oculus-operator -l app=oculus-operator | grep -i timer

# Check component deployments
kubectl get deployments -n oculus
kubectl get statefulsets -n oculus
```

**Solutions:**
1. **Operator not reconciling**: Check operator is running
   ```bash
   kubectl get pods -n oculus-operator
   ```

2. **Timer not running**: Restart operator
   ```bash
   kubectl rollout restart deployment/oculus-operator -n oculus-operator
   ```

3. **Component deployments not found**: Verify deployments exist
   ```bash
   kubectl get all -n oculus
   ```

## Quick Reference Commands

### Operator Management

```bash
# Deploy operator
kubectl apply -k operator/k8s/

# Check operator status
kubectl get pods -n oculus-operator

# View operator logs
kubectl logs -n oculus-operator -l app=oculus-operator -f

# Restart operator
kubectl rollout restart deployment/oculus-operator -n oculus-operator

# Delete operator
kubectl delete -k operator/k8s/
```

### OculusPlatform Management

```bash
# Create OculusPlatform
kubectl apply -f examples/crd/oculus-platform.yaml

# List OculusPlatforms
kubectl get oculusplatform

# Get OculusPlatform status
kubectl get oculusplatform <name> -o yaml

# Update OculusPlatform
kubectl patch oculusplatform <name> --type merge -p '{"spec":{"mimir":{"replicas":5}}}'

# Delete OculusPlatform
kubectl delete oculusplatform <name>
```

### Cluster Health Checks

```bash
# Check all resources
kubectl get all -n oculus

# Check component status
kubectl get oculusplatform <name> -o jsonpath='{.status.components}' | jq

# Check pod health
kubectl get pods -n oculus -o wide

# Check resource usage
kubectl top pods -n oculus

# Check events
kubectl get events -n oculus --sort-by='.lastTimestamp'
```

## Additional Resources

- **[README.md](README.md)**: Operator overview and usage
- **[OPERATOR_FLOWS.md](OPERATOR_FLOWS.md)**: Detailed operational flows
- **[MANIFEST_GENERATION.md](MANIFEST_GENERATION.md)**: Manifest generation system
- **[DEPLOYMENT.md](../aimd/DEPLOYMENT.md)**: Platform deployment guide
- **[Troubleshooting Guide](OPERATOR_FLOWS.md#troubleshooting)**: Detailed troubleshooting

