"""
Centralized port definitions for Oculus components.

This module provides a single source of truth for all port numbers used
across component builders, gateway configuration, and service definitions.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ComponentPorts:
    """Port configuration for a component."""
    http: int
    grpc: Optional[int] = None
    metrics: Optional[int] = None
    memberlist: Optional[int] = None  # For Hashicorp memberlist gossip protocol


# =============================================================================
# Component Port Definitions
# =============================================================================

# Mimir ports
MIMIR_PORTS = ComponentPorts(
    http=8080,
    grpc=9095,
    memberlist=7946,  # Hashicorp memberlist gossip protocol
)

# Loki ports  
LOKI_PORTS = ComponentPorts(
    http=3100,
    grpc=9096,
    memberlist=7946,  # Hashicorp memberlist gossip protocol
)

# Tempo ports
TEMPO_PORTS = ComponentPorts(
    http=3200,
    grpc=9095,
)

# Grafana ports
GRAFANA_PORTS = ComponentPorts(
    http=3000,
)

# MinIO ports
@dataclass(frozen=True)
class MinIOPorts:
    """MinIO specific ports."""
    api: int = 9000
    console: int = 9001

MINIO_PORTS = MinIOPorts()

# Consul ports
@dataclass(frozen=True)
class ConsulPorts:
    """Consul specific ports."""
    http: int = 8500
    dns: int = 8600
    server: int = 8300
    serf_lan: int = 8301
    serf_wan: int = 8302

CONSUL_PORTS = ConsulPorts()

# Gateway (Traefik) ports
@dataclass(frozen=True)
class GatewayPorts:
    """Gateway (Traefik) specific ports."""
    web: int = 8080        # HTTP entrypoint
    websecure: int = 8443  # HTTPS entrypoint
    metrics: int = 9090    # Prometheus metrics

GATEWAY_PORTS = GatewayPorts()

# Alloy (Self-Monitoring) ports
ALLOY_PORTS = ComponentPorts(
    http=12345,
)


# =============================================================================
# Helper Functions
# =============================================================================

def get_component_http_port(component: str) -> int:
    """
    Get the HTTP port for a component.
    
    Args:
        component: Component name (mimir, loki, tempo, grafana, etc.)
        
    Returns:
        HTTP port number
        
    Raises:
        ValueError: If component is unknown
    """
    ports_map = {
        'mimir': MIMIR_PORTS.http,
        'loki': LOKI_PORTS.http,
        'tempo': TEMPO_PORTS.http,
        'grafana': GRAFANA_PORTS.http,
        'alloy': ALLOY_PORTS.http,
    }
    
    if component not in ports_map:
        raise ValueError(f"Unknown component: {component}")
    
    return ports_map[component]


def get_component_grpc_port(component: str) -> Optional[int]:
    """
    Get the gRPC port for a component.
    
    Args:
        component: Component name (mimir, loki, tempo)
        
    Returns:
        gRPC port number or None if component doesn't have gRPC
    """
    ports_map = {
        'mimir': MIMIR_PORTS.grpc,
        'loki': LOKI_PORTS.grpc,
        'tempo': TEMPO_PORTS.grpc,
    }
    
    return ports_map.get(component)

