# Oculus Central Configuration

This directory contains the centralized configuration for the Oculus platform.

## Configuration File

`oculus-config.yaml` - Main platform configuration file containing all settings for:
- Multitenancy configuration
- S3 storage settings
- Component-specific configurations
- Network settings
- Resource limits
- Feature flags

## Usage

The central configuration is used to generate component-specific ConfigMaps. This ensures consistency across all components and makes it easier to manage platform-wide settings.

## Configuration Structure

### Platform Identity
- `platform.name` - Platform name
- `platform.namespace` - Kubernetes namespace
- `platform.cluster` - Cluster identifier

### Multitenancy
- `multitenancy.enabled` - Enable/disable multitenancy
- `multitenancy.tenant_header` - HTTP header name for tenant ID
- `multitenancy.default_tenant` - Default tenant when no header is provided
- `multitenancy.auth_mode` - Authentication mode
- `multitenancy.auth_enabled` - Enable authentication

### Storage
- `storage.backend` - Storage backend type
- `storage.s3.*` - Global S3 settings (used as defaults)
  - `storage.s3.endpoint` - Global S3 endpoint
  - `storage.s3.region` - Global S3 region
  - `storage.s3.force_path_style` - Global path-style addressing setting
- `storage.s3.components.*` - Per-component S3 bucket configuration
  - Each component (mimir, loki, tempo) can have:
    - `bucket` - Component-specific bucket name (required)
    - `endpoint` - Component-specific endpoint (optional, overrides global)
    - `region` - Component-specific region (optional, overrides global)
    - `force_path_style` - Component-specific path-style setting (optional, overrides global)

### Components
Each component has its own section with:
- `enabled` - Enable/disable the component
- `replicas` - Number of replicas
- Component-specific settings (limits, retention, etc.)

## Generating Component Configs

Use the provided scripts to generate component-specific ConfigMaps from the central configuration:

```bash
# Generate all component configs
./scripts/generate-configs.sh

# Or generate individual component configs
./scripts/generate-configs.sh mimir
./scripts/generate-configs.sh loki
./scripts/generate-configs.sh tempo
```

## Updating Configuration

1. Edit `oculus-config.yaml`
2. Regenerate component ConfigMaps
3. Apply updated ConfigMaps to the cluster

## Best Practices

- Always validate YAML syntax before applying
- Test configuration changes in a non-production environment first
- Keep sensitive data (passwords, keys) in Secrets, not in this config file
- Use version control for configuration changes
- Document any custom settings

