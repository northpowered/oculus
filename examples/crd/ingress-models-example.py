#!/usr/bin/env python3
"""
Example: Using Ingress models with OculusPlatform

This example demonstrates how to create OculusPlatform configurations
with ingress support using the new Pydantic models.
"""

from oculus_operator.models import (
    OculusSpec,
    GatewayConfig,
    GrafanaConfig,
    IngressConfig,
    IngressTLSConfig,
    StorageConfig,
    S3StorageConfig
)


def example_gateway_ingress():
    """Example: Gateway with Ingress"""
    print("=" * 60)
    print("Example 1: Gateway with Ingress")
    print("=" * 60)
    
    gateway = GatewayConfig(
        enabled=True,
        replicas=3,
        version="3.0",
        ingress=IngressConfig(
            enabled=True,
            className="nginx",
            host="gateway.oculus.example.com",
            pathPrefix="",  # Root path
            pathType="Prefix",
            tls=IngressTLSConfig(
                enabled=True,
                secretName="gateway-tls"
            ),
            annotations={
                "nginx.ingress.kubernetes.io/ssl-redirect": "true",
                "nginx.ingress.kubernetes.io/proxy-body-size": "100m",
                "cert-manager.io/cluster-issuer": "letsencrypt-prod"
            },
            labels={
                "app.kubernetes.io/component": "gateway-ingress",
                "monitoring": "enabled"
            }
        )
    )
    
    print(f"Gateway Ingress Enabled: {gateway.ingress.enabled}")
    print(f"Host: {gateway.ingress.host}")
    print(f"Path: {gateway.ingress.path_prefix or '/'}")
    print(f"TLS: {gateway.ingress.tls.enabled}")
    print(f"Annotations: {len(gateway.ingress.annotations)}")
    print()


def example_grafana_subpath():
    """Example: Grafana with Subpath Deployment"""
    print("=" * 60)
    print("Example 2: Grafana with Subpath (/grafana)")
    print("=" * 60)
    
    grafana = GrafanaConfig(
        enabled=True,
        replicas=2,
        version="10.2.0",
        ingress=IngressConfig(
            enabled=True,
            className="nginx",
            host="oculus.example.com",
            pathPrefix="/grafana",  # Subpath deployment
            pathType="Prefix",
            tls=IngressTLSConfig(
                enabled=True,
                secretName="oculus-tls"
            ),
            annotations={
                "nginx.ingress.kubernetes.io/ssl-redirect": "true",
                "nginx.ingress.kubernetes.io/rewrite-target": "/$2",
                "nginx.ingress.kubernetes.io/configuration-snippet": 
                    'rewrite ^(/grafana)$ $1/ redirect;'
            }
        )
    )
    
    print(f"Grafana Ingress Enabled: {grafana.ingress.enabled}")
    print(f"Host: {grafana.ingress.host}")
    print(f"Path: {grafana.ingress.path_prefix}")
    print(f"TLS Secret: {grafana.ingress.tls.secret_name}")
    print()


def example_traefik_ingress():
    """Example: Using Traefik Ingress Controller"""
    print("=" * 60)
    print("Example 3: Traefik Ingress Controller")
    print("=" * 60)
    
    gateway = GatewayConfig(
        enabled=True,
        replicas=3,
        ingress=IngressConfig(
            enabled=True,
            className="traefik",
            host="gateway.oculus.example.com",
            tls=IngressTLSConfig(
                enabled=True,
                secretName="gateway-tls"
            ),
            annotations={
                "traefik.ingress.kubernetes.io/router.entrypoints": 
                    "websecure",
                "traefik.ingress.kubernetes.io/router.tls": "true",
                "traefik.ingress.kubernetes.io/router.middlewares": 
                    "default-compress@kubernetescrd"
            }
        )
    )
    
    print(f"Ingress Class: {gateway.ingress.class_name}")
    print(f"Host: {gateway.ingress.host}")
    print(f"Annotations: {gateway.ingress.annotations}")
    print()


def example_disabled_ingress():
    """Example: Disabled Ingress (use LoadBalancer Service)"""
    print("=" * 60)
    print("Example 4: Disabled Ingress")
    print("=" * 60)
    
    grafana = GrafanaConfig(
        enabled=True,
        replicas=2,
        ingress=IngressConfig(
            enabled=False  # Use LoadBalancer or NodePort instead
        )
    )
    
    print(f"Grafana Ingress Enabled: {grafana.ingress.enabled}")
    print("Will use Service type (LoadBalancer/NodePort) for access")
    print()


def example_complete_platform():
    """Example: Complete OculusPlatform with Both Ingresses"""
    print("=" * 60)
    print("Example 5: Complete Platform Configuration")
    print("=" * 60)
    
    spec = OculusSpec(
        namespace="oculus",
        storage=StorageConfig(
            backend="s3",
            s3=S3StorageConfig(
                endpoint="minio.oculus.svc.cluster.local:9000",
                region="us-east-1",
                forcePathStyle=True,
                accessKeyId="minioadmin",
                secretAccessKey="minioadmin"
            )
        ),
        gateway=GatewayConfig(
            enabled=True,
            replicas=3,
            version="3.0",
            ingress=IngressConfig(
                enabled=True,
                className="nginx",
                host="gateway.oculus.example.com",
                tls=IngressTLSConfig(
                    enabled=True,
                    secretName="gateway-tls"
                ),
                annotations={
                    "cert-manager.io/cluster-issuer": "letsencrypt-prod"
                }
            )
        ),
        grafana=GrafanaConfig(
            enabled=True,
            replicas=2,
            version="10.2.0",
            ingress=IngressConfig(
                enabled=True,
                className="nginx",
                host="grafana.oculus.example.com",
                tls=IngressTLSConfig(
                    enabled=True,
                    secretName="grafana-tls"
                ),
                annotations={
                    "cert-manager.io/cluster-issuer": "letsencrypt-prod"
                }
            )
        )
    )
    
    print(f"Namespace: {spec.namespace}")
    print(f"Gateway Ingress: {spec.gateway.ingress.host}")
    print(f"Grafana Ingress: {spec.grafana.ingress.host}")
    
    # Serialize to Kubernetes CRD format (camelCase)
    crd_dict = spec.to_crd_dict()
    print(f"\nCRD Gateway Ingress keys: "
          f"{list(crd_dict['gateway']['ingress'].keys())}")
    print()


def example_validation():
    """Example: Validation Errors"""
    print("=" * 60)
    print("Example 6: Validation")
    print("=" * 60)
    
    # Valid configuration
    try:
        config = IngressConfig(
            enabled=True,
            host="test.com",
            pathPrefix="/api"
        )
        print(f"✓ Valid: host={config.host}, path={config.path_prefix}")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    # Invalid: missing host when enabled
    try:
        config = IngressConfig(enabled=True, host=None)
        print("✗ Should have raised ValidationError")
    except Exception as e:
        print(f"✓ Caught expected error: {str(e)[:50]}...")
    
    # Invalid: path prefix without leading slash
    try:
        config = IngressConfig(
            enabled=True,
            host="test.com",
            pathPrefix="api"  # Missing leading /
        )
        print("✗ Should have raised ValidationError")
    except Exception as e:
        print(f"✓ Caught expected error: {str(e)[:50]}...")
    
    # Invalid: path prefix with trailing slash
    try:
        config = IngressConfig(
            enabled=True,
            host="test.com",
            pathPrefix="/api/"  # Trailing / not allowed
        )
        print("✗ Should have raised ValidationError")
    except Exception as e:
        print(f"✓ Caught expected error: {str(e)[:50]}...")
    
    print()


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("Oculus Ingress Models - Usage Examples")
    print("=" * 60 + "\n")
    
    example_gateway_ingress()
    example_grafana_subpath()
    example_traefik_ingress()
    example_disabled_ingress()
    example_complete_platform()
    example_validation()
    
    print("=" * 60)
    print("All examples completed successfully!")
    print("=" * 60)

