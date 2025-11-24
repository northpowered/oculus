# Agent Prompt: Update OculusPlatform CRD for Gateway Support

## Objective

Update the OculusPlatform Custom Resource Definition (CRD) to add support for the gateway component configuration.

## Context

You are working on the Oculus operator, a Kubernetes operator that manages an observability platform. You need to extend the CRD schema to support a new gateway component based on Traefik that will serve as the entrypoint for external traffic.

## Current State

- CRD location: `operator/k8s/crd.yaml`
- CRD defines `OculusPlatform` resource with existing components: mimir, loki, tempo, grafana, consul, minio
- Each component has similar structure: enabled, replicas, version, resources, hpa

## Task

Add the `gateway` section to the OculusPlatform CRD spec following the existing pattern.

## Requirements

### 1. Add Gateway Section to CRD

Location: `operator/k8s/crd.yaml` under `spec.versions[0].schema.openAPIV3Schema.properties.spec.properties`

Insert the gateway configuration after the grafana section and before consul.

### 2. Gateway Schema Structure

The gateway section must include:

#### Basic Configuration
- `enabled` (boolean, default: true)
- `replicas` (integer, min: 1, max: 10, default: 3)
- `version` (string, default: "3.0")

#### Resources
- Standard resources block (requests/limits for cpu/memory)
- Same structure as other components

#### HPA Configuration
- Standard HPA block
- Same structure as other components
- Default minReplicas: 2, maxReplicas: 10
- Default targetCpuUtilization: 70, targetMemoryUtilization: 80

#### Ingress Configuration
- `ingress.enabled` (boolean, default: true)
- `ingress.className` (string, default: "nginx")
- `ingress.host` (string, optional)
- `ingress.tls.enabled` (boolean, default: true)
- `ingress.tls.secretName` (string, optional)
- `ingress.annotations` (object with additionalProperties: string)

#### mTLS Configuration
- `mtls.enabled` (boolean, default: false)
- `mtls.caSecretName` (string, optional)
- `mtls.serverCertSecretName` (string, optional)
- `mtls.clientAuth` (string, enum with 5 values, default: "RequireAndVerifyClientCert")

#### Routing Configuration
- `routing.enableCompression` (boolean, default: true)
- `routing.enableAccessLog` (boolean, default: true)
- `routing.enableMetrics` (boolean, default: true)
- `routing.rateLimit.enabled` (boolean, default: false)
- `routing.rateLimit.average` (integer, optional)
- `routing.rateLimit.burst` (integer, optional)
- `routing.rateLimit.period` (string, default: "1s")
- `routing.cors.enabled` (boolean, default: false)
- `routing.cors.allowOrigins` (array of strings)
- `routing.cors.allowMethods` (array of strings, default: ["GET", "POST", "PUT", "DELETE", "OPTIONS"])
- `routing.cors.allowHeaders` (array of strings, optional)
- `routing.timeout.read` (string, default: "60s")
- `routing.timeout.write` (string, default: "60s")
- `routing.timeout.idle` (string, default: "180s")

#### Service Configuration
- `service.type` (string, enum: ["ClusterIP", "NodePort", "LoadBalancer"], default: "LoadBalancer")
- `service.annotations` (object with additionalProperties: string)
- `service.loadBalancerIP` (string, optional)
- `service.externalTrafficPolicy` (string, enum: ["Cluster", "Local"], default: "Cluster")

#### Health Check Configuration
- `healthCheck.enabled` (boolean, default: true)
- `healthCheck.path` (string, default: "/ready")
- `healthCheck.interval` (string, default: "10s")
- `healthCheck.timeout` (string, default: "3s")

### 3. Follow Existing Patterns

- Use camelCase for field names in CRD (e.g., `replicas`, `enableCompression`)
- Include descriptions for all fields
- Set appropriate defaults
- Use same indentation (2 spaces) as existing components
- Group related fields together

### 4. Schema Reference

Refer to the complete schema in `/Users/northpowered/projects/oculus/feature_planning/gateway/CRD_SPEC.md`

## Implementation Steps

1. **Open the CRD file**
   - File: `operator/k8s/crd.yaml`
   - Locate the spec.properties section

2. **Find insertion point**
   - After the `grafana:` section
   - Before the `consul:` section (if present)

3. **Add gateway section**
   - Copy the structure from CRD_SPEC.md
   - Ensure proper indentation
   - Verify YAML syntax

4. **Validate the CRD**
   - Check YAML syntax is correct
   - Ensure all required fields have defaults
   - Verify enum values are properly formatted

5. **Test the CRD**
   - Apply the CRD to a test cluster: `kubectl apply -f operator/k8s/crd.yaml`
   - Verify no errors
   - Test creating a sample OculusPlatform resource

## Validation Checklist

- [ ] Gateway section added to CRD
- [ ] All fields have proper types
- [ ] All boolean fields have defaults
- [ ] All integer fields have min/max constraints where appropriate
- [ ] Enum fields have all valid values listed
- [ ] Descriptions are clear and helpful
- [ ] YAML syntax is valid
- [ ] Indentation is consistent with existing sections
- [ ] CRD can be applied to cluster without errors

## Example Test Resource

After updating the CRD, test with this minimal resource:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-gateway
  namespace: default
spec:
  storage:
    s3:
      endpoint: http://minio.oculus.svc.cluster.local:9000
      bucketName: test-bucket
  gateway:
    enabled: true
    replicas: 2
```

## Expected Output

When the CRD is updated correctly:
1. `kubectl apply -f operator/k8s/crd.yaml` succeeds
2. Test resource can be created
3. `kubectl get oculusplatforms.oculus.io test-gateway -o yaml` shows gateway config with defaults applied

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
2. Update the operator code to handle gateway configuration
3. Proceed to next prompt: `02_models_update_prompt.md`

## References

- Complete CRD schema: `feature_planning/gateway/CRD_SPEC.md`
- Existing CRD: `operator/k8s/crd.yaml`
- Kubernetes CRD documentation: https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/

