# Prompt 05: Integration Testing and Manual Validation

## Objective

Create integration tests and perform manual validation of the ingress feature with real Kubernetes clusters and ingress controllers.

## Context

Unit tests for individual components are complete. Now we need to:
1. Create integration tests that test the full flow
2. Manually test with real ingress controllers
3. Validate both NGINX and Traefik ingress controllers
4. Test various configuration scenarios

## Files to Create/Modify

1. `operator/tests/test_ingress_integration.py` (new file)
2. Manual test documentation

## Part 1: Integration Tests

### Create Integration Test File

**File**: `operator/tests/test_ingress_integration.py`

```python
"""Integration tests for Ingress feature across Gateway and Grafana"""
import pytest
from oculus_operator.models import (
    OculusPlatformSpec,
    GatewayConfig,
    GrafanaConfig,
    IngressConfig,
    IngressTLSConfig,
    StorageConfig,
    S3Config
)
from oculus_operator.builders.gateway_builder import GatewayBuilder
from oculus_operator.builders.grafana_builder import GrafanaBuilder


@pytest.fixture
def storage_config():
    """Storage configuration for tests"""
    return StorageConfig(
        backend="s3",
        s3=S3Config(
            endpoint="minio.oculus.svc:9000",
            bucketName="oculus",
            accessKeyId="minioadmin",
            secretAccessKey="minioadmin"
        )
    )


class TestBothIngressesEnabled:
    """Tests for platform with both Gateway and Grafana ingresses enabled"""
    
    def test_both_ingresses_created(self, storage_config):
        """Test that both ingresses are created when enabled"""
        gateway_config = GatewayConfig(
            ingress=IngressConfig(
                enabled=True,
                host="gateway.example.com",
                className="nginx"
            )
        )
        grafana_config = GrafanaConfig(
            ingress=IngressConfig(
                enabled=True,
                host="grafana.example.com",
                className="nginx"
            )
        )
        
        gateway_builder = GatewayBuilder(
            "oculus-gateway", "oculus", gateway_config, storage_config
        )
        grafana_builder = GrafanaBuilder(
            "oculus-grafana", "oculus", grafana_config, storage_config
        )
        
        gateway_resources = gateway_builder.build()
        grafana_resources = grafana_builder.build()
        
        gateway_ingresses = [r for r in gateway_resources if r["kind"] == "Ingress"]
        grafana_ingresses = [r for r in grafana_resources if r["kind"] == "Ingress"]
        
        assert len(gateway_ingresses) == 1
        assert len(grafana_ingresses) == 1
        
        # Verify different hosts
        assert gateway_ingresses[0]["spec"]["rules"][0]["host"] == "gateway.example.com"
        assert grafana_ingresses[0]["spec"]["rules"][0]["host"] == "grafana.example.com"
    
    def test_shared_hostname_different_paths(self, storage_config):
        """Test Gateway and Grafana on same host with different paths"""
        gateway_config = GatewayConfig(
            ingress=IngressConfig(
                enabled=True,
                host="oculus.example.com",
                pathPrefix="/api",
                className="nginx"
            )
        )
        grafana_config = GrafanaConfig(
            ingress=IngressConfig(
                enabled=True,
                host="oculus.example.com",
                pathPrefix="/grafana",
                className="nginx"
            )
        )
        
        gateway_builder = GatewayBuilder(
            "oculus-gateway", "oculus", gateway_config, storage_config
        )
        grafana_builder = GrafanaBuilder(
            "oculus-grafana", "oculus", grafana_config, storage_config
        )
        
        gateway_resources = gateway_builder.build()
        grafana_resources = grafana_builder.build()
        
        gateway_ingress = [r for r in gateway_resources if r["kind"] == "Ingress"][0]
        grafana_ingress = [r for r in grafana_resources if r["kind"] == "Ingress"][0]
        
        # Both should have same host
        assert gateway_ingress["spec"]["rules"][0]["host"] == "oculus.example.com"
        assert grafana_ingress["spec"]["rules"][0]["host"] == "oculus.example.com"
        
        # But different paths
        gateway_path = gateway_ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        grafana_path = grafana_ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        assert "/api" in gateway_path
        assert "/grafana" in grafana_path


class TestIngressConfiguration:
    """Tests for various ingress configurations"""
    
    def test_gateway_only(self, storage_config):
        """Test Gateway ingress only"""
        gateway_config = GatewayConfig(
            ingress=IngressConfig(enabled=True, host="gateway.test.com")
        )
        grafana_config = GrafanaConfig(
            ingress=IngressConfig(enabled=False)
        )
        
        gateway_builder = GatewayBuilder(
            "oculus-gateway", "oculus", gateway_config, storage_config
        )
        grafana_builder = GrafanaBuilder(
            "oculus-grafana", "oculus", grafana_config, storage_config
        )
        
        gateway_resources = gateway_builder.build()
        grafana_resources = grafana_builder.build()
        
        gateway_ingresses = [r for r in gateway_resources if r["kind"] == "Ingress"]
        grafana_ingresses = [r for r in grafana_resources if r["kind"] == "Ingress"]
        
        assert len(gateway_ingresses) == 1
        assert len(grafana_ingresses) == 0
    
    def test_grafana_only(self, storage_config):
        """Test Grafana ingress only"""
        gateway_config = GatewayConfig(
            ingress=IngressConfig(enabled=False)
        )
        grafana_config = GrafanaConfig(
            ingress=IngressConfig(enabled=True, host="grafana.test.com")
        )
        
        gateway_builder = GatewayBuilder(
            "oculus-gateway", "oculus", gateway_config, storage_config
        )
        grafana_builder = GrafanaBuilder(
            "oculus-grafana", "oculus", grafana_config, storage_config
        )
        
        gateway_resources = gateway_builder.build()
        grafana_resources = grafana_builder.build()
        
        gateway_ingresses = [r for r in gateway_resources if r["kind"] == "Ingress"]
        grafana_ingresses = [r for r in grafana_resources if r["kind"] == "Ingress"]
        
        assert len(gateway_ingresses) == 0
        assert len(grafana_ingresses) == 1
    
    def test_both_disabled(self, storage_config):
        """Test both ingresses disabled"""
        gateway_config = GatewayConfig(
            ingress=IngressConfig(enabled=False)
        )
        grafana_config = GrafanaConfig(
            ingress=IngressConfig(enabled=False)
        )
        
        gateway_builder = GatewayBuilder(
            "oculus-gateway", "oculus", gateway_config, storage_config
        )
        grafana_builder = GrafanaBuilder(
            "oculus-grafana", "oculus", grafana_config, storage_config
        )
        
        gateway_resources = gateway_builder.build()
        grafana_resources = grafana_builder.build()
        
        gateway_ingresses = [r for r in gateway_resources if r["kind"] == "Ingress"]
        grafana_ingresses = [r for r in grafana_resources if r["kind"] == "Ingress"]
        
        assert len(gateway_ingresses) == 0
        assert len(grafana_ingresses) == 0


class TestTLSConfiguration:
    """Tests for TLS across multiple ingresses"""
    
    def test_both_with_tls_different_secrets(self, storage_config):
        """Test both ingresses with different TLS secrets"""
        gateway_config = GatewayConfig(
            ingress=IngressConfig(
                enabled=True,
                host="gateway.example.com",
                tls=IngressTLSConfig(enabled=True, secretName="gateway-tls")
            )
        )
        grafana_config = GrafanaConfig(
            ingress=IngressConfig(
                enabled=True,
                host="grafana.example.com",
                tls=IngressTLSConfig(enabled=True, secretName="grafana-tls")
            )
        )
        
        gateway_builder = GatewayBuilder(
            "oculus-gateway", "oculus", gateway_config, storage_config
        )
        grafana_builder = GrafanaBuilder(
            "oculus-grafana", "oculus", grafana_config, storage_config
        )
        
        gateway_resources = gateway_builder.build()
        grafana_resources = grafana_builder.build()
        
        gateway_ingress = [r for r in gateway_resources if r["kind"] == "Ingress"][0]
        grafana_ingress = [r for r in grafana_resources if r["kind"] == "Ingress"][0]
        
        # Verify different TLS secrets
        assert gateway_ingress["spec"]["tls"][0]["secretName"] == "gateway-tls"
        assert grafana_ingress["spec"]["tls"][0]["secretName"] == "grafana-tls"
    
    def test_shared_hostname_shared_tls_secret(self, storage_config):
        """Test shared hostname and TLS secret"""
        gateway_config = GatewayConfig(
            ingress=IngressConfig(
                enabled=True,
                host="oculus.example.com",
                pathPrefix="/api",
                tls=IngressTLSConfig(enabled=True, secretName="oculus-tls")
            )
        )
        grafana_config = GrafanaConfig(
            ingress=IngressConfig(
                enabled=True,
                host="oculus.example.com",
                pathPrefix="/grafana",
                tls=IngressTLSConfig(enabled=True, secretName="oculus-tls")
            )
        )
        
        gateway_builder = GatewayBuilder(
            "oculus-gateway", "oculus", gateway_config, storage_config
        )
        grafana_builder = GrafanaBuilder(
            "oculus-grafana", "oculus", grafana_config, storage_config
        )
        
        gateway_resources = gateway_builder.build()
        grafana_resources = grafana_builder.build()
        
        gateway_ingress = [r for r in gateway_resources if r["kind"] == "Ingress"][0]
        grafana_ingress = [r for r in grafana_resources if r["kind"] == "Ingress"][0]
        
        # Both should reference same TLS secret
        assert gateway_ingress["spec"]["tls"][0]["secretName"] == "oculus-tls"
        assert grafana_ingress["spec"]["tls"][0]["secretName"] == "oculus-tls"


class TestIngressControllers:
    """Tests for different ingress controllers"""
    
    def test_nginx_ingress_controller(self, storage_config):
        """Test configuration for NGINX ingress controller"""
        gateway_config = GatewayConfig(
            ingress=IngressConfig(
                enabled=True,
                host="gateway.example.com",
                className="nginx",
                annotations={
                    "nginx.ingress.kubernetes.io/proxy-body-size": "100m"
                }
            )
        )
        
        builder = GatewayBuilder(
            "oculus-gateway", "oculus", gateway_config, storage_config
        )
        resources = builder.build()
        ingress = [r for r in resources if r["kind"] == "Ingress"][0]
        
        assert ingress["spec"]["ingressClassName"] == "nginx"
        assert "nginx.ingress.kubernetes.io/proxy-body-size" in ingress["metadata"]["annotations"]
    
    def test_traefik_ingress_controller(self, storage_config):
        """Test configuration for Traefik ingress controller"""
        gateway_config = GatewayConfig(
            ingress=IngressConfig(
                enabled=True,
                host="gateway.example.com",
                className="traefik",
                annotations={
                    "traefik.ingress.kubernetes.io/router.entrypoints": "websecure"
                }
            )
        )
        
        builder = GatewayBuilder(
            "oculus-gateway", "oculus", gateway_config, storage_config
        )
        resources = builder.build()
        ingress = [r for r in resources if r["kind"] == "Ingress"][0]
        
        assert ingress["spec"]["ingressClassName"] == "traefik"
        assert "traefik.ingress.kubernetes.io/router.entrypoints" in ingress["metadata"]["annotations"]
```

### Run Integration Tests

```bash
cd operator
pytest tests/test_ingress_integration.py -v
```

## Part 2: Manual Testing

### Prerequisites

1. **Kubernetes Cluster**:
```bash
# Verify cluster access
kubectl cluster-info
kubectl get nodes
```

2. **Install NGINX Ingress Controller**:
```bash
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.8.1/deploy/static/provider/cloud/deploy.yaml

# Wait for it to be ready
kubectl wait --namespace ingress-nginx \
  --for=condition=ready pod \
  --selector=app.kubernetes.io/component=controller \
  --timeout=120s
```

3. **Create Namespace**:
```bash
kubectl create namespace oculus
```

4. **Create Test TLS Secrets**:
```bash
# Generate self-signed certificates for testing
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /tmp/tls.key -out /tmp/tls.crt \
  -subj "/CN=*.oculus.test/O=oculus"

# Create secrets
kubectl create secret tls gateway-tls \
  --key /tmp/tls.key \
  --cert /tmp/tls.crt \
  -n oculus

kubectl create secret tls grafana-tls \
  --key /tmp/tls.key \
  --cert /tmp/tls.crt \
  -n oculus
```

### Manual Test Scenarios

#### Scenario 1: Gateway Ingress - Root Path

**Create Test File**: `test-gateway-ingress.yaml`

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-gateway
  namespace: oculus
spec:
  gateway:
    enabled: true
    ingress:
      enabled: true
      host: gateway.oculus.test
      className: nginx
      tls:
        enabled: true
        secretName: gateway-tls
      annotations:
        nginx.ingress.kubernetes.io/proxy-body-size: "100m"
```

**Test Steps**:
```bash
# Apply
kubectl apply -f test-gateway-ingress.yaml

# Verify ingress created
kubectl get ingress -n oculus

# Describe ingress
kubectl describe ingress oculus-gateway-ingress -n oculus

# Check status
kubectl get ingress oculus-gateway-ingress -n oculus -o yaml

# Test (add to /etc/hosts first)
# echo "<INGRESS_IP> gateway.oculus.test" >> /etc/hosts
curl -k https://gateway.oculus.test
```

#### Scenario 2: Grafana Ingress - Root Path

**Create Test File**: `test-grafana-ingress.yaml`

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-grafana
  namespace: oculus
spec:
  grafana:
    enabled: true
    ingress:
      enabled: true
      host: grafana.oculus.test
      className: nginx
      tls:
        enabled: true
        secretName: grafana-tls
```

**Test Steps**:
```bash
# Apply
kubectl apply -f test-grafana-ingress.yaml

# Verify
kubectl get ingress oculus-grafana-ingress -n oculus

# Check Grafana pod
kubectl get pods -n oculus -l app.kubernetes.io/name=grafana

# Test access
# echo "<INGRESS_IP> grafana.oculus.test" >> /etc/hosts
curl -k https://grafana.oculus.test
```

#### Scenario 3: Grafana Ingress - Subpath

**Create Test File**: `test-grafana-subpath.yaml`

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-grafana-subpath
  namespace: oculus
spec:
  grafana:
    enabled: true
    ingress:
      enabled: true
      host: oculus.test
      pathPrefix: /grafana
      className: nginx
      tls:
        enabled: true
        secretName: grafana-tls
```

**Test Steps**:
```bash
# Apply
kubectl apply -f test-grafana-subpath.yaml

# Verify ingress path
kubectl get ingress oculus-grafana-ingress -n oculus -o jsonpath='{.spec.rules[0].http.paths[0].path}'

# Check annotations
kubectl get ingress oculus-grafana-ingress -n oculus -o jsonpath='{.metadata.annotations}'

# Check Grafana ConfigMap
kubectl get configmap oculus-grafana-config -n oculus -o yaml

# Verify root_url and serve_from_sub_path
kubectl get configmap oculus-grafana-config -n oculus -o jsonpath='{.data.grafana\.ini}' | grep -A2 "\[server\]"

# Test access
# echo "<INGRESS_IP> oculus.test" >> /etc/hosts
curl -k https://oculus.test/grafana/
curl -k https://oculus.test/grafana/api/health
```

#### Scenario 4: Both Ingresses - Shared Hostname

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-shared-hostname
  namespace: oculus
spec:
  gateway:
    enabled: true
    ingress:
      enabled: true
      host: oculus.test
      pathPrefix: /api
      className: nginx
      tls:
        enabled: true
        secretName: oculus-tls
  
  grafana:
    enabled: true
    ingress:
      enabled: true
      host: oculus.test
      pathPrefix: /grafana
      className: nginx
      tls:
        enabled: true
        secretName: oculus-tls
```

**Test Steps**:
```bash
# Apply
kubectl apply -f test-shared-hostname.yaml

# Verify both ingresses
kubectl get ingress -n oculus

# Test both endpoints
curl -k https://oculus.test/api/
curl -k https://oculus.test/grafana/
```

### Validation Checklist

- [ ] Gateway ingress created successfully
- [ ] Grafana ingress created successfully  
- [ ] TLS certificates applied correctly
- [ ] Annotations present in ingress resources
- [ ] Labels present in ingress resources
- [ ] Grafana subpath configuration in ConfigMap
- [ ] Ingress has correct backend service reference
- [ ] Ingress has correct port configuration
- [ ] Path prefix works correctly
- [ ] TLS termination works
- [ ] Grafana UI loads at subpath
- [ ] Grafana UI assets load correctly at subpath
- [ ] No browser console errors

### Troubleshooting Commands

```bash
# Check ingress controller logs
kubectl logs -n ingress-nginx -l app.kubernetes.io/component=controller

# Check operator logs
kubectl logs -n oculus-operator -l app.kubernetes.io/name=oculus-operator

# Describe ingress
kubectl describe ingress <name> -n oculus

# Check endpoints
kubectl get endpoints -n oculus

# Check services
kubectl get svc -n oculus

# Port-forward to test service directly
kubectl port-forward -n oculus svc/oculus-grafana 3000:3000
```

## Expected Outcome

- All integration tests pass
- Manual testing successful with NGINX ingress controller
- Both gateway and grafana ingresses work
- Subpath deployment works correctly
- TLS configuration works
- Documentation of test results

## Next Steps

After completing this task:
1. Document any issues found
2. Fix any bugs discovered
3. Update tests if needed
4. Commit: `git commit -m "test(ingress): Add integration tests and manual validation"`
5. Proceed to Prompt 06: Documentation

