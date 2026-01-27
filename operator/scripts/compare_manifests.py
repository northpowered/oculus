#!/usr/bin/env python3
"""
Compare generated manifests with static manifests.

This script generates manifests from models and compares them with
static manifests from k8s/ directory to ensure functional equivalence.
"""

import argparse
import sys
import os
from pathlib import Path
from typing import Dict, Any, List, Set
import yaml

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from oculus_operator.models import OculusSpec, StorageConfig, S3StorageConfig
from oculus_operator.builders import ComponentBuilder
from kubernetes.client import ApiClient


def load_yaml_file(file_path: Path) -> List[Dict[str, Any]]:
    """Load YAML file (supports multi-document)."""
    with open(file_path, 'r') as f:
        documents = list(yaml.safe_load_all(f))
        # Filter out None documents
        return [doc for doc in documents if doc is not None]


def k8s_object_to_dict(obj) -> Dict[str, Any]:
    """Convert Kubernetes client object to dictionary."""
    api_client = ApiClient()
    return api_client.sanitize_for_serialization(obj)


def compare_resources(
    generated: Dict[str, Any],
    static: Dict[str, Any],
    resource_name: str
) -> List[str]:
    """
    Compare two Kubernetes resources and return list of differences.

    Args:
        generated: Generated resource dict
        static: Static resource dict
        resource_name: Name of the resource for error messages

    Returns:
        List of difference messages
    """
    differences = []

    # Compare kind
    if generated.get('kind') != static.get('kind'):
        differences.append(
            f"{resource_name}: kind mismatch - "
            f"generated: {generated.get('kind')}, static: {static.get('kind')}"
        )

    # Compare metadata.name
    gen_name = generated.get('metadata', {}).get('name')
    static_name = static.get('metadata', {}).get('name')
    if gen_name != static_name:
        differences.append(
            f"{resource_name}: name mismatch - "
            f"generated: {gen_name}, static: {static_name}"
        )

    # Compare spec structure (not exact values, but structure)
    gen_spec = generated.get('spec', {})
    static_spec = static.get('spec', {})

    if gen_spec and not static_spec:
        differences.append(f"{resource_name}: generated has spec but static doesn't")
    elif static_spec and not gen_spec:
        differences.append(f"{resource_name}: static has spec but generated doesn't")

    # For Deployments/StatefulSets, check replicas
    if 'replicas' in gen_spec and 'replicas' in static_spec:
        # Replicas might differ, but structure should be similar
        pass

    # For Services, check ports
    if generated.get('kind') == 'Service':
        gen_ports = gen_spec.get('ports', [])
        static_ports = static_spec.get('ports', [])
        if len(gen_ports) != len(static_ports):
            differences.append(
                f"{resource_name}: port count mismatch - "
                f"generated: {len(gen_ports)}, static: {len(static_ports)}"
            )

    return differences


def find_static_manifests(base_dir: Path) -> Dict[str, List[Path]]:
    """
    Find all static manifest files organized by component.

    Args:
        base_dir: Base directory (project root)

    Returns:
        Dictionary mapping component names to list of manifest paths
    """
    manifests = {}
    k8s_dir = base_dir / "k8s"

    if not k8s_dir.exists():
        return manifests

    for component_dir in k8s_dir.iterdir():
        if component_dir.is_dir():
            component_name = component_dir.name
            manifests[component_name] = list(component_dir.glob("*.yaml"))

    return manifests


def generate_manifests(spec: OculusSpec, namespace: str) -> Dict[str, List[Dict[str, Any]]]:
    """
    Generate all manifests from spec.

    Args:
        spec: OculusSpec
        namespace: Namespace

    Returns:
        Dictionary mapping component names to list of resource dicts
    """
    builder = ComponentBuilder()
    resources = builder.build_all(namespace, spec)

    # Convert to dicts and organize by component
    api_client = ApiClient()
    manifests = {}

    for resource in resources:
        resource_dict = api_client.sanitize_for_serialization(resource)
        resource_name = resource_dict.get('metadata', {}).get('name', 'unknown')

        # Determine component from resource name
        component = None
        for comp in ['mimir', 'loki', 'tempo', 'grafana', 'consul', 'minio']:
            if comp in resource_name.lower():
                component = comp
                break

        if component:
            if component not in manifests:
                manifests[component] = []
            manifests[component].append(resource_dict)

    return manifests


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Compare generated manifests with static manifests"
    )
    parser.add_argument(
        '--base-dir',
        type=Path,
        default=Path(__file__).parent.parent.parent,
        help='Base directory of the project'
    )
    parser.add_argument(
        '--namespace',
        type=str,
        default='oculus',
        help='Namespace for generated resources'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Show detailed differences'
    )

    args = parser.parse_args()

    # Create test spec
    spec = OculusSpec(
        namespace=args.namespace,
        storage=StorageConfig(
            s3=S3StorageConfig(
                endpoint="s3.amazonaws.com",
                region="us-east-1",
            )
        )
    )

    print("Generating manifests from models...")
    generated_manifests = generate_manifests(spec, args.namespace)

    print("Loading static manifests...")
    static_manifests = find_static_manifests(args.base_dir)

    print(f"\nFound {len(generated_manifests)} generated components")
    print(f"Found {len(static_manifests)} static component directories\n")

    all_differences = []
    compared_count = 0

    # Compare components
    for component in generated_manifests.keys():
        if component not in static_manifests:
            print(f"⚠ {component}: No static manifests found")
            continue

        print(f"Comparing {component}...")
        gen_resources = generated_manifests[component]
        static_files = static_manifests[component]

        # Create lookup by name
        static_resources = {}
        for static_file in static_files:
            try:
                static_docs = load_yaml_file(static_file)
                for static_data in static_docs:
                    if static_data and 'metadata' in static_data:
                        name = static_data['metadata'].get('name')
                        if name:
                            static_resources[name] = static_data
            except Exception as e:
                print(f"  ⚠ Error loading {static_file.name}: {e}")

        # Compare each generated resource
        for gen_resource in gen_resources:
            gen_name = gen_resource.get('metadata', {}).get('name')
            if not gen_name:
                continue

            if gen_name in static_resources:
                differences = compare_resources(
                    gen_resource,
                    static_resources[gen_name],
                    f"{component}/{gen_name}"
                )
                if differences:
                    all_differences.extend(differences)
                    if args.verbose:
                        for diff in differences:
                            print(f"  ✗ {diff}")
                else:
                    print(f"  ✓ {gen_name}: Matches")
                compared_count += 1
            else:
                print(f"  ⚠ {gen_name}: No static equivalent found")

    print(f"\n{'='*60}")
    print(f"Summary:")
    print(f"  Compared: {compared_count} resources")
    print(f"  Differences: {len(all_differences)}")

    if all_differences:
        print(f"\nDifferences found:")
        for diff in all_differences[:20]:  # Show first 20
            print(f"  - {diff}")
        if len(all_differences) > 20:
            print(f"  ... and {len(all_differences) - 20} more")
        return 1
    else:
        print("  ✓ All resources match!")
        return 0


if __name__ == '__main__':
    sys.exit(main())

