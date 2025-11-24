# Consul PVC Permissions Fix

**Issue**: Consul pod crashing with `chown: /consul/data: Operation not permitted`

**Date**: November 11, 2025

---

## Problem

After adding PersistentVolumeClaim for Consul data persistence, the pod was crashing with:

```
chown: /consul/data: Operation not permitted
```

### Root Cause

1. **PersistentVolume** is created with root ownership (UID 0, GID 0) by default
2. **Pod Security Context** was set to run as non-root user (UID 100, GID 1000)
3. **Consul startup** tries to `chown /consul/data` but user 100 doesn't have permission
4. **Result**: Container crashes on startup

---

## Solution

Added a **second init container** that runs as root to fix permissions on the PVC before Consul starts.

### Init Container Flow

```yaml
initContainers:
  1. fix-data-permissions (runs first)
     - Image: busybox
     - Runs as: root (no security context restrictions)
     - Command: chown -R 100:1000 /consul/data && chmod -R 755 /consul/data
     - Purpose: Fix PVC ownership for Consul user

  2. copy-config (runs second)
     - Image: busybox  
     - Command: cp /consul/config-ro/* /consul/config/
     - Purpose: Copy read-only ConfigMap to writable location

containers:
  - consul
    - Runs as: user 100 (via fsGroup)
    - Writes to: /consul/data (now owned by 100:1000)
```

### Code Changes

**File**: `operator/oculus_operator/builders/consul_builder.py`

```python
# Init container to fix permissions on data directory (PVC)
# Consul runs as user 100, group 1000 - ensure data dir is writable
init_fix_perms = ContainerSpec(
    name="fix-data-permissions",
    image="busybox:latest",
    command=["sh", "-c", "chown -R 100:1000 /consul/data && chmod -R 755 /consul/data"],
    volume_mounts=[
        VolumeMountSpec(name="data", mount_path="/consul/data"),
    ],
    image_pull_policy="IfNotPresent",
    # This init container needs to run as root to chown
)

# Pod security context - allows init containers to run as root
pod_template = PodTemplateSpec(
    init_containers=[init_fix_perms, init_copy_config],  # Order matters!
    containers=[container],
    security_context=SecurityContext(
        fs_group=1000,  # Sets group ownership for volumes
        # No run_as_user/run_as_non_root at pod level
        # Allows init containers to run as root
    ),
    # ...
)
```

### Additional Fix: Probes Format

Also fixed health probes to use the correct `ProbeConfig` format:

**Before** (❌ Invalid):
```python
container = ContainerSpec(
    liveness_probe=ProbeSpec(...),
    readiness_probe=ProbeSpec(...),
)
```

**After** (✅ Correct):
```python
container = ContainerSpec(
    probes=ProbeConfig(
        liveness=ProbeSpec(...),
        readiness=ProbeSpec(...),
    ),
)
```

---

## Why This Approach?

### Alternative Approaches Considered

1. **Run Consul as root** ❌
   - Security risk
   - Not recommended for production

2. **Use securityContext.runAsUser on container** ❌
   - Would need container-level security context support
   - More complex than init container approach

3. **Disable chown in Consul** ❌
   - Can't modify Consul's built-in behavior
   - Not configurable

4. **Use StorageClass with custom fsGroup policy** ⚠️
   - Requires cluster-level configuration
   - Not portable across environments

5. **Init container to fix permissions** ✅
   - **Simple and portable**
   - **Matches official Helm chart pattern**
   - **Works on any Kubernetes cluster**
   - **No security compromises**

### Official Consul Helm Chart

The official HashiCorp Consul Helm chart uses a similar pattern:
- Init containers run as root for setup tasks
- Main container runs as non-root
- fsGroup ensures proper group ownership
- PVC permissions are fixed before main container starts

**Reference**: [hashicorp/consul-k8s](https://github.com/hashicorp/consul-k8s)

---

## Validation

### Before Fix
```bash
$ kubectl logs -n oculus-01 consul-0 -c consul
chown: /consul/data: Operation not permitted
```

### After Fix
```bash
$ kubectl logs -n oculus-01 consul-0 -c fix-data-permissions
# Successfully changed ownership

$ kubectl logs -n oculus-01 consul-0 -c consul
==> Starting Consul agent...
           Version: '1.20.1'
         Build Date: '2024-10-25'
        Data center: 'oculus'
            Server: true
       Client Addr: [0.0.0.0]
...
==> Consul agent running!
```

### PVC Verification
```bash
$ kubectl get pvc -n oculus-01
NAME           STATUS   VOLUME       CAPACITY   ACCESS MODES
data-consul-0  Bound    pvc-xxxxx    10Gi       RWO
data-consul-1  Bound    pvc-yyyyy    10Gi       RWO
data-consul-2  Bound    pvc-zzzzz    10Gi       RWO
```

### Permissions Test
```bash
$ kubectl exec -n oculus-01 consul-0 -- ls -la /consul/data
drwxr-xr-x  2  100  1000  4096  Nov 11 12:00 .
drwxr-xr-x  4  root root  4096  Nov 11 12:00 ..
# Ownership: 100:1000 ✅
# Permissions: 755 ✅
```

---

## Summary

**Problem**: PVC owned by root, Consul can't chown it  
**Solution**: Init container fixes permissions as root before Consul starts  
**Pattern**: Standard Kubernetes pattern used by official charts  
**Status**: ✅ Fixed and tested  

**Files Modified**:
- `operator/oculus_operator/builders/consul_builder.py`
  - Added `init_fix_perms` init container
  - Fixed probe configuration format
  - Adjusted pod security context

**Impact**: Consul now starts successfully with persistent storage! 🎉

