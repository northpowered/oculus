"""Generator for Kubernetes Ingress resources."""

import logging
from typing import Optional
from kubernetes import client
from oculus_operator.generators.base import BaseGenerator
from oculus_operator.k8s_models.ingress import (
    IngressSpec,
    IngressRule,
    IngressPath,
    IngressServiceBackend,
    IngressTLS,
)

logger = logging.getLogger(__name__)


class IngressGenerator(BaseGenerator):
    """Generator for Kubernetes Ingress resources.
    
    Converts IngressSpec Pydantic models to kubernetes.client.V1Ingress objects.
    
    Example:
        generator = IngressGenerator()
        spec = IngressSpec(
            name="my-ingress",
            namespace="default",
            ingress_class_name="nginx",
            rules=[...],
        )
        v1_ingress = generator.generate(spec)
    """

    def generate(self, spec: IngressSpec) -> client.V1Ingress:
        """
        Generate a V1Ingress from IngressSpec.
        
        Args:
            spec: IngressSpec Pydantic model
            
        Returns:
            kubernetes.client.V1Ingress object
        """
        try:
            # Build rules
            rules = self._build_rules(spec.rules)
            
            # Build TLS configuration
            tls = self._build_tls(spec.tls) if spec.tls else None
            
            # Build metadata
            metadata = self.create_metadata(
                name=spec.name,
                namespace=spec.namespace,
                labels=spec.labels,
                annotations=spec.annotations,
            )
            
            # Build ingress spec
            ingress_spec = client.V1IngressSpec(
                ingress_class_name=spec.ingress_class_name,
                rules=rules if rules else None,
                tls=tls,
            )
            
            # Build ingress
            ingress = client.V1Ingress(
                api_version="networking.k8s.io/v1",
                kind="Ingress",
                metadata=metadata,
                spec=ingress_spec,
            )
            
            self.logger.debug(
                f"Generated Ingress {spec.name} in namespace {spec.namespace} "
                f"with {len(spec.rules)} rules"
            )
            
            return ingress
        
        except Exception as e:
            self.logger.error(f"Error generating Ingress {spec.name}: {e}", exc_info=True)
            raise

    def _build_rules(
        self, rules: list[IngressRule]
    ) -> list[client.V1IngressRule]:
        """Build V1IngressRule list from IngressRule specs."""
        v1_rules = []
        
        for rule in rules:
            # Build paths for this rule
            paths = self._build_paths(rule.paths)
            
            # Build HTTP rule
            http = client.V1HTTPIngressRuleValue(paths=paths) if paths else None
            
            # Build rule
            v1_rule = client.V1IngressRule(
                host=rule.host,
                http=http,
            )
            v1_rules.append(v1_rule)
        
        return v1_rules

    def _build_paths(
        self, paths: list[IngressPath]
    ) -> list[client.V1HTTPIngressPath]:
        """Build V1HTTPIngressPath list from IngressPath specs."""
        v1_paths = []
        
        for path in paths:
            # Build backend
            backend = self._build_backend(path.backend)
            
            # Build path
            v1_path = client.V1HTTPIngressPath(
                path=path.path,
                path_type=path.path_type,
                backend=backend,
            )
            v1_paths.append(v1_path)
        
        return v1_paths

    def _build_backend(
        self, backend: IngressServiceBackend
    ) -> client.V1IngressBackend:
        """Build V1IngressBackend from IngressServiceBackend spec."""
        # Build service port
        if backend.port_number:
            service_port = client.V1ServiceBackendPort(
                number=backend.port_number
            )
        elif backend.port_name:
            service_port = client.V1ServiceBackendPort(
                name=backend.port_name
            )
        else:
            raise ValueError(
                f"Backend {backend.name} must have either port_number or port_name"
            )
        
        # Build service reference
        service = client.V1IngressServiceBackend(
            name=backend.name,
            port=service_port,
        )
        
        return client.V1IngressBackend(service=service)

    def _build_tls(
        self, tls_specs: list[IngressTLS]
    ) -> list[client.V1IngressTLS]:
        """Build V1IngressTLS list from IngressTLS specs."""
        v1_tls = []
        
        for tls in tls_specs:
            v1_tls_entry = client.V1IngressTLS(
                hosts=tls.hosts if tls.hosts else None,
                secret_name=tls.secret_name,
            )
            v1_tls.append(v1_tls_entry)
        
        return v1_tls

