# Oculus CRD Examples

This directory contains example Custom Resource Definitions (CRDs) for the Oculus operator.

## Files

- **oculus-platform.yaml**: Example `OculusPlatform` CRD configurations
  - Main production example with all components enabled
  - Local development example with MinIO enabled
  
- **tenant.yaml**: Example `Tenant` CRD configurations
  - Production tenant example
  - Staging tenant example
  - Development tenant example

## Usage

### Deploy Oculus Platform

```bash
# Apply the OculusPlatform CRD
kubectl apply -f examples/crd/oculus-platform.yaml

# Check status
kubectl get oculusplatform oculus-main -o yaml
kubectl describe oculusplatform oculus-main
```

### Create Tenant

```bash
# Apply tenant CRDs
kubectl apply -f examples/crd/tenant.yaml

# List tenants
kubectl get tenants

# Describe tenant
kubectl describe tenant tenant-production
```

## Dynamic Manifest Generation

The operator uses **dynamic manifest generation** by default. All Kubernetes resources (Deployments, StatefulSets, Services, ConfigMaps, RBAC) are automatically generated from the `OculusPlatform` CRD specification.

You don't need to manually apply static manifests from the `k8s/` directory when using dynamic generation. The operator will create all necessary resources automatically.

For more information, see:
- [Operator README](../../operator/README.md)
- [Manifest Generation Guide](../../operator/MANIFEST_GENERATION.md)

