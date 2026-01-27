"""
Orchestrator for all component builders.
"""

import logging
from typing import List, Any, Optional
from oculus_operator.models import OculusSpec
from oculus_operator.builders.mimir_builder import MimirBuilder
from oculus_operator.builders.loki_builder import LokiBuilder
from oculus_operator.builders.tempo_builder import TempoBuilder
from oculus_operator.builders.grafana_builder import GrafanaBuilder
from oculus_operator.builders.consul_builder import ConsulBuilder
from oculus_operator.builders.minio_builder import MinIOBuilder
from oculus_operator.builders.gateway_builder import GatewayBuilder
from oculus_operator.builders.alloy_builder import AlloyBuilder

logger = logging.getLogger(__name__)


class ComponentBuilder:
    """
    Orchestrator that coordinates all component builders.

    This class manages the building of all Kubernetes resources for the
    Oculus platform by delegating to individual component builders.
    """

    def __init__(self):
        """Initialize the component builder orchestrator."""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.builders = {
            'mimir': MimirBuilder(),
            'loki': LokiBuilder(),
            'tempo': TempoBuilder(),
            'grafana': GrafanaBuilder(),
            'consul': ConsulBuilder(),
            'minio': MinIOBuilder(),
            'gateway': GatewayBuilder(),
            'alloy': AlloyBuilder(),
        }

    def build_all(self, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None) -> List[Any]:
        """
        Build all resources for all enabled components.

        Args:
            namespace: Kubernetes namespace
            spec: OculusSpec with platform configuration
            cluster_name: Optional cluster name from OculusPlatform CRD metadata.name.
                          Used for oculus.io/cluster label on all resources.

        Returns:
            List of all Kubernetes client API objects, ordered by dependencies:
            1. Consul (if needed)
            2. MinIO (if enabled)
            3. Mimir, Loki, Tempo (observability components)
            4. Grafana (visualization)
            5. Gateway (entrypoint)
            6. Self-Monitoring/Alloy (observes all components - last)
        """
        all_resources = []
        
        self.logger.info("="*80)
        self.logger.info(f"🚀 Starting resource generation for namespace: {namespace}")
        if cluster_name:
            self.logger.info(f"   Cluster name: {cluster_name}")
        self.logger.info("="*80)

        # Build Consul first (needed by other components)
        if 'consul' in self.builders:
            try:
                self.logger.info("📡 Building Consul (Service Mesh)...")
                consul_resources = self.builders['consul'].build_all(namespace, spec, cluster_name)
                all_resources.extend(consul_resources)
                self.logger.info(f"  ✅ Built {len(consul_resources)} Consul resources")
            except Exception as e:
                self.logger.error(f"  ❌ Error building Consul resources: {e}", exc_info=True)

        # Build MinIO (optional S3 storage)
        if 'minio' in self.builders:
            try:
                self.logger.info("💾 Building MinIO (S3 Storage)...")
                minio_resources = self.builders['minio'].build_all(namespace, spec, cluster_name)
                all_resources.extend(minio_resources)
                self.logger.info(f"  ✅ Built {len(minio_resources)} MinIO resources")
            except Exception as e:
                self.logger.error(f"  ❌ Error building MinIO resources: {e}", exc_info=True)

        # Build observability components (can be built in parallel)
        self.logger.info("📊 Building Observability Stack...")
        for component_name in ['mimir', 'loki', 'tempo']:
            if component_name in self.builders:
                try:
                    component_icon = {'mimir': '📈', 'loki': '📝', 'tempo': '⏱️ '}[component_name]
                    self.logger.info(f"{component_icon} Building {component_name.capitalize()}...")
                    component_resources = self.builders[component_name].build_all(namespace, spec, cluster_name)
                    all_resources.extend(component_resources)
                    self.logger.info(f"  ✅ Built {len(component_resources)} {component_name.capitalize()} resources")
                except Exception as e:
                    self.logger.error(f"  ❌ Error building {component_name.capitalize()} resources: {e}", exc_info=True)

        # Build Grafana (depends on observability components)
        if 'grafana' in self.builders:
            try:
                self.logger.info("📊 Building Grafana (Visualization)...")
                grafana_resources = self.builders['grafana'].build_all(namespace, spec, cluster_name)
                all_resources.extend(grafana_resources)
                self.logger.info(f"  ✅ Built {len(grafana_resources)} Grafana resources")
            except Exception as e:
                self.logger.error(f"  ❌ Error building Grafana resources: {e}", exc_info=True)

        # Build Gateway (entrypoint to all backend services)
        if 'gateway' in self.builders:
            try:
                self.logger.info("🌐 Building Gateway (Ingress)...")
                gateway_resources = self.builders['gateway'].build_all(namespace, spec, cluster_name)
                all_resources.extend(gateway_resources)
                self.logger.info(f"  ✅ Built {len(gateway_resources)} Gateway resources")
            except Exception as e:
                self.logger.error(f"  ❌ Error building Gateway resources: {e}", exc_info=True)

        # Build Self-Monitoring (Alloy) - last, depends on gateway
        if 'alloy' in self.builders:
            try:
                self.logger.info("🔍 Building Self-Monitoring (Alloy)...")
                alloy_resources = self.builders['alloy'].build_all(namespace, spec, cluster_name)
                all_resources.extend(alloy_resources)
                self.logger.info(f"  ✅ Built {len(alloy_resources)} Self-Monitoring resources")
            except Exception as e:
                self.logger.error(f"  ❌ Error building Self-Monitoring resources: {e}", exc_info=True)

        self.logger.info("="*80)
        self.logger.info(f"✨ Total resources built: {len(all_resources)}")
        self.logger.info("="*80)
        return all_resources

    def build_component(self, component_name: str, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None) -> List[Any]:
        """
        Build resources for a specific component.

        Args:
            component_name: Name of the component to build
            namespace: Kubernetes namespace
            spec: OculusSpec with platform configuration
            cluster_name: Optional cluster name from OculusPlatform CRD metadata.name

        Returns:
            List of Kubernetes client API objects for the component
        """
        if component_name not in self.builders:
            self.logger.warning(f"Unknown component: {component_name}")
            return []

        try:
            builder = self.builders[component_name]
            resources = builder.build_all(namespace, spec, cluster_name)
            self.logger.info(f"Built {len(resources)} resources for {component_name}")
            return resources
        except Exception as e:
            self.logger.error(f"Error building {component_name} resources: {e}", exc_info=True)
            return []

