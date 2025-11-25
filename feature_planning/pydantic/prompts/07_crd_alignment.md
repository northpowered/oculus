# Prompt 07: CRD-Model Alignment

## Objective

Ensure perfect alignment between the Kubernetes CRD schema (`helm/oculus-operator/templates/crd.yaml`) and the Pydantic models (`oculus_operator/models.py`).

## Context

The CRD defines the schema for OculusPlatform and Tenant resources. The Pydantic models should exactly match this schema to ensure:
1. CRD validation matches Python validation
2. Field names and types are consistent
3. Default values match between CRD and models

## Prerequisites

- Complete Prompts 01-06
- Access to `helm/oculus-operator/templates/crd.yaml`
- Access to `oculus_operator/models.py`

## Current State Analysis

### Known Discrepancies to Fix

1. **Version Defaults**: Check if model defaults match CRD defaults
2. **Field Names**: Ensure camelCase/snake_case mappings are correct
3. **Optional Fields**: Verify nullable fields match
4. **Nested Objects**: Ensure all nested structures align

## Tasks

### Task 1: Audit CRD vs Models

Create a script to compare CRD and model schemas:

```python
# scripts/audit_crd_alignment.py

import yaml
import json
from pathlib import Path
from oculus_operator.models import OculusSpec, TenantSpec


def load_crd_schema(crd_path: Path) -> dict:
    """Load CRD schema from YAML."""
    with open(crd_path) as f:
        docs = list(yaml.safe_load_all(f))
    
    # Find OculusPlatform CRD
    for doc in docs:
        if doc.get("metadata", {}).get("name") == "oculusplatforms.oculus.io":
            return doc["spec"]["versions"][0]["schema"]["openAPIV3Schema"]
    
    raise ValueError("OculusPlatform CRD not found")


def get_pydantic_schema(model_class) -> dict:
    """Get JSON Schema from Pydantic model."""
    return model_class.model_json_schema()


def compare_schemas(crd_schema: dict, pydantic_schema: dict, path: str = "") -> list[str]:
    """Compare CRD and Pydantic schemas, return list of differences."""
    differences = []
    
    # Compare properties
    crd_props = crd_schema.get("properties", {})
    pydantic_props = pydantic_schema.get("properties", {})
    
    # Check for missing fields
    crd_keys = set(crd_props.keys())
    pydantic_keys = set(pydantic_props.keys())
    
    for key in crd_keys - pydantic_keys:
        differences.append(f"{path}.{key}: In CRD but not in Pydantic model")
    
    for key in pydantic_keys - crd_keys:
        differences.append(f"{path}.{key}: In Pydantic model but not in CRD")
    
    # Compare common fields
    for key in crd_keys & pydantic_keys:
        crd_field = crd_props[key]
        pydantic_field = pydantic_props[key]
        
        # Compare types
        crd_type = crd_field.get("type")
        pydantic_type = pydantic_field.get("type")
        
        if crd_type != pydantic_type:
            differences.append(
                f"{path}.{key}: Type mismatch - CRD: {crd_type}, Pydantic: {pydantic_type}"
            )
        
        # Compare defaults
        crd_default = crd_field.get("default")
        pydantic_default = pydantic_field.get("default")
        
        if crd_default != pydantic_default:
            differences.append(
                f"{path}.{key}: Default mismatch - CRD: {crd_default}, Pydantic: {pydantic_default}"
            )
        
        # Recurse for nested objects
        if crd_type == "object":
            nested_diffs = compare_schemas(
                crd_field,
                pydantic_field,
                f"{path}.{key}"
            )
            differences.extend(nested_diffs)
    
    return differences


def main():
    crd_path = Path("helm/oculus-operator/templates/crd.yaml")
    
    print("Loading CRD schema...")
    crd_schema = load_crd_schema(crd_path)
    
    print("Loading Pydantic schemas...")
    oculus_schema = get_pydantic_schema(OculusSpec)
    
    print("\nComparing schemas...")
    differences = compare_schemas(
        crd_schema["properties"]["spec"],
        oculus_schema,
        "spec"
    )
    
    if differences:
        print(f"\nFound {len(differences)} differences:\n")
        for diff in differences:
            print(f"  - {diff}")
    else:
        print("\n✅ Schemas are aligned!")


if __name__ == "__main__":
    main()
```

### Task 2: Generate CRD from Pydantic Models (Optional)

Create a script to generate CRD schema from Pydantic models:

```python
# scripts/generate_crd.py

import json
import yaml
from typing import Any
from oculus_operator.models import OculusSpec, TenantSpec


def pydantic_to_k8s_schema(pydantic_schema: dict) -> dict:
    """Convert Pydantic JSON Schema to Kubernetes CRD schema."""
    k8s_schema = {
        "type": pydantic_schema.get("type", "object"),
    }
    
    # Handle properties
    if "properties" in pydantic_schema:
        k8s_schema["properties"] = {}
        for name, prop in pydantic_schema["properties"].items():
            k8s_schema["properties"][name] = convert_property(prop)
    
    # Handle required
    if "required" in pydantic_schema:
        k8s_schema["required"] = pydantic_schema["required"]
    
    # Handle additionalProperties
    if "additionalProperties" in pydantic_schema:
        k8s_schema["additionalProperties"] = convert_property(
            pydantic_schema["additionalProperties"]
        )
    
    return k8s_schema


def convert_property(prop: dict) -> dict:
    """Convert a single property to K8s format."""
    result = {}
    
    # Handle $ref (Pydantic uses definitions)
    if "$ref" in prop:
        # Resolve reference - simplified for now
        return {"type": "object"}
    
    # Handle anyOf (Pydantic uses this for Optional)
    if "anyOf" in prop:
        # Take the first non-null type
        for option in prop["anyOf"]:
            if option.get("type") != "null":
                return convert_property(option)
        return {"type": "object"}
    
    # Copy type
    if "type" in prop:
        result["type"] = prop["type"]
    
    # Copy description
    if "description" in prop:
        result["description"] = prop["description"]
    
    # Copy default
    if "default" in prop:
        result["default"] = prop["default"]
    
    # Copy enum
    if "enum" in prop:
        result["enum"] = prop["enum"]
    
    # Handle nested objects
    if prop.get("type") == "object" and "properties" in prop:
        result["properties"] = {}
        for name, nested_prop in prop["properties"].items():
            result["properties"][name] = convert_property(nested_prop)
    
    # Handle arrays
    if prop.get("type") == "array" and "items" in prop:
        result["items"] = convert_property(prop["items"])
    
    # Handle numeric constraints
    if "minimum" in prop:
        result["minimum"] = prop["minimum"]
    if "maximum" in prop:
        result["maximum"] = prop["maximum"]
    
    return result


def generate_crd(output_path: str = "generated-crd.yaml"):
    """Generate complete CRD from Pydantic models."""
    oculus_schema = OculusSpec.model_json_schema()
    
    crd = {
        "apiVersion": "apiextensions.k8s.io/v1",
        "kind": "CustomResourceDefinition",
        "metadata": {
            "name": "oculusplatforms.oculus.io"
        },
        "spec": {
            "group": "oculus.io",
            "versions": [{
                "name": "v1",
                "served": True,
                "storage": True,
                "schema": {
                    "openAPIV3Schema": {
                        "type": "object",
                        "properties": {
                            "spec": pydantic_to_k8s_schema(oculus_schema),
                            "status": {
                                "type": "object",
                                "properties": {
                                    "phase": {"type": "string"},
                                    "message": {"type": "string"},
                                    "components": {
                                        "type": "object",
                                        "additionalProperties": {"type": "string"}
                                    },
                                    "observedGeneration": {"type": "integer"}
                                }
                            }
                        }
                    }
                },
                "subresources": {"status": {}}
            }],
            "scope": "Namespaced",
            "names": {
                "plural": "oculusplatforms",
                "singular": "oculusplatform",
                "kind": "OculusPlatform",
                "shortNames": ["oculus", "ocp"]
            }
        }
    }
    
    with open(output_path, "w") as f:
        yaml.dump(crd, f, default_flow_style=False, sort_keys=False)
    
    print(f"Generated CRD written to {output_path}")


if __name__ == "__main__":
    generate_crd()
```

### Task 3: Update Models for Alignment

Based on the audit, update `models.py` to fix discrepancies:

```python
# oculus_operator/models.py (updates)

class ComponentConfig(BaseModel):
    """Component configuration - aligned with CRD."""
    
    model_config = ConfigDict(populate_by_name=True)
    
    enabled: bool = Field(default=True, description="Enable component")
    replicas: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Number of replicas"
    )
    version: Optional[str] = Field(
        None,
        description="Component image version/tag"
    )
    resources: Optional[ResourceConfig] = Field(
        None,
        description="Resource configuration"
    )
    hpa: Optional[HPASpec] = Field(
        None,
        description="Horizontal Pod Autoscaler configuration"
    )
    persistence: Optional[PersistenceConfig] = Field(
        None,
        description="Persistent volume configuration"
    )
    # Added to match CRD
    auto_create_buckets: bool = Field(
        default=True,
        alias="autoCreateBuckets",
        description="Automatically create S3 buckets for enabled components (MinIO only)"
    )


# Ensure version defaults match CRD
class OculusSpec(BaseModel):
    """Oculus platform specification - aligned with CRD."""
    
    # ... existing fields ...
    
    mimir: ComponentConfig = Field(
        default_factory=lambda: ComponentConfig(
            replicas=3,
            version="2.15.0"  # Must match CRD default
        ),
        description="Mimir configuration",
    )
    loki: ComponentConfig = Field(
        default_factory=lambda: ComponentConfig(
            replicas=3,
            version="2.9.0"  # Must match CRD default
        ),
        description="Loki configuration",
    )
    tempo: ComponentConfig = Field(
        default_factory=lambda: ComponentConfig(
            replicas=3,
            version="2.3.0"  # Must match CRD default
        ),
        description="Tempo configuration",
    )
    grafana: GrafanaConfig = Field(
        default_factory=lambda: GrafanaConfig(
            replicas=2,
            version="10.2.0"  # Must match CRD default
        ),
        description="Grafana configuration",
    )
```

### Task 4: Add Serialization Tests

```python
# tests/test_crd_alignment.py

import yaml
import pytest
from pathlib import Path
from oculus_operator.models import OculusSpec, TenantSpec
from oculus_operator.serialization import from_crd_dict, to_crd_dict


class TestCRDAlignment:
    """Tests to ensure models align with CRD schema."""
    
    @pytest.fixture
    def sample_crd_yaml(self) -> str:
        """Sample OculusPlatform CRD YAML."""
        return """
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-platform
  namespace: oculus
spec:
  namespace: oculus
  multitenancy:
    enabled: true
    tenantHeader: X-Scope-OrgID
    defaultTenant: default
    authEnabled: true
  storage:
    backend: s3
    s3:
      endpoint: http://minio:9000
      region: us-east-1
      forcePathStyle: true
      components:
        mimir:
          bucket: mimir-data
        loki:
          bucket: loki-data
        tempo:
          bucket: tempo-data
  mimir:
    enabled: true
    replicas: 3
    version: "2.15.0"
  loki:
    enabled: true
    replicas: 3
    version: "2.9.0"
  tempo:
    enabled: true
    replicas: 3
  grafana:
    enabled: true
    replicas: 2
    ingress:
      enabled: true
      host: grafana.example.com
      className: nginx
  gateway:
    enabled: true
    replicas: 3
"""
    
    def test_parse_crd_yaml(self, sample_crd_yaml):
        """Test that CRD YAML can be parsed into Pydantic model."""
        data = yaml.safe_load(sample_crd_yaml)
        spec = from_crd_dict(OculusSpec, data["spec"])
        
        assert spec.namespace == "oculus"
        assert spec.multitenancy.enabled is True
        assert spec.multitenancy.tenant_header == "X-Scope-OrgID"
        assert spec.mimir.replicas == 3
        assert spec.storage.s3.endpoint == "http://minio:9000"
    
    def test_serialize_to_crd_format(self):
        """Test that model serializes to correct CRD format."""
        spec = OculusSpec(
            namespace="test",
            storage={
                "backend": "s3",
                "s3": {
                    "endpoint": "http://minio:9000",
                    "forcePathStyle": True,
                }
            }
        )
        
        crd_dict = to_crd_dict(spec)
        
        # Check camelCase keys
        assert "forcePathStyle" in crd_dict["storage"]["s3"]
        assert "force_path_style" not in crd_dict["storage"]["s3"]
        assert "tenantHeader" in crd_dict["multitenancy"]
    
    def test_round_trip(self, sample_crd_yaml):
        """Test parse -> serialize -> parse produces same result."""
        data = yaml.safe_load(sample_crd_yaml)
        
        # Parse
        spec1 = from_crd_dict(OculusSpec, data["spec"])
        
        # Serialize
        crd_dict = to_crd_dict(spec1)
        
        # Parse again
        spec2 = from_crd_dict(OculusSpec, crd_dict)
        
        # Compare
        assert spec1.namespace == spec2.namespace
        assert spec1.multitenancy.enabled == spec2.multitenancy.enabled
        assert spec1.mimir.replicas == spec2.mimir.replicas
    
    def test_default_values_match_crd(self):
        """Test that Pydantic defaults match CRD defaults."""
        spec = OculusSpec(
            storage={"s3": {"endpoint": "http://minio:9000"}}
        )
        
        # Check defaults match CRD schema
        assert spec.namespace == "oculus"
        assert spec.multitenancy.enabled is True
        assert spec.multitenancy.tenant_header == "X-Scope-OrgID"
        assert spec.mimir.replicas == 3
        assert spec.loki.replicas == 3
        assert spec.grafana.replicas == 2
```

## Validation Steps

1. **Run Audit Script**:
```bash
python scripts/audit_crd_alignment.py
```

2. **Run Tests**:
```bash
pytest tests/test_crd_alignment.py -v
```

3. **Validate CRD Can Be Applied**:
```bash
kubectl apply --dry-run=client -f helm/oculus-operator/templates/crd.yaml
```

## Expected Outcome

- Zero discrepancies between CRD and Pydantic models
- Round-trip serialization works perfectly
- All tests pass
- Optional: Script to generate CRD from models

## Next Steps

After completing this task:
1. Verify all tests pass
2. Proceed to Prompt 08: Testing

