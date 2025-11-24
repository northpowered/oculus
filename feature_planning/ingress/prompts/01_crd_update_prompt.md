# Prompt 01: CRD Update for Ingress Support

## Objective

Update the OculusPlatform CRD to include Ingress configuration for both Gateway and Grafana components.

## Context

The Oculus operator manages a multi-component observability platform. We need to add support for Kubernetes Ingress resources to provide external access to:
1. Gateway (Traefik) - for external agents and API access
2. Grafana - for web UI access

The CRD already has a basic `gateway.ingress` section that needs enhancement. Grafana needs a complete ingress section added.

## Files to Modify

1. `helm/oculus-operator/templates/crd.yaml`

## Requirements

### 1. Enhance Gateway Ingress Configuration

**Location**: `spec.properties.gateway.properties.ingress` (approximately line 380)

**Current State**: Basic ingress configuration exists with: enabled, className, host, tls, annotations

**Required Changes**:
- Add `pathPrefix` field (string, default: "", description about optional path prefix)
- Add `pathType` field (enum: ["Prefix", "Exact", "ImplementationSpecific"], default: "Prefix")
- Add `labels` field (object with additionalProperties type string)
- Ensure annotations field is properly configured with additionalProperties

**Full specification**:
```yaml
ingress:
  type: object
  description: "Ingress configuration for external access"
  properties:
    enabled:
      type: boolean
      default: true
      description: "Enable Ingress resource"
    className:
      type: string
      default: "nginx"
      description: "Ingress class name (e.g., 'nginx', 'traefik')"
    host:
      type: string
      description: "Ingress host (e.g., 'gateway.oculus.example.com')"
    pathPrefix:
      type: string
      default: ""
      description: "Optional path prefix for the ingress (e.g., '/api', '/gateway')"
    pathType:
      type: string
      enum: ["Prefix", "Exact", "ImplementationSpecific"]
      default: "Prefix"
      description: "Path matching type for Kubernetes Ingress"
    tls:
      type: object
      description: "TLS configuration for Ingress"
      properties:
        enabled:
          type: boolean
          default: true
          description: "Enable TLS for Ingress"
        secretName:
          type: string
          description: "Name of secret containing TLS certificate"
    annotations:
      type: object
      additionalProperties:
        type: string
      description: "Additional annotations for Ingress resource"
    labels:
      type: object
      additionalProperties:
        type: string
      description: "Additional labels for Ingress resource"
```

### 2. Add Grafana Ingress Configuration

**Location**: Add after `spec.properties.grafana.properties.hpa` (approximately line 305)

**Current State**: Does not exist

**Required Changes**: Add complete new ingress section

**Full specification**:
```yaml
ingress:
  type: object
  description: "Ingress configuration for external Grafana access"
  properties:
    enabled:
      type: boolean
      default: false
      description: "Enable Ingress resource for Grafana"
    className:
      type: string
      default: "nginx"
      description: "Ingress class name (e.g., 'nginx', 'traefik')"
    host:
      type: string
      description: "Ingress host (e.g., 'grafana.oculus.example.com')"
    pathPrefix:
      type: string
      default: ""
      description: "Optional path prefix (e.g., '/grafana'). If set, Grafana will be configured to serve from subpath"
    pathType:
      type: string
      enum: ["Prefix", "Exact", "ImplementationSpecific"]
      default: "Prefix"
      description: "Path matching type for Kubernetes Ingress"
    tls:
      type: object
      description: "TLS configuration for Ingress"
      properties:
        enabled:
          type: boolean
          default: true
          description: "Enable TLS for Ingress"
        secretName:
          type: string
          description: "Name of secret containing TLS certificate"
    annotations:
      type: object
      additionalProperties:
        type: string
      description: "Additional annotations for Ingress resource (e.g., nginx rewrite rules)"
    labels:
      type: object
      additionalProperties:
        type: string
      description: "Additional labels for Ingress resource"
```

## Important Considerations

1. **YAML Indentation**: Ensure proper YAML indentation matching the existing CRD structure
2. **Default Values**: Gateway ingress defaults to `enabled: true`, Grafana defaults to `enabled: false`
3. **Descriptions**: Include clear, helpful descriptions for all fields
4. **Enum Values**: Use exact Kubernetes Ingress API values for pathType
5. **Backward Compatibility**: Gateway ingress already exists, enhance it without breaking changes

## Validation Steps

After making changes:

1. **YAML Syntax Check**:
```bash
yamllint helm/oculus-operator/templates/crd.yaml
```

2. **Kubernetes Validation**:
```bash
kubectl apply --dry-run=client -f helm/oculus-operator/templates/crd.yaml
```

3. **Structure Verification**:
```bash
kubectl explain oculusplatform.spec.gateway.ingress
kubectl explain oculusplatform.spec.grafana.ingress
```

4. **Example Test**: Create a test OculusPlatform resource with ingress configuration:
```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-platform
  namespace: oculus
spec:
  gateway:
    ingress:
      enabled: true
      host: gateway.test.local
      pathPrefix: /api
      className: nginx
      labels:
        test: label
  grafana:
    ingress:
      enabled: true
      host: grafana.test.local
      pathPrefix: /grafana
      className: nginx
```

Validate with:
```bash
kubectl apply --dry-run=client -f test-platform.yaml
```

## Expected Outcome

- CRD file updated with enhanced gateway ingress configuration
- CRD file updated with new grafana ingress configuration
- All validation checks pass
- No YAML syntax errors
- CRD can be applied to Kubernetes cluster
- Both gateway.ingress and grafana.ingress sections are properly defined

## References

- [Kubernetes CRD Validation](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#validation)
- [Kubernetes Ingress API](https://kubernetes.io/docs/reference/kubernetes-api/service-resources/ingress-v1/)
- [OpenAPI v3 Schema](https://swagger.io/specification/)

## Next Steps

After completing this task:
1. Commit changes: `git commit -m "feat(crd): Add ingress configuration for Gateway and Grafana"`
2. Proceed to Prompt 02: Models Update

