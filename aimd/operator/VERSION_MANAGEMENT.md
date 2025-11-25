# Version Management in Oculus Operator

The Oculus operator manages component image versions through the `OculusPlatform` CRD specification. All components use versioned images instead of `latest` tags for better stability and reproducibility.

## Component Versions

### Default Versions

The operator provides default versions for all components:

| Component | Default Version | Image Repository |
|-----------|----------------|------------------|
| Mimir | 2.15.0 | `grafana/mimir` |
| Loki | 2.9.0 | `grafana/loki` |
| Tempo | 2.3.0 | `grafana/tempo` |
| Grafana | 10.2.0 | `grafana/grafana` |
| Consul | 1.18.0 | `consul` |
| MinIO | RELEASE.2024-01-16T16-07-38Z | `minio/minio` |
| MinIO MC | RELEASE.2024-01-16T16-07-38Z | `minio/mc` |

### Specifying Versions in CRD

You can override default versions in the `OculusPlatform` CRD:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-main
spec:
  namespace: oculus
  mimir:
    enabled: true
    replicas: 3
    version: "2.15.0"  # Override default version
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
  minio:
    enabled: false
    version: "RELEASE.2024-01-16T16-07-38Z"
```

## How It Works

### Operator Behavior

When the operator processes an `OculusPlatform` resource:

1. **Reads Versions**: Extracts version from each component's config in the CRD
2. **Falls Back to Defaults**: Uses default version if not specified
3. **Updates Resources**: Updates all Deployments and StatefulSets with the correct image versions
4. **Reconciliation**: On each reconciliation cycle, ensures images match the CRD spec

### Image Format

Images follow the format: `{repository}:{version}`

Examples:
- `grafana/mimir:2.15.0`
- `grafana/loki:2.9.0`
- `consul:1.18.0`

### Updating Versions

To update component versions:

1. **Update CRD**:
   ```yaml
   spec:
     mimir:
       version: "2.16.0"  # New version
   ```

2. **Apply**:
   ```bash
   kubectl apply -f oculus-platform.yaml
   ```

3. **Operator Updates**: The operator will automatically update all related Deployments and StatefulSets

4. **Rolling Update**: Kubernetes will perform rolling updates to the new version

## Version Compatibility

### Recommended Versions

The default versions are tested and compatible with each other. When updating versions:

1. **Check Compatibility**: Ensure component versions are compatible
2. **Test First**: Test version updates in a non-production environment
3. **Gradual Updates**: Update one component at a time if possible

### Version Format

- **Grafana Components**: Use semantic versioning (e.g., `2.15.0`)
- **Consul**: Use semantic versioning (e.g., `1.18.0`)
- **MinIO**: Use release tags (e.g., `RELEASE.2024-01-16T16-07-38Z`)

## Static Manifests

Static Kubernetes manifests in `k8s/` use default versions. These are:

- **Mimir**: `grafana/mimir:2.15.0`
- **Loki**: `grafana/loki:2.9.0`
- **Tempo**: `grafana/tempo:2.3.0`
- **Grafana**: `grafana/grafana:10.2.0`
- **Consul**: `consul:1.18.0`
- **MinIO**: `minio/minio:RELEASE.2024-01-16T16-07-38Z`

When deploying manually (without operator), these versions are used. The operator will override them based on the CRD spec.

## Best Practices

1. **Pin Versions**: Always specify versions in the CRD for production
2. **Version Control**: Track version changes in git
3. **Test Updates**: Test version updates before applying to production
4. **Document Changes**: Document why versions were changed
5. **Monitor Compatibility**: Monitor for compatibility issues after updates

## Troubleshooting

### Images Not Updating

```bash
# Check operator logs
kubectl logs -n oculus-operator deployment/oculus-operator | grep image

# Check deployment image
kubectl get deployment mimir-distributor -n oculus -o jsonpath='{.spec.template.spec.containers[0].image}'

# Check CRD spec
kubectl get oculusplatform <name> -o yaml | grep version
```

### Version Mismatch

If static manifests and CRD have different versions:

1. The operator will update resources to match the CRD
2. Check operator logs for update operations
3. Verify CRD spec has correct versions

### Finding Available Versions

Check Docker Hub or component documentation for available versions:

- **Mimir**: https://hub.docker.com/r/grafana/mimir/tags
- **Loki**: https://hub.docker.com/r/grafana/loki/tags
- **Tempo**: https://hub.docker.com/r/grafana/tempo/tags
- **Grafana**: https://hub.docker.com/r/grafana/grafana/tags
- **Consul**: https://hub.docker.com/r/library/consul/tags
- **MinIO**: https://hub.docker.com/r/minio/minio/tags

