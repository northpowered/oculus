# Installation

This guide covers installing the Oculus Operator in your Kubernetes cluster.

## Prerequisites

Before installing Oculus, ensure you have:

- **Kubernetes cluster** version 1.25 or later
- **kubectl** configured to communicate with your cluster
- **Helm** v3.x (for Helm installation method)
- **Cluster admin permissions** to install CRDs and create resources
- **S3-compatible object storage** (AWS S3, MinIO, Google Cloud Storage, etc.)

!!! info "Storage Requirements"
    Oculus requires S3-compatible storage for metrics, logs, and traces.
    For testing and development, you can enable the built-in MinIO component.

### Resource Requirements

Minimum cluster resources for a basic deployment:

| Component | CPU (minimum) | Memory (minimum) | Replicas |
|-----------|---------------|------------------|----------|
| Mimir     | 200m          | 512Mi            | 1-3      |
| Loki      | 200m          | 512Mi            | 1-3      |
| Tempo     | 200m          | 512Mi            | 1-3      |
| Grafana   | 100m          | 128Mi            | 1-2      |
| Consul    | 100m          | 128Mi            | 3        |
| Gateway   | 100m          | 128Mi            | 2        |
| **Total** | **~1.5 CPU** | **~3Gi RAM**     | -        |

!!! tip "Production Sizing"
    For production deployments, plan for at least 4 CPUs and 16Gi RAM per node,
    with multiple nodes for high availability.

## Installation Methods

=== "Helm (Recommended)"

    ### Add Helm Repository

    ```bash
    helm repo add oculus https://oculus.github.io/charts
    helm repo update
    ```

    ### Install the Operator

    ```bash
    helm install oculus-operator oculus/oculus-operator \
      --namespace oculus-system \
      --create-namespace
    ```

    ### Custom Values

    To customize the installation:

    ```bash
    # Download default values
    helm show values oculus/oculus-operator > values.yaml

    # Edit values.yaml, then install
    helm install oculus-operator oculus/oculus-operator \
      --namespace oculus-system \
      --create-namespace \
      --values values.yaml
    ```

    ### Verify Installation

    ```bash
    kubectl get pods -n oculus-system
    ```

    Expected output:
    ```
    NAME                               READY   STATUS    RESTARTS   AGE
    oculus-operator-7d4b5c8f9-xyz12   1/1     Running   0          1m
    ```

=== "kubectl"

    ### Apply CRDs

    ```bash
    kubectl apply -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/crd.yaml
    ```

    ### Create Namespace

    ```bash
    kubectl create namespace oculus-system
    ```

    ### Deploy Operator

    ```bash
    kubectl apply -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/deployment.yaml
    ```

    ### Verify Installation

    ```bash
    kubectl get pods -n oculus-system
    kubectl logs -n oculus-system deployment/oculus-operator
    ```

=== "Development (Local)"

    For local development and testing:

    ```bash
    # Clone the repository
    git clone https://github.com/oculus/oculus-operator.git
    cd oculus-operator/operator

    # Install dependencies
    uv sync

    # Apply CRDs
    kubectl apply -f k8s/crd.yaml

    # Run operator locally
    uv run kopf run oculus_operator/main.py --verbose
    ```

    !!! warning "Development Mode"
        This method runs the operator outside the cluster and is only suitable
        for development and testing purposes.

## Post-Installation

### Verify CRDs

Check that the Custom Resource Definitions are installed:

```bash
kubectl get crds | grep oculus.io
```

Expected output:
```
oculusplatforms.oculus.io    2024-11-26T10:00:00Z
tenants.oculus.io            2024-11-26T10:00:00Z
```

### Check Operator Logs

```bash
kubectl logs -n oculus-system -l app=oculus-operator --tail=50
```

Look for a message indicating the operator is ready:
```
[INFO] Operator started successfully
[INFO] Watching for OculusPlatform resources
[INFO] Watching for Tenant resources
```

### Configure RBAC (if needed)

The operator requires specific permissions. If using a custom service account:

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: oculus-operator
  namespace: oculus-system
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: oculus-operator
rules:
  - apiGroups: ["oculus.io"]
    resources: ["oculusplatforms", "tenants"]
    verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
  - apiGroups: [""]
    resources: ["pods", "services", "configmaps", "secrets"]
    verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
  - apiGroups: ["apps"]
    resources: ["deployments", "statefulsets"]
    verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: oculus-operator
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: oculus-operator
subjects:
  - kind: ServiceAccount
    name: oculus-operator
    namespace: oculus-system
```

## Upgrade

To upgrade the operator to a newer version:

=== "Helm"

    ```bash
    # Update repository
    helm repo update

    # Upgrade operator
    helm upgrade oculus-operator oculus/oculus-operator \
      --namespace oculus-system
    ```

    To upgrade to a specific version:

    ```bash
    helm upgrade oculus-operator oculus/oculus-operator \
      --namespace oculus-system \
      --version 0.2.0
    ```

=== "kubectl"

    ```bash
    # Update CRDs (if changed)
    kubectl apply -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/crd.yaml

    # Update deployment
    kubectl apply -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/deployment.yaml
    ```

!!! tip "Rolling Upgrade"
    The operator upgrade does not affect running OculusPlatform instances.
    Platform upgrades are handled separately through the OculusPlatform CRD.

## Uninstall

To completely remove Oculus from your cluster:

!!! danger "Data Loss Warning"
    Uninstalling will remove all Oculus resources. Ensure you have backed up
    any important data before proceeding. Data stored in S3 will be preserved.

### Step 1: Delete Platform Instances

```bash
# List all OculusPlatform resources
kubectl get oculusplatforms --all-namespaces

# Delete all platforms
kubectl delete oculusplatforms --all --all-namespaces
```

### Step 2: Delete Tenants

```bash
# Delete all tenant resources
kubectl delete tenants --all --all-namespaces
```

### Step 3: Uninstall Operator

=== "Helm"

    ```bash
    helm uninstall oculus-operator -n oculus-system
    ```

=== "kubectl"

    ```bash
    kubectl delete -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/deployment.yaml
    ```

### Step 4: Remove CRDs (Optional)

!!! warning "CRD Deletion"
    Deleting CRDs will permanently remove all custom resources. Only do this if
    you're completely removing Oculus from your cluster.

```bash
kubectl delete crd oculusplatforms.oculus.io
kubectl delete crd tenants.oculus.io
```

### Step 5: Clean Up Namespace

```bash
kubectl delete namespace oculus-system
```

## Troubleshooting

### Operator Pod Not Starting

Check operator logs:
```bash
kubectl logs -n oculus-system -l app=oculus-operator
```

Common issues:
- **Image pull errors**: Check image registry and credentials
- **RBAC errors**: Verify service account permissions
- **CRD issues**: Ensure CRDs are installed correctly

### CRD Installation Fails

```bash
# Check if CRDs already exist
kubectl get crds | grep oculus.io

# Force update CRDs
kubectl replace -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/crd.yaml
```

### Permission Denied Errors

Ensure your kubectl context has cluster-admin privileges:

```bash
kubectl auth can-i create customresourcedefinitions
# Should output: yes
```

## Next Steps

Now that the operator is installed, you can:

- :material-rocket-launch: [Deploy your first platform](quickstart.md) - Quick start guide
- :material-cog: [Learn about configuration](configuration.md) - Configure Oculus components
- :material-help-circle: [Get help](troubleshooting.md) - Troubleshooting guide

