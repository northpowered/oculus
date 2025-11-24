# Agent Prompt: Create Gateway Documentation

## Objective

Create comprehensive documentation for the Oculus Gateway feature, including user guides, configuration references, troubleshooting guides, and examples.

## Context

Documentation should help users understand, configure, and troubleshoot the gateway component. It should follow the existing documentation structure and be accessible to users with varying levels of Kubernetes experience.

## Current State

- Documentation directory: `operator/` (various .md files)
- Existing docs: `README.md`, `ARCHITECTURE.md`, `DEPLOYMENT.md`, etc.
- Examples directory: `examples/crd/`

## Task

Create comprehensive documentation for the gateway feature.

## Requirements

### 1. Create Documentation Files

#### `operator/GATEWAY.md`
Main gateway documentation with:
- Overview and purpose
- Architecture
- Configuration options
- Usage examples
- Best practices

#### `operator/GATEWAY_MTLS_SETUP.md`
mTLS setup guide with:
- Certificate generation
- Secret creation
- Configuration
- Validation
- Troubleshooting

#### `operator/GATEWAY_TROUBLESHOOTING.md`
Troubleshooting guide with:
- Common issues
- Debugging steps
- Log analysis
- Health checks
- Performance issues

#### `examples/crd/gateway-example.yaml`
Example configurations:
- Minimal setup
- Production setup
- mTLS setup
- Custom routing

### 2. Update Existing Documentation

#### Update `operator/README.md`
- Add gateway to features list
- Add gateway to architecture diagram
- Link to GATEWAY.md

#### Update `ARCHITECTURE.md`
- Add gateway component description
- Update data flow diagrams
- Add gateway to deployment order

#### Update `DEPLOYMENT.md`
- Add gateway deployment section
- Add prerequisites
- Add verification steps

## File Templates

### GATEWAY.md Structure

```markdown
# Oculus Gateway

## Overview
Brief description of gateway purpose and role

## Architecture
How gateway fits into Oculus architecture

## Configuration

### Basic Configuration
Minimal config to get started

### Advanced Configuration
All configuration options with descriptions

### mTLS Configuration
How to configure mTLS

### Ingress Configuration
How to configure ingress

## Usage Examples

### Example 1: Basic Setup
### Example 2: Production Setup
### Example 3: mTLS Setup
### Example 4: Custom Rate Limiting

## Best Practices

### Security
### Performance
### High Availability

## Monitoring

### Metrics
### Alerts
### Dashboards

## Troubleshooting

Quick troubleshooting tips, link to detailed guide

## See Also

Links to related documentation
```

### GATEWAY_MTLS_SETUP.md Structure

```markdown
# Gateway mTLS Setup Guide

## Overview
What is mTLS and why use it

## Prerequisites
- Tools needed
- Access requirements
- Knowledge requirements

## Step-by-Step Setup

### Step 1: Generate CA Certificate
### Step 2: Generate Server Certificate
### Step 3: Generate Client Certificates
### Step 4: Create Kubernetes Secrets
### Step 5: Configure Gateway
### Step 6: Configure Alloy Agents
### Step 7: Verify Connection

## Automation

### Using cert-manager
### Using scripts

## Certificate Rotation

### Manual rotation
### Automated rotation

## Troubleshooting

Common mTLS issues and solutions

## Security Best Practices

## See Also
```

### GATEWAY_TROUBLESHOOTING.md Structure

```markdown
# Gateway Troubleshooting Guide

## Quick Diagnostics

### Check Gateway Status
### View Logs
### Test Connectivity

## Common Issues

### Issue 1: Gateway Pods Not Starting
### Issue 2: 502 Bad Gateway Errors
### Issue 3: mTLS Handshake Failures
### Issue 4: Routing Not Working
### Issue 5: High Latency

## Debugging Procedures

### Debugging Routing Issues
### Debugging Backend Connectivity
### Debugging TLS Issues
### Debugging Performance

## Log Analysis

### Understanding Gateway Logs
### Common Error Messages
### Log Levels

## Performance Issues

### High Latency
### High Memory Usage
### High CPU Usage

## Health Checks

### Gateway Health Endpoints
### Backend Health Status

## Support Information

What to include when asking for help
```

## Implementation Steps

### Step 1: Create GATEWAY.md

1. Create file `operator/GATEWAY.md`
2. Add overview section
3. Document all configuration options
4. Add usage examples (copy from CRD_SPEC.md examples)
5. Add best practices
6. Add monitoring section
7. Add links to other docs

Key sections to include:

```markdown
## Configuration Reference

### Gateway Specification

#### Basic Options
- `enabled` (boolean): Enable/disable gateway (default: true)
- `replicas` (integer): Number of replicas (default: 3)
- `version` (string): Traefik version (default: "3.0")

#### Resources
...detailed explanation of resource configuration...

#### HPA
...detailed explanation of HPA configuration...

#### Ingress
...detailed explanation of ingress configuration...

#### mTLS
...detailed explanation of mTLS configuration...

#### Routing
...detailed explanation of routing configuration...

#### Service
...detailed explanation of service configuration...

#### Health Check
...detailed explanation of health check configuration...
```

### Step 2: Create GATEWAY_MTLS_SETUP.md

Complete guide for setting up mTLS:

```markdown
## Step 1: Generate CA Certificate

```bash
# Generate CA private key
openssl genrsa -out ca-key.pem 4096

# Generate CA certificate
openssl req -new -x509 -days 3650 -key ca-key.pem -out ca-cert.pem \
  -subj "/CN=Oculus-CA"
```

## Step 2: Generate Server Certificate

```bash
# Generate server private key
openssl genrsa -out server-key.pem 4096

# Generate CSR
openssl req -new -key server-key.pem -out server.csr \
  -subj "/CN=oculus-gateway.oculus.svc.cluster.local"

# Sign with CA
openssl x509 -req -in server.csr -CA ca-cert.pem -CAkey ca-key.pem \
  -CAcreateserial -out server-cert.pem -days 365
```

...continue with complete steps...
```

### Step 3: Create GATEWAY_TROUBLESHOOTING.md

Detailed troubleshooting guide:

```markdown
## Issue: Gateway Pods Not Starting

### Symptoms
- Pods in `CrashLoopBackOff` or `Error` state
- Events show image pull errors or configuration errors

### Diagnosis
```bash
# Check pod status
kubectl get pods -n oculus -l app=gateway

# Describe pod
kubectl describe pod -n oculus <pod-name>

# Check logs
kubectl logs -n oculus <pod-name>
```

### Solutions
1. **Configuration Error**: Check ConfigMaps are valid
2. **Image Pull Error**: Verify image name and registry access
3. **Resource Limits**: Check resource limits are not too low

...continue with all common issues...
```

### Step 4: Create Example Files

Create `examples/crd/gateway-examples.yaml`:

```yaml
---
# Example 1: Minimal Gateway Configuration
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-minimal
spec:
  storage:
    s3:
      endpoint: http://minio.oculus.svc.cluster.local:9000
      bucketName: oculus-data
  gateway:
    enabled: true
    replicas: 3

---
# Example 2: Production Gateway with HPA
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-production
spec:
  storage:
    s3:
      endpoint: s3.amazonaws.com
      bucketName: oculus-prod-data
  gateway:
    enabled: true
    replicas: 5
    resources:
      requests:
        cpu: 1000m
        memory: 1Gi
      limits:
        cpu: 4000m
        memory: 2Gi
    hpa:
      enabled: true
      minReplicas: 5
      maxReplicas: 20
      targetCpuUtilization: 60
      targetMemoryUtilization: 70
    ingress:
      enabled: true
      className: nginx
      host: oculus.company.com
      tls:
        enabled: true
        secretName: oculus-tls
      annotations:
        cert-manager.io/cluster-issuer: letsencrypt-prod
    service:
      type: LoadBalancer
      externalTrafficPolicy: Local

---
# Example 3: Gateway with mTLS
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-mtls
spec:
  storage:
    s3:
      endpoint: http://minio.oculus.svc.cluster.local:9000
      bucketName: oculus-data
  gateway:
    enabled: true
    replicas: 3
    mtls:
      enabled: true
      caSecretName: oculus-ca
      serverCertSecretName: oculus-server-cert
      clientAuth: RequireAndVerifyClientCert
    ingress:
      enabled: true
      className: nginx
      host: oculus-secure.company.com

---
# Example 4: Gateway with Rate Limiting and CORS
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-with-limits
spec:
  storage:
    s3:
      endpoint: http://minio.oculus.svc.cluster.local:9000
      bucketName: oculus-data
  gateway:
    enabled: true
    replicas: 3
    routing:
      enableCompression: true
      enableAccessLog: true
      rateLimit:
        enabled: true
        average: 1000
        burst: 500
        period: 1s
      cors:
        enabled: true
        allowOrigins:
          - https://grafana.company.com
          - https://app.company.com
        allowMethods:
          - GET
          - POST
        allowHeaders:
          - Content-Type
          - Authorization
          - X-Scope-OrgID
```

### Step 5: Update README.md

Add gateway section:

```markdown
## Features

- **Gateway**: Traefik-based API gateway for unified entrypoint
  - Horizontal scaling with HPA
  - mTLS support for agent authentication
  - Intelligent routing to observability backends
  - Rate limiting and CORS support
  - Metrics exposure
  - See [Gateway Documentation](GATEWAY.md) for details
```

### Step 6: Update ARCHITECTURE.md

Add gateway to component architecture:

```markdown
### 6. Oculus Gateway (API Gateway)

**Architecture Pattern**: Stateless reverse proxy

**Components**:
- **Traefik Proxy**: L7 load balancer and reverse proxy
- **TLS Termination**: Handles TLS/mTLS for external connections
- **Dynamic Routing**: Routes requests to appropriate backends

**Scaling Strategy**:
- Horizontal scaling via HPA
- Stateless design allows unlimited scaling
- Anti-affinity for high availability

**Data Flow**:
```
External Clients → Gateway → Mimir/Loki/Tempo
```
```

### Step 7: Update DEPLOYMENT.md

Add gateway deployment section:

```markdown
## Gateway Deployment

The gateway is deployed automatically with the Oculus platform. It requires:

1. **Backend components** (Mimir, Loki, Tempo) must be deployed first
2. **TLS certificates** (if using mTLS)
3. **Ingress controller** (if using Ingress)

### Verification

```bash
# Check gateway pods
kubectl get pods -n oculus -l app=gateway

# Check gateway service
kubectl get svc -n oculus oculus-gateway

# Test gateway health
kubectl port-forward -n oculus svc/oculus-gateway 8080:80
curl http://localhost:8080/ping
```

For detailed configuration, see [Gateway Documentation](GATEWAY.md).
```

## Validation Checklist

- [ ] GATEWAY.md created with complete reference
- [ ] GATEWAY_MTLS_SETUP.md created with step-by-step guide
- [ ] GATEWAY_TROUBLESHOOTING.md created with solutions
- [ ] gateway-examples.yaml created with all scenarios
- [ ] README.md updated
- [ ] ARCHITECTURE.md updated
- [ ] DEPLOYMENT.md updated
- [ ] All code examples tested
- [ ] All links work
- [ ] Markdown syntax is correct
- [ ] Documentation is clear and comprehensive

## Documentation Review

Before finalizing, review documentation for:

1. **Clarity**: Is it easy to understand?
2. **Completeness**: Are all features documented?
3. **Accuracy**: Are code examples correct?
4. **Consistency**: Does it match existing docs style?
5. **Navigation**: Are cross-links working?

## Testing Documentation

Test all examples:

```bash
# Test example configurations
kubectl apply -f examples/crd/gateway-examples.yaml --dry-run=client

# Verify YAML is valid
yamllint examples/crd/gateway-examples.yaml

# Test mTLS setup commands
bash -n docs/scripts/generate-mtls-certs.sh
```

## Expected Output

Users should be able to:
1. Understand what the gateway is and why to use it
2. Configure gateway for their needs
3. Set up mTLS following the guide
4. Troubleshoot issues using the troubleshooting guide
5. Find relevant examples for their use case

## Next Steps

After completing documentation:
1. Have documentation reviewed
2. Test all examples
3. Gather user feedback
4. Update based on feedback
5. Feature is complete!

## References

- Existing operator docs: `operator/README.md`, `ARCHITECTURE.md`
- Traefik docs: https://doc.traefik.io/traefik/
- mTLS best practices: https://www.cloudflare.com/learning/access-management/what-is-mutual-tls/

