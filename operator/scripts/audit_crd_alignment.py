#!/usr/bin/env python3
"""
CRD-Model Alignment Audit Script.

This script compares the Kubernetes CRD schema with Pydantic models to ensure
perfect alignment between field names, types, defaults, and required fields.
"""

import yaml
import sys
from pathlib import Path
from typing import Any, Dict, List, Set

# Add operator directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from oculus_operator.models import OculusSpec, TenantSpec


def load_crd_schema(crd_path: Path) -> dict:
    """Load CRD schema from YAML file."""
    with open(crd_path) as f:
        docs = list(yaml.safe_load_all(f))
    
    # Find OculusPlatform CRD
    for doc in docs:
        if doc and doc.get("metadata", {}).get("name") == "oculusplatforms.oculus.io":
            return doc["spec"]["versions"][0]["schema"]["openAPIV3Schema"]
    
    raise ValueError("OculusPlatform CRD not found in file")


def load_tenant_crd_schema(crd_path: Path) -> dict:
    """Load Tenant CRD schema from YAML file."""
    with open(crd_path) as f:
        docs = list(yaml.safe_load_all(f))
    
    # Find Tenant CRD
    for doc in docs:
        if doc and doc.get("metadata", {}).get("name") == "tenants.oculus.io":
            return doc["spec"]["versions"][0]["schema"]["openAPIV3Schema"]
    
    raise ValueError("Tenant CRD not found in file")


def get_pydantic_schema(model_class) -> dict:
    """Get JSON Schema from Pydantic model."""
    schema = model_class.model_json_schema()
    # Resolve $ref references inline for easier comparison
    return resolve_refs(schema)


def resolve_refs(schema: dict, root_schema: dict = None) -> dict:
    """Resolve $ref references in JSON schema."""
    if root_schema is None:
        root_schema = schema
    
    if isinstance(schema, dict):
        if "$ref" in schema:
            # Resolve reference
            ref_path = schema["$ref"]
            if ref_path.startswith("#/$defs/"):
                def_name = ref_path.split("/")[-1]
                if "$defs" in root_schema and def_name in root_schema["$defs"]:
                    # Return resolved definition (recursively resolve)
                    resolved = root_schema["$defs"][def_name].copy()
                    return resolve_refs(resolved, root_schema)
            return schema
        else:
            # Recursively resolve nested schemas
            result = {}
            for key, value in schema.items():
                if isinstance(value, dict):
                    result[key] = resolve_refs(value, root_schema)
                elif isinstance(value, list):
                    result[key] = [resolve_refs(item, root_schema) if isinstance(item, dict) else item for item in value]
                else:
                    result[key] = value
            return result
    elif isinstance(schema, list):
        return [resolve_refs(item, root_schema) if isinstance(item, dict) else item for item in schema]
    else:
        return schema


def camel_to_snake(name: str) -> str:
    """Convert camelCase to snake_case."""
    result = []
    for i, char in enumerate(name):
        if char.isupper() and i > 0:
            result.append('_')
            result.append(char.lower())
        else:
            result.append(char.lower())
    return ''.join(result)


def snake_to_camel(name: str) -> str:
    """Convert snake_case to camelCase."""
    components = name.split('_')
    return components[0] + ''.join(x.title() for x in components[1:])


def compare_types(crd_type: Any, pydantic_type: Any) -> bool:
    """Compare CRD and Pydantic types."""
    # Handle None
    if crd_type is None and pydantic_type is None:
        return True
    
    # CRD uses "integer", Pydantic may use "integer" or "number"
    if crd_type == "integer" and pydantic_type in ["integer", "number"]:
        return True
    
    # Both should be the same otherwise
    return crd_type == pydantic_type


def compare_schemas(
    crd_schema: dict,
    pydantic_schema: dict,
    path: str = "",
    crd_required: Set[str] = None,
) -> List[str]:
    """
    Compare CRD and Pydantic schemas, return list of differences.
    
    Args:
        crd_schema: OpenAPI schema from CRD
        pydantic_schema: JSON schema from Pydantic model
        path: Current path in schema (for error reporting)
        crd_required: Set of required field names from CRD
    
    Returns:
        List of difference descriptions
    """
    differences = []
    crd_required = crd_required or set()
    
    # Compare properties
    crd_props = crd_schema.get("properties", {})
    pydantic_props = pydantic_schema.get("properties", {})
    pydantic_required = set(pydantic_schema.get("required", []))
    
    # Create mapping of camelCase to snake_case for Pydantic fields
    # Pydantic schema will have snake_case keys, CRD has camelCase
    pydantic_keys_map = {}
    for key in pydantic_props.keys():
        camel_key = snake_to_camel(key)
        pydantic_keys_map[camel_key] = key
    
    crd_keys = set(crd_props.keys())
    pydantic_camel_keys = set(pydantic_keys_map.keys())
    
    # Check for missing fields
    for key in crd_keys - pydantic_camel_keys:
        differences.append(f"{path}.{key}: In CRD but not in Pydantic model")
    
    for key in pydantic_camel_keys - crd_keys:
        # Skip internal Pydantic fields
        if not key.startswith("_"):
            differences.append(f"{path}.{key}: In Pydantic model but not in CRD")
    
    # Compare common fields
    for crd_key in crd_keys & pydantic_camel_keys:
        crd_field = crd_props[crd_key]
        pydantic_key = pydantic_keys_map[crd_key]
        pydantic_field = pydantic_props[pydantic_key]
        
        field_path = f"{path}.{crd_key}" if path else crd_key
        
        # Compare types (handle anyOf for Optional)
        crd_type = crd_field.get("type")
        pydantic_type = pydantic_field.get("type")
        
        # Pydantic uses anyOf for Optional fields
        pydantic_field_for_nested = pydantic_field
        if "anyOf" in pydantic_field:
            # Extract the non-null type
            for option in pydantic_field["anyOf"]:
                if option.get("type") != "null":
                    pydantic_type = option.get("type")
                    pydantic_field_for_nested = option  # Use this for nested comparison
                    break
        
        # Also handle allOf (used for refs)
        if "allOf" in pydantic_field:
            for option in pydantic_field["allOf"]:
                if "$ref" in option:
                    # Skip ref comparison for now
                    continue
                if "type" in option:
                    pydantic_type = option.get("type")
                    pydantic_field_for_nested = option
                    break
        
        if not compare_types(crd_type, pydantic_type):
            differences.append(
                f"{field_path}: Type mismatch - CRD: {crd_type}, Pydantic: {pydantic_type}"
            )
        
        # Compare defaults (only if both have them)
        crd_default = crd_field.get("default")
        pydantic_default = pydantic_field.get("default")
        
        if crd_default is not None and pydantic_default is not None:
            if crd_default != pydantic_default:
                differences.append(
                    f"{field_path}: Default mismatch - CRD: {crd_default}, Pydantic: {pydantic_default}"
                )
        
        # Check required status
        crd_is_required = crd_key in crd_required
        pydantic_is_required = pydantic_key in pydantic_required
        
        if crd_is_required != pydantic_is_required:
            differences.append(
                f"{field_path}: Required mismatch - CRD: {crd_is_required}, Pydantic: {pydantic_is_required}"
            )
        
        # Recurse for nested objects
        if crd_type == "object" and "properties" in crd_field:
            nested_crd_required = set(crd_field.get("required", []))
            
            # Use the field we extracted from anyOf/allOf
            nested_pydantic_field = pydantic_field_for_nested
            
            if "properties" in nested_pydantic_field:
                nested_diffs = compare_schemas(
                    crd_field,
                    nested_pydantic_field,
                    field_path,
                    nested_crd_required,
                )
                differences.extend(nested_diffs)
    
    return differences


def main():
    """Main audit function."""
    # Determine project root
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent
    
    crd_path = project_root / "helm" / "oculus-operator" / "templates" / "crd.yaml"
    
    if not crd_path.exists():
        print(f"❌ CRD file not found: {crd_path}")
        sys.exit(1)
    
    print("=" * 80)
    print("CRD-Model Alignment Audit")
    print("=" * 80)
    
    # Audit OculusPlatform
    print("\n📋 Auditing OculusPlatform CRD vs OculusSpec model...")
    print("-" * 80)
    
    try:
        crd_schema = load_crd_schema(crd_path)
        oculus_schema = get_pydantic_schema(OculusSpec)
        
        # Get required fields from CRD spec
        crd_spec_required = set(crd_schema.get("properties", {}).get("spec", {}).get("required", []))
        
        differences = compare_schemas(
            crd_schema["properties"]["spec"],
            oculus_schema,
            "spec",
            crd_spec_required,
        )
        
        if differences:
            print(f"⚠️  Found {len(differences)} difference(s):\n")
            for diff in differences:
                print(f"  • {diff}")
        else:
            print("✅ OculusPlatform CRD and OculusSpec are perfectly aligned!")
    
    except Exception as e:
        print(f"❌ Error auditing OculusPlatform: {e}")
        import traceback
        traceback.print_exc()
    
    # Audit Tenant
    print("\n📋 Auditing Tenant CRD vs TenantSpec model...")
    print("-" * 80)
    
    try:
        tenant_crd_schema = load_tenant_crd_schema(crd_path)
        tenant_schema = get_pydantic_schema(TenantSpec)
        
        # Get required fields from Tenant CRD spec
        tenant_crd_spec_required = set(
            tenant_crd_schema.get("properties", {}).get("spec", {}).get("required", [])
        )
        
        tenant_differences = compare_schemas(
            tenant_crd_schema["properties"]["spec"],
            tenant_schema,
            "spec",
            tenant_crd_spec_required,
        )
        
        if tenant_differences:
            print(f"⚠️  Found {len(tenant_differences)} difference(s):\n")
            for diff in tenant_differences:
                print(f"  • {diff}")
        else:
            print("✅ Tenant CRD and TenantSpec are perfectly aligned!")
    
    except Exception as e:
        print(f"❌ Error auditing Tenant: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 80)
    
    # Exit with error if any differences found
    total_diffs = len(differences) + len(tenant_differences)
    if total_diffs > 0:
        print(f"❌ Audit complete: {total_diffs} total difference(s) found")
        sys.exit(1)
    else:
        print("✅ Audit complete: All schemas are aligned!")
        sys.exit(0)


if __name__ == "__main__":
    main()

