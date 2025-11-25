# Per-Component S3 Bucket Configuration

Oculus supports configuring different S3 buckets for each component (Mimir, Loki, Tempo). This allows you to:

- Use different S3 buckets for each component
- Override global S3 settings (endpoint, region, path-style) per component
- Better isolate data and manage costs
- Use different S3-compatible storage backends for different components

## Configuration

### Central Configuration (`config/oculus-config.yaml`)

```yaml
storage:
  backend: s3
  s3:
    # Global S3 settings (used as defaults)
    endpoint: "s3.amazonaws.com"
    region: "us-east-1"
    force_path_style: false
    
    # Per-component bucket configuration
    components:
      mimir:
        bucket: "mimir-data"
        endpoint: "s3.amazonaws.com"  # Optional: override global endpoint
        region: "us-east-1"  # Optional: override global region
        force_path_style: false  # Optional: override global setting
      loki:
        bucket: "loki-data"
        endpoint: "minio.minio.svc.cluster.local:9000"  # Example: use MinIO for Loki
        region: "us-east-1"
        force_path_style: true  # Required for MinIO
      tempo:
        bucket: "tempo-data"
        endpoint: "s3.amazonaws.com"
        region: "eu-west-1"  # Example: use different region
        force_path_style: false
```

### How It Works

1. **Global Settings**: The `storage.s3` section defines default settings for all components
2. **Component Overrides**: Each component in `storage.s3.components` can override:
   - `bucket`: Component-specific bucket name (required)
   - `endpoint`: Component-specific S3 endpoint (optional)
   - `region`: Component-specific region (optional)
   - `force_path_style`: Component-specific path-style setting (optional)

3. **Secret Generation**: The operator automatically creates component-specific secrets with:
   - `S3_ACCESS_KEY_ID`: S3 access key
   - `S3_SECRET_ACCESS_KEY`: S3 secret key
   - `S3_ENDPOINT`: Component-specific endpoint (or global if not overridden)
   - `S3_REGION`: Component-specific region (or global if not overridden)
   - `S3_FORCE_PATH_STYLE`: Component-specific path-style setting (or global if not overridden)
   - `MIMIR_BUCKET_NAME` / `LOKI_BUCKET_NAME` / `TEMPO_BUCKET_NAME`: Component-specific bucket name

4. **ConfigMap Usage**: Component ConfigMaps use environment variable substitution:
   - `${S3_ENDPOINT}`: Resolved to component-specific or global endpoint
   - `${S3_REGION}`: Resolved to component-specific or global region
   - `${S3_FORCE_PATH_STYLE}`: Resolved to component-specific or global setting
   - `${MIMIR_BUCKET_NAME}` / `${LOKI_BUCKET_NAME}` / `${TEMPO_BUCKET_NAME}`: Component-specific bucket

## Use Cases

### Use Case 1: Different Regions

Store different components in different AWS regions:

```yaml
storage:
  s3:
    endpoint: "s3.amazonaws.com"
    region: "us-east-1"  # Default
    components:
      mimir:
        bucket: "mimir-data"
        region: "us-east-1"  # Metrics in US
      loki:
        bucket: "loki-data"
        region: "eu-west-1"  # Logs in Europe
      tempo:
        bucket: "tempo-data"
        region: "ap-southeast-1"  # Traces in Asia
```

### Use Case 2: Mixed Storage Backends

Use MinIO for development/testing and AWS S3 for production:

```yaml
storage:
  s3:
    endpoint: "s3.amazonaws.com"  # Default: AWS S3
    region: "us-east-1"
    force_path_style: false
    components:
      mimir:
        bucket: "mimir-data"
        # Uses global AWS S3 settings
      loki:
        bucket: "loki-data"
        endpoint: "minio.minio.svc.cluster.local:9000"  # Override: use MinIO
        force_path_style: true  # Required for MinIO
      tempo:
        bucket: "tempo-data"
        # Uses global AWS S3 settings
```

### Use Case 3: Cost Optimization

Use different storage classes or buckets for different data types:

```yaml
storage:
  s3:
    endpoint: "s3.amazonaws.com"
    region: "us-east-1"
    components:
      mimir:
        bucket: "mimir-data-standard"  # Standard storage for metrics
      loki:
        bucket: "loki-data-ia"  # Infrequent Access for logs
      tempo:
        bucket: "tempo-data-glacier"  # Glacier for traces
```

## Operator Support

The Oculus operator automatically handles per-component bucket configuration:

1. **Secret Creation**: Creates component-specific secrets with the correct bucket configuration
2. **Validation**: Validates that bucket names are provided for enabled components
3. **Updates**: Updates secrets when configuration changes

## Manual Configuration

If not using the operator, you can manually configure per-component buckets by:

1. **Creating Secrets**: Create component-specific secrets with bucket environment variables:
   ```yaml
   apiVersion: v1
   kind: Secret
   metadata:
     name: mimir-secret
   type: Opaque
   stringData:
     S3_ACCESS_KEY_ID: "your-access-key"
     S3_SECRET_ACCESS_KEY: "your-secret-key"
     S3_ENDPOINT: "s3.amazonaws.com"
     S3_REGION: "us-east-1"
     S3_FORCE_PATH_STYLE: "false"
     MIMIR_BUCKET_NAME: "mimir-data"
   ```

2. **Updating ConfigMaps**: Ensure ConfigMaps use environment variable substitution (already configured)

3. **Deploying**: Apply the updated secrets and ConfigMaps

## Migration

To migrate from single-bucket to per-component buckets:

1. Update `config/oculus-config.yaml` with per-component configuration
2. Regenerate ConfigMaps: `./scripts/generate-configs.sh`
3. Update secrets with component-specific bucket names
4. Restart components to pick up new configuration

## Best Practices

1. **Bucket Naming**: Use descriptive bucket names that indicate the component and purpose
2. **Region Selection**: Choose regions close to your Kubernetes cluster for better performance
3. **Path Style**: Always set `force_path_style: true` for MinIO and other S3-compatible storage
4. **Cost Management**: Use different storage classes or buckets based on data access patterns
5. **Security**: Ensure IAM policies grant appropriate access to component-specific buckets

