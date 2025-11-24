# Oculus Configuration Guide

This guide explains how to configure the Oculus observability platform.

## Configuration Architecture

Oculus uses a **centralized configuration** approach:

1. **Central Config File**: `config/oculus-config.yaml` - Single source of truth
2. **Component Configs**: Generated from central config
3. **Secrets**: Stored separately in Kubernetes Secrets

## Central Configuration File

The central configuration file (`config/oculus-config.yaml`) contains:

- Platform identity and namespace
- Multitenancy settings
- S3 storage configuration
- Component-specific settings (Mimir, Loki, Tempo, Grafana)
- Network configuration
- Resource limits
- Feature flags

### Editing Configuration

1. **Edit the central config**:
   ```bash
   vim config/oculus-config.yaml
   ```

2. **Generate component ConfigMaps**:
   ```bash
   ./scripts/generate-configs.sh
   ```
   
   Note: Requires `yq` to be installed. Install from: https://github.com/mikefarah/yq

3. **Apply to cluster**:
   ```bash
   kubectl apply -f k8s/mimir/configmap.yaml
   kubectl apply -f k8s/loki/configmap.yaml
   kubectl apply -f k8s/tempo/configmap.yaml
   ```

4. **Restart components** (if needed):
   ```bash
   kubectl rollout restart statefulset/mimir -n oculus
   kubectl rollout restart statefulset/loki -n oculus
   kubectl rollout restart statefulset/tempo -n oculus
   ```

## Configuration Sections

### Platform Identity

```yaml
platform:
  name: oculus
  namespace: oculus
  cluster: oculus
```

### Multitenancy

```yaml
multitenancy:
  enabled: true
  tenant_header: "X-Scope-OrgID"
  default_tenant: "default"
  auth_enabled: true
  auth_mode: "header"
```

### Storage

```yaml
storage:
  backend: s3
  s3:
    endpoint: "s3.amazonaws.com"
    region: "us-east-1"
    force_path_style: false
    buckets:
      mimir: "mimir-data"
      loki: "loki-data"
      tempo: "tempo-data"
```

### Component Settings

Each component has its own section with:
- Replica count
- Resource limits
- Component-specific settings

Example for Mimir:
```yaml
components:
  mimir:
    enabled: true
    replicas: 3
    limits:
      ingestion_rate: 10000
      max_global_series_per_user: 150000
      # ... more limits
```

## Secrets Configuration

S3 credentials are stored in Kubernetes Secrets, not in the central config:

- `k8s/mimir/secret.yaml`
- `k8s/loki/secret.yaml`
- `k8s/tempo/secret.yaml`

Update these files with your S3 credentials:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: mimir-secret
  namespace: oculus
type: Opaque
stringData:
  S3_ACCESS_KEY_ID: "your-access-key"
  S3_SECRET_ACCESS_KEY: "your-secret-key"
  S3_ENDPOINT: "s3.amazonaws.com"
```

## Common Configuration Tasks

### Enable/Disable Multitenancy

1. Edit `config/oculus-config.yaml`:
   ```yaml
   multitenancy:
     enabled: false  # or true
   ```

2. Regenerate configs and apply

### Change S3 Endpoint

1. Edit `config/oculus-config.yaml`:
   ```yaml
   storage:
     s3:
       endpoint: "minio.minio.svc.cluster.local:9000"
       force_path_style: true
   ```

2. Update secrets with new endpoint
3. Regenerate configs and apply

### Adjust Resource Limits

1. Edit `config/oculus-config.yaml`:
   ```yaml
   resources:
     mimir:
       requests:
         cpu: "1000m"
         memory: "4Gi"
   ```

2. Update StatefulSet/Deployment files directly (not generated)
3. Apply changes

### Change Retention Periods

1. Edit `config/oculus-config.yaml`:
   ```yaml
   components:
     mimir:
       retention:
         period: "1440h"  # 60 days
   ```

2. Regenerate configs and apply

### Scale Components

1. Edit `config/oculus-config.yaml`:
   ```yaml
   components:
     mimir:
       replicas: 5
   ```

2. Regenerate configs
3. Update StatefulSet replicas:
   ```bash
   kubectl scale statefulset mimir -n oculus --replicas=5
   ```

## Manual Configuration

If you prefer not to use the central config, you can edit component ConfigMaps directly:

- `k8s/mimir/configmap.yaml`
- `k8s/loki/configmap.yaml`
- `k8s/tempo/configmap.yaml`

Then apply directly:
```bash
kubectl apply -f k8s/mimir/configmap.yaml
```

## Configuration Validation

### Check Current Configuration

```bash
# View central config
cat config/oculus-config.yaml

# View component configs
kubectl get configmap mimir-config -n oculus -o yaml
kubectl get configmap loki-config -n oculus -o yaml
kubectl get configmap tempo-config -n oculus -o yaml
```

### Validate YAML Syntax

```bash
# Check central config
yamllint config/oculus-config.yaml

# Check generated configs
yamllint k8s/*/configmap.yaml
```

### Test Configuration

1. Apply configs to a test namespace first
2. Deploy components
3. Verify components start correctly
4. Test functionality
5. Apply to production

## Best Practices

1. **Version Control**: Always commit configuration changes to version control
2. **Backup**: Backup configuration before making changes
3. **Test First**: Test changes in non-production environment
4. **Document Changes**: Document any custom configurations
5. **Use Central Config**: Prefer central config over manual edits for consistency
6. **Secrets Management**: Use proper secrets management (not plain text in config)
7. **Gradual Changes**: Make changes gradually and monitor impact

## Troubleshooting

### Configuration Not Applied

```bash
# Check if ConfigMap exists
kubectl get configmap -n oculus

# Check ConfigMap contents
kubectl describe configmap mimir-config -n oculus

# Check pod logs for config errors
kubectl logs -n oculus -l app=mimir
```

### Component Not Starting

```bash
# Check pod status
kubectl get pods -n oculus

# Check events
kubectl describe pod -n oculus <pod-name>

# Check logs for configuration errors
kubectl logs -n oculus <pod-name>
```

### Configuration Syntax Errors

```bash
# Validate YAML
yamllint config/oculus-config.yaml

# Check generated configs
./scripts/generate-configs.sh
# Review output for errors
```

## Advanced Configuration

### Custom Authentication

For custom authentication, you may need to:
1. Configure authentication middleware
2. Update component configs manually
3. Deploy authentication service

### Custom Storage Backends

To use non-S3 storage:
1. Update central config storage section
2. Modify component configs manually
3. Update StatefulSet environment variables

### Multi-Region Deployment

For multi-region:
1. Configure region-specific endpoints
2. Set up replication
3. Configure routing

See component-specific documentation for advanced options.

