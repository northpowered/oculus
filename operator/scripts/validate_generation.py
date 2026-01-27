#!/usr/bin/env python3
"""
Validate generated manifests.

This script generates all manifests for a test spec and validates:
- YAML syntax
- Kubernetes resource structure
- Required fields
"""

import argparse
import sys
import os
from pathlib import Path
from typing import Dict, Any, List
import yaml

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from oculus_operator.models import OculusSpec, StorageConfig, S3StorageConfig
from oculus_operator.builders import ComponentBuilder
from kubernetes.client import ApiClient
from kubernetes.client.exceptions import ApiException


def validate_yaml_syntax(yaml_str: str) -> tuple[bool, str]:
    """
    Validate YAML syntax.

    Args:
        yaml_str: YAML string to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        yaml.safe_load(yaml_str)
        return True, ""
    except yaml.YAMLError as e:
        return False, str(e)


def validate_k8s_resource_structure(resource_dict: Dict[str, Any]) -> List[str]:
    """
    Validate Kubernetes resource structure.

    Args:
        resource_dict: Resource dictionary

    Returns:
        List of validation errors
    """
    errors = []

    # Check required top-level fields
    if 'apiVersion' not in resource_dict:
        errors.append("Missing 'apiVersion' field")
    if 'kind' not in resource_dict:
        errors.append("Missing 'kind' field")
    if 'metadata' not in resource_dict:
        errors.append("Missing 'metadata' field")

    # Check metadata
    if 'metadata' in resource_dict:
        metadata = resource_dict['metadata']
        if 'name' not in metadata:
            errors.append("Missing 'metadata.name' field")
        if 'namespace' not in resource_dict.get('metadata', {}):
            errors.append("Missing 'metadata.namespace' field")

    # Validate based on kind
    kind = resource_dict.get('kind')
    if kind == 'Deployment':
        if 'spec' not in resource_dict:
            errors.append("Deployment missing 'spec' field")
        else:
            spec = resource_dict['spec']
            if 'replicas' not in spec:
                errors.append("Deployment spec missing 'replicas'")
            if 'selector' not in spec:
                errors.append("Deployment spec missing 'selector'")
            if 'template' not in spec:
                errors.append("Deployment spec missing 'template'")

    elif kind == 'StatefulSet':
        if 'spec' not in resource_dict:
            errors.append("StatefulSet missing 'spec' field")
        else:
            spec = resource_dict['spec']
            if 'serviceName' not in spec:
                errors.append("StatefulSet spec missing 'serviceName'")
            if 'selector' not in spec:
                errors.append("StatefulSet spec missing 'selector'")
            if 'template' not in spec:
                errors.append("StatefulSet spec missing 'template'")

    elif kind == 'Service':
        if 'spec' not in resource_dict:
            errors.append("Service missing 'spec' field")
        else:
            spec = resource_dict['spec']
            if 'selector' not in spec:
                errors.append("Service spec missing 'selector'")
            if 'ports' not in spec:
                errors.append("Service spec missing 'ports'")

    elif kind == 'ConfigMap':
        if 'data' not in resource_dict:
            errors.append("ConfigMap missing 'data' field")

    return errors


def validate_required_fields(resource_dict: Dict[str, Any], kind: str) -> List[str]:
    """
    Validate required fields for a resource type.

    Args:
        resource_dict: Resource dictionary
        kind: Resource kind

    Returns:
        List of missing required fields
    """
    errors = []

    required_fields = {
        'Deployment': ['spec.template.spec.containers'],
        'StatefulSet': ['spec.template.spec.containers'],
        'Service': ['spec.ports'],
        'ConfigMap': ['data'],
        'ServiceAccount': [],
        'Role': ['rules'],
        'RoleBinding': ['roleRef', 'subjects'],
    }

    if kind in required_fields:
        for field_path in required_fields[kind]:
            parts = field_path.split('.')
            current = resource_dict
            for part in parts:
                if isinstance(current, dict) and part in current:
                    current = current[part]
                else:
                    errors.append(f"Missing required field: {field_path}")
                    break

    return errors


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Validate generated manifests"
    )
    parser.add_argument(
        '--namespace',
        type=str,
        default='test-ns',
        help='Namespace for generated resources'
    )
    parser.add_argument(
        '--output-dir',
        type=Path,
        help='Directory to write validated YAML files'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Show detailed validation results'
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

    print("Generating manifests...")
    builder = ComponentBuilder()
    resources = builder.build_all(args.namespace, spec)

    print(f"Generated {len(resources)} resources\n")

    api_client = ApiClient()
    all_errors = []
    validated_count = 0

    # Validate each resource
    for resource in resources:
        resource_dict = api_client.sanitize_for_serialization(resource)
        resource_name = resource_dict.get('metadata', {}).get('name', 'unknown')
        resource_kind = resource_dict.get('kind', 'Unknown')

        # Convert to YAML and validate syntax
        yaml_str = yaml.dump(resource_dict, default_flow_style=False)
        is_valid, yaml_error = validate_yaml_syntax(yaml_str)

        if not is_valid:
            all_errors.append(f"{resource_kind}/{resource_name}: YAML syntax error - {yaml_error}")
            continue

        # Validate structure
        structure_errors = validate_k8s_resource_structure(resource_dict)
        if structure_errors:
            for error in structure_errors:
                all_errors.append(f"{resource_kind}/{resource_name}: {error}")
            continue

        # Validate required fields
        required_errors = validate_required_fields(resource_dict, resource_kind)
        if required_errors:
            for error in required_errors:
                all_errors.append(f"{resource_kind}/{resource_name}: {error}")
            continue

        validated_count += 1
        if args.verbose:
            print(f"✓ {resource_kind}/{resource_name}: Valid")

        # Write to output directory if specified
        if args.output_dir:
            args.output_dir.mkdir(parents=True, exist_ok=True)
            output_file = args.output_dir / f"{resource_name}.yaml"
            with open(output_file, 'w') as f:
                f.write(yaml_str)

    print(f"\n{'='*60}")
    print(f"Validation Summary:")
    print(f"  Total resources: {len(resources)}")
    print(f"  Validated: {validated_count}")
    print(f"  Errors: {len(all_errors)}")

    if all_errors:
        print(f"\nValidation errors:")
        for error in all_errors[:30]:  # Show first 30
            print(f"  ✗ {error}")
        if len(all_errors) > 30:
            print(f"  ... and {len(all_errors) - 30} more")
        return 1
    else:
        print("  ✓ All resources are valid!")
        if args.output_dir:
            print(f"  ✓ YAML files written to {args.output_dir}")
        return 0


if __name__ == '__main__':
    sys.exit(main())

