# Manifest Cleanup Summary

This document summarizes the cleanup of redundant Kubernetes manifests.

## Date
November 6, 2024

## Actions Taken

### Deleted Component Directories

All component directories have been removed as they are fully replaced by operator builders:

1. **k8s/mimir/** - ~22 files removed
   - Replaced by `MimirBuilder` in `operator/src/oculus_operator/builders/mimir_builder.py`

2. **k8s/loki/** - ~22 files removed
   - Replaced by `LokiBuilder` in `operator/src/oculus_operator/builders/loki_builder.py`

3. **k8s/tempo/** - ~19 files removed
   - Replaced by `TempoBuilder` in `operator/src/oculus_operator/builders/tempo_builder.py`

4. **k8s/grafana/** - ~7 files removed
   - Replaced by `GrafanaBuilder` in `operator/src/oculus_operator/builders/grafana_builder.py`

5. **k8s/consul/** - ~5 files removed
   - Replaced by `ConsulBuilder` in `operator/src/oculus_operator/builders/consul_builder.py`

6. **k8s/minio/** - ~7 files removed
   - Replaced by `MinIOBuilder` in `operator/src/oculus_operator/builders/minio_builder.py`

### Deleted Kustomization Files

- `k8s/kustomization.yaml`
- `k8s/kustomization-microservices.yaml`
- `k8s/kustomization-with-minio.yaml`

**Total files removed**: ~88 files

## Remaining Files

Only essential infrastructure files remain:

1. **k8s/namespace.yaml**
   - Kept for reference (operator creates namespace automatically)

2. **k8s/storage/storage-class.yaml**
   - Still needed for custom storage class configuration

3. **k8s/README.md**
   - Documentation explaining the cleanup

4. **k8s/CLEANUP_SUMMARY.md**
   - This file

## Impact

### Before Cleanup
- ~95 YAML files in k8s/ directory
- Multiple component directories with static manifests
- Kustomization files for different deployment scenarios

### After Cleanup
- 2 YAML files remaining (namespace.yaml, storage-class.yaml)
- Clean directory structure
- All resources now generated dynamically by operator

## Migration Path

All deployments should now use the operator with dynamic generation:

```bash
# Deploy operator
kubectl apply -f operator/k8s/crd.yaml
kubectl apply -k operator/k8s/

# Create OculusPlatform (generates all resources)
kubectl apply -f examples/crd/oculus-platform.yaml
```

## Recovery

If you need to recover deleted manifests:

1. **Git History**: Check git history to recover files
   ```bash
   git log --all --full-history -- k8s/mimir/
   git show <commit>:k8s/mimir/distributor-deployment.yaml
   ```

2. **Operator Builders**: Use operator builders to generate manifests
   - All logic is in `operator/src/oculus_operator/builders/`

3. **Documentation**: See `operator/REDUNDANT_MANIFESTS.md` for detailed mapping

## References

- [Redundant Manifests Documentation](../operator/REDUNDANT_MANIFESTS.md)
- [Manifest Generation Guide](../operator/MANIFEST_GENERATION.md)
- [Operator README](../operator/README.md)

