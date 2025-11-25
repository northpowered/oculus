# Namespace Management Changes

## Summary

The Oculus operator now manages namespaces dynamically based on the `OculusPlatform` CRD specification. All hardcoded namespace references have been removed from Kubernetes manifests.

## Changes

### 1. Removed Hardcoded Namespaces

All Kubernetes manifests in `k8s/` no longer have hardcoded `namespace: oculus`. Instead:
- Namespace field is commented: `# namespace is set by operator from CRD spec`
- Service references use placeholders: `consul.${NAMESPACE}.svc.cluster.local`

### 2. Operator Updates

The operator now:
- Uses `spec.namespace` from the `OculusPlatform` CRD for all resource deployments
- Updates ConfigMaps with namespace-aware service references
- Replaces `${NAMESPACE}` placeholders with the actual namespace from the CRD

### 3. ConfigMap Updates

All ConfigMaps now use namespace placeholders:
- Consul host: `consul.${NAMESPACE}.svc.cluster.local:8500`
- Consul retry_join: `consul-{0,1,2}.consul.${NAMESPACE}.svc.cluster.local`

The operator automatically replaces these placeholders when deploying.

## Migration

### For Existing Deployments

If you have existing deployments with hardcoded namespaces:

1. **Update OculusPlatform CRD**:
   ```yaml
   apiVersion: oculus.io/v1
   kind: OculusPlatform
   metadata:
     name: oculus-main
   spec:
     namespace: oculus  # Ensure this matches your desired namespace
   ```

2. **Operator will update ConfigMaps** automatically on next reconciliation

3. **For manual deployments**, use kustomize:
   ```bash
   kubectl apply -k k8s/ --namespace oculus
   ```

### For New Deployments

Simply specify the namespace in the OculusPlatform CRD:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-prod
spec:
  namespace: oculus-production  # Custom namespace
  # ... rest of config
```

## Benefits

1. **Flexibility**: Deploy multiple Oculus instances to different namespaces
2. **Isolation**: Better separation between environments
3. **Operator Control**: Namespace is managed declaratively via CRD
4. **No Hardcoding**: All manifests are namespace-agnostic

## Files Changed

- All manifests in `k8s/`: Removed hardcoded `namespace: oculus`
- All ConfigMaps: Updated to use `${NAMESPACE}` placeholder
- Operator: Added `deploy_configmaps()` method with namespace-aware updates
- Documentation: Added `NAMESPACE_MANAGEMENT.md`

