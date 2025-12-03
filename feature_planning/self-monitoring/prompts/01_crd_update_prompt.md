# Agent Prompt: Update OculusPlatform CRD for Self-Monitoring Support

## Objective

Update the OculusPlatform Custom Resource Definition (CRD) to add support for the self-monitoring component configuration.

## Context

You are working on the Oculus operator, a Kubernetes operator that manages an observability platform. You need to extend the CRD schema to support a new self-monitoring component based on Grafana Alloy that will collect metrics and logs from all Oculus components in the namespace.

## Current State

- CRD location: `helm/oculus-operator/templates/crd.yaml`
- CRD defines `OculusPlatform` resource with existing components: mimir, loki, tempo, grafana, gateway, consul, minio
- Each component has similar structure: enabled, replicas, version, resources, hpa

## Task

Add the `selfMonitoring` section to the OculusPlatform CRD spec following the existing pattern.

## Requirements

### 1. Add Self-Monitoring Section to CRD

Location: `helm/oculus-operator/templates/crd.yaml` under `spec.versions[0].schema.openAPIV3Schema.properties.spec.properties`

Insert the selfMonitoring configuration after the `minio` section.

### 2. Self-Monitoring Schema Structure

The selfMonitoring section must include:

#### Basic Configuration
- `enabled` (boolean, default: true) - Enable/disable self-monitoring
- `version` (string, default: "1.4.0") - Grafana Alloy image version
- `replicas` (integer, min: 1, max: 3, default: 1) - Number of agent replicas

#### Tenant Configuration
- `tenant` (string, default: "default") - Tenant ID for X-Scope-OrgID header
  - Pattern: `^[a-zA-Z0-9][-a-zA-Z0-9]*[a-zA-Z0-9]$`
  - Max length: 63

#### Collection Configuration
- `logLevel` (string, enum: ["debug", "info", "warn", "error"], default: "info")
- `scrapeInterval` (string, default: "30s", pattern: `^[0-9]+(ms|s|m|h)$`)

#### Feature Toggles
- `metrics.enabled` (boolean, default: true) - Enable metrics collection
- `logs.enabled` (boolean, default: true) - Enable logs collection

#### Resources
- Standard resources block (requests/limits for cpu/memory)
- Same structure as other components
- Default requests: cpu=100m, memory=256Mi
- Default limits: cpu=500m, memory=512Mi

### 3. Complete Schema YAML

```yaml
selfMonitoring:
  type: object
  description: "Self-monitoring configuration for automatic observability of Oculus components using Grafana Alloy"
  properties:
    enabled:
      type: boolean
      default: true
      description: "Enable self-monitoring agent. When enabled, a Grafana Alloy agent is deployed to collect metrics and logs from all Oculus components in the namespace."
    version:
      type: string
      default: "1.4.0"
      description: "Grafana Alloy image version/tag"
    replicas:
      type: integer
      minimum: 1
      maximum: 3
      default: 1
      description: "Number of self-monitoring agent replicas"
    tenant:
      type: string
      default: "default"
      description: "Tenant ID used in X-Scope-OrgID header for multi-tenancy"
    logLevel:
      type: string
      enum: ["debug", "info", "warn", "error"]
      default: "info"
      description: "Logging level for the Alloy agent"
    scrapeInterval:
      type: string
      default: "30s"
      description: "Prometheus scrape interval for metrics collection (e.g., '30s', '1m')"
    metrics:
      type: object
      description: "Metrics collection configuration"
      properties:
        enabled:
          type: boolean
          default: true
          description: "Enable Prometheus metrics collection from Oculus components"
    logs:
      type: object
      description: "Logs collection configuration"
      properties:
        enabled:
          type: boolean
          default: true
          description: "Enable log collection from Oculus component pods"
    resources:
      type: object
      description: "Resource configuration for self-monitoring agent pods"
      properties:
        requests:
          type: object
          properties:
            cpu:
              type: string
              default: "100m"
              description: "CPU request"
            memory:
              type: string
              default: "256Mi"
              description: "Memory request"
        limits:
          type: object
          properties:
            cpu:
              type: string
              default: "500m"
              description: "CPU limit"
            memory:
              type: string
              default: "512Mi"
              description: "Memory limit"
```

### 4. Follow Existing Patterns

- Use camelCase for field names in CRD (e.g., `logLevel`, `scrapeInterval`)
- Include descriptions for all fields
- Set appropriate defaults
- Use same indentation (2 spaces) as existing components
- Group related fields together

## Implementation Steps

1. **Open the CRD file**
   - File: `helm/oculus-operator/templates/crd.yaml`
   - Locate the spec.properties section

2. **Find insertion point**
   - After the `minio:` section
   - Before the `status:` section

3. **Add selfMonitoring section**
   - Copy the complete schema from above
   - Ensure proper indentation (same level as minio)
   - Verify YAML syntax

4. **Validate the CRD**
   - Check YAML syntax is correct
   - Ensure all required fields have defaults
   - Verify enum values are properly formatted

5. **Test the CRD**
   - Apply the CRD to a test cluster: `kubectl apply -f helm/oculus-operator/templates/crd.yaml`
   - Verify no errors
   - Test creating a sample OculusPlatform resource

## Validation Checklist

- [ ] selfMonitoring section added to CRD
- [ ] All fields have proper types
- [ ] All boolean fields have defaults
- [ ] All integer fields have min/max constraints
- [ ] Enum fields have all valid values listed
- [ ] Descriptions are clear and helpful
- [ ] YAML syntax is valid
- [ ] Indentation is consistent with existing sections
- [ ] CRD can be applied to cluster without errors

## Example Test Resource

After updating the CRD, test with this resource:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-self-monitoring
  namespace: default
spec:
  namespace: test-ns
  storage:
    s3:
      endpoint: http://minio.oculus.svc.cluster.local:9000
      bucketName: test-bucket
  gateway:
    enabled: true
  selfMonitoring:
    enabled: true
    tenant: "test-tenant"
    scrapeInterval: "15s"
    metrics:
      enabled: true
    logs:
      enabled: true
```

## Expected Output

When the CRD is updated correctly:
1. `kubectl apply -f helm/oculus-operator/templates/crd.yaml` succeeds
2. Test resource can be created
3. `kubectl get oculusplatforms.oculus.io test-self-monitoring -o yaml` shows selfMonitoring config with defaults applied

## Common Issues and Solutions

### Issue: YAML Syntax Error
**Solution**: Ensure proper indentation (2 spaces per level), no tabs

### Issue: "Unknown field" error
**Solution**: Check field is under correct parent (properties vs items)

### Issue: Default values not applied
**Solution**: Ensure `default:` is at same indentation level as `type:`

### Issue: Enum validation fails
**Solution**: Verify enum values are in array format under `enum:`

## Next Steps

After completing this task:
1. Commit the CRD changes
2. Update the operator code to handle selfMonitoring configuration
3. Proceed to next prompt: `02_models_update_prompt.md`

## References

- Complete CRD schema: `feature_planning/self-monitoring/CRD_SPEC.md`
- Existing CRD: `helm/oculus-operator/templates/crd.yaml`
- Kubernetes CRD documentation: https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/

