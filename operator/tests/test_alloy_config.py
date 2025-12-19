"""Tests for Alloy River configuration generation."""

import pytest
from oculus_operator.configs.alloy import AlloyRiverConfig


class TestAlloyRiverConfig:
    """Test cases for AlloyRiverConfig."""

    def test_basic_config_generation(self):
        """Test basic configuration generation."""
        config = AlloyRiverConfig(namespace="test-ns", tenant="default")
        river = config.to_river()
        
        assert "test-ns" in river
        assert 'X-Scope-OrgID" = "default"' in river
        assert "prometheus.scrape" in river
        assert "loki.write" in river

    def test_namespace_scoping(self):
        """Test namespace is correctly applied to discovery."""
        config = AlloyRiverConfig(namespace="my-namespace")
        river = config.to_river()
        
        assert 'names = ["my-namespace"]' in river

    def test_custom_tenant(self):
        """Test custom tenant is applied."""
        config = AlloyRiverConfig(namespace="test", tenant="production")
        river = config.to_river()
        
        assert 'X-Scope-OrgID" = "production"' in river

    def test_custom_scrape_interval(self):
        """Test custom scrape interval."""
        config = AlloyRiverConfig(namespace="test", scrape_interval="15s")
        river = config.to_river()
        
        assert 'scrape_interval = "15s"' in river

    def test_metrics_only(self):
        """Test metrics-only configuration."""
        config = AlloyRiverConfig(
            namespace="test",
            metrics_enabled=True,
            logs_enabled=False
        )
        river = config.to_river()
        
        assert "prometheus.scrape" in river
        assert "prometheus.remote_write" in river
        assert "loki.source.kubernetes" not in river
        assert "loki.write" not in river

    def test_logs_only(self):
        """Test logs-only configuration."""
        config = AlloyRiverConfig(
            namespace="test",
            metrics_enabled=False,
            logs_enabled=True
        )
        river = config.to_river()
        
        assert "prometheus.scrape" not in river
        assert "loki.source.kubernetes" in river
        assert "loki.write" in river

    def test_gateway_url(self):
        """Test gateway URL generation (uses service port 80, no explicit port)."""
        config = AlloyRiverConfig(namespace="oculus")
        river = config.to_river()
        
        # Gateway service exposes port 80, so no explicit port in URL
        assert "oculus-gateway.oculus.svc.cluster.local" in river
        assert "oculus-gateway.oculus.svc.cluster.local:8080" not in river

    def test_custom_gateway_url(self):
        """Test custom gateway URL."""
        config = AlloyRiverConfig(
            namespace="test",
            gateway_url="http://custom-gateway:8080"
        )
        river = config.to_river()
        
        assert "custom-gateway:8080" in river

    def test_custom_log_level(self):
        """Test custom log level."""
        config = AlloyRiverConfig(namespace="test", log_level="debug")
        river = config.to_river()
        
        assert 'level  = "debug"' in river

    def test_discovery_components(self):
        """Test discovery includes pods, services, nodes, and ingresses."""
        config = AlloyRiverConfig(namespace="test")
        river = config.to_river()
        
        assert 'discovery.kubernetes "pods"' in river
        assert 'discovery.kubernetes "services"' in river
        assert 'discovery.kubernetes "nodes"' in river
        assert 'discovery.kubernetes "ingresses"' in river

    def test_node_discovery(self):
        """Test node discovery is configured correctly."""
        config = AlloyRiverConfig(namespace="test")
        river = config.to_river()
        
        # Node discovery should be present
        assert 'discovery.kubernetes "nodes"' in river
        assert 'role = "node"' in river
        # Node discovery is cluster-wide (no namespace filter)
        # But we still include nodes section

    def test_ingress_discovery(self):
        """Test ingress discovery is namespace-scoped."""
        config = AlloyRiverConfig(namespace="my-namespace")
        river = config.to_river()
        
        assert 'discovery.kubernetes "ingresses"' in river
        assert 'role = "ingress"' in river
        # Ingress discovery should be namespace-scoped
        assert 'names = ["my-namespace"]' in river

    def test_node_relabeling(self):
        """Test node relabeling rules are present."""
        config = AlloyRiverConfig(namespace="test")
        river = config.to_river()
        
        assert 'discovery.relabel "nodes"' in river
        assert '__meta_kubernetes_node_name' in river
        assert '__meta_kubernetes_node_label_kubernetes_io_hostname' in river
        assert 'kubernetes-nodes' in river

    def test_ingress_relabeling(self):
        """Test ingress relabeling rules are present."""
        config = AlloyRiverConfig(namespace="test")
        river = config.to_river()
        
        assert 'discovery.relabel "ingresses"' in river
        assert '__meta_kubernetes_ingress_name' in river
        assert '__meta_kubernetes_ingress_class_name' in river
        assert '__meta_kubernetes_ingress_host' in river
        assert 'kubernetes-ingresses' in river

    def test_relabeling_rules(self):
        """Test relabeling rules are present."""
        config = AlloyRiverConfig(namespace="test")
        river = config.to_river()
        
        assert "discovery.relabel" in river
        assert "oculus_pods" in river
        assert "__meta_kubernetes_pod_label_app_kubernetes_io_part_of" in river

    def test_header_generation(self):
        """Test configuration header is generated."""
        config = AlloyRiverConfig(namespace="my-namespace", tenant="my-tenant")
        river = config.to_river()
        
        assert "Oculus Self-Monitoring Configuration" in river
        assert "Namespace: my-namespace" in river
        assert "Tenant: my-tenant" in river

