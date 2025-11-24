#!/usr/bin/env python3
"""
Test MinIO builder directly to diagnose issues.
"""

import sys
import logging
from pathlib import Path

# Add operator to path
sys.path.insert(0, str(Path(__file__).parent.parent / "operator"))

logging.basicConfig(level=logging.DEBUG)

try:
    from oculus_operator.models import OculusSpec
    from oculus_operator.builders.minio_builder import MinIOBuilder
    import yaml
    
    print("✅ Imports successful")
    
    # Test 1: Simple MinIO enabled
    print("\n" + "="*60)
    print("TEST 1: MinIO Builder with minimal config")
    print("="*60)
    
    minimal_spec = {
        "namespace": "test-ns",
        "storage": {
            "backend": "s3",
            "s3": {
                "endpoint": "minio.test.svc.cluster.local:9000",
                "region": "us-east-1",
                "bucketName": "test-bucket",
                "forcePathStyle": True
            }
        },
        "minio": {
            "enabled": True,
            "replicas": 1
        },
        "mimir": {"enabled": False},
        "loki": {"enabled": False},
        "tempo": {"enabled": False},
        "grafana": {"enabled": False},
        "consul": {"enabled": False},
        "gateway": {"enabled": False}
    }
    
    try:
        spec = OculusSpec(**minimal_spec)
        print(f"✅ Spec validation successful")
        print(f"   MinIO enabled: {spec.minio.enabled}")
        print(f"   MinIO replicas: {spec.minio.replicas}")
        
        builder = MinIOBuilder()
        resources = builder.build_all("test-ns", spec)
        
        print(f"✅ Builder executed successfully")
        print(f"   Generated {len(resources)} resources:")
        for r in resources:
            print(f"     - {r.kind}/{r.metadata.name}")
            
        # Check for required resources
        kinds = {r.kind for r in resources}
        print(f"\n   Resource types generated: {sorted(kinds)}")
        
        if "StatefulSet" in kinds:
            print("   ✅ StatefulSet found")
        else:
            print("   ❌ StatefulSet MISSING!")
            
        if "Service" in kinds:
            print("   ✅ Service found")
        else:
            print("   ❌ Service MISSING!")
            
    except Exception as e:
        print(f"❌ TEST 1 FAILED: {e}")
        import traceback
        traceback.print_exc()
    
    # Test 2: With autoCreateBuckets
    print("\n" + "="*60)
    print("TEST 2: MinIO Builder with autoCreateBuckets")
    print("="*60)
    
    autocreate_spec = minimal_spec.copy()
    autocreate_spec["minio"]["autoCreateBuckets"] = True
    autocreate_spec["mimir"] = {"enabled": True}
    autocreate_spec["loki"] = {"enabled": True}
    
    try:
        spec = OculusSpec(**autocreate_spec)
        print(f"✅ Spec validation successful")
        
        # Check if autoCreateBuckets is recognized
        if hasattr(spec.minio, 'auto_create_buckets'):
            print(f"   autoCreateBuckets: {spec.minio.auto_create_buckets}")
        else:
            print(f"   ⚠️  autoCreateBuckets attribute not found in model")
        
        builder = MinIOBuilder()
        resources = builder.build_all("test-ns", spec)
        
        print(f"✅ Builder executed successfully")
        print(f"   Generated {len(resources)} resources:")
        for r in resources:
            print(f"     - {r.kind}/{r.metadata.name}")
            
        # Check for Job
        kinds = {r.kind for r in resources}
        if "Job" in kinds:
            print("   ✅ Bucket creation Job found")
        else:
            print("   ⚠️  Bucket creation Job not found (might be disabled or no enabled components)")
            
    except Exception as e:
        print(f"❌ TEST 2 FAILED: {e}")
        import traceback
        traceback.print_exc()
    
    # Test 3: With persistence
    print("\n" + "="*60)
    print("TEST 3: MinIO Builder with persistence")
    print("="*60)
    
    persistence_spec = minimal_spec.copy()
    persistence_spec["minio"]["persistence"] = {
        "enabled": True,
        "size": "10Gi",
        "storageClass": "standard"
    }
    
    try:
        spec = OculusSpec(**persistence_spec)
        print(f"✅ Spec validation successful")
        print(f"   Persistence enabled: {spec.minio.persistence.enabled}")
        print(f"   Persistence size: {spec.minio.persistence.size}")
        
        builder = MinIOBuilder()
        resources = builder.build_all("test-ns", spec)
        
        print(f"✅ Builder executed successfully")
        print(f"   Generated {len(resources)} resources")
        
        # Check StatefulSet for PVC
        sts = [r for r in resources if r.kind == "StatefulSet"][0]
        if hasattr(sts.spec, 'volume_claim_templates') and sts.spec.volume_claim_templates:
            print(f"   ✅ PVC templates found: {len(sts.spec.volume_claim_templates)}")
        else:
            print(f"   ⚠️  No PVC templates in StatefulSet")
            
    except Exception as e:
        print(f"❌ TEST 3 FAILED: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*60)
    print("All tests completed!")
    print("="*60)
    
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Make sure you're running this from the correct directory and dependencies are installed")
    sys.exit(1)
except Exception as e:
    print(f"❌ Unexpected error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

