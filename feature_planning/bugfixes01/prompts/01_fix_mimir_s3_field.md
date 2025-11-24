# Prompt 01: Fix Mimir S3 Field Naming

## Context
All Mimir components are failing to start with a configuration parsing error. The error indicates that Mimir's S3 configuration expects `s3forcepathstyle` (without underscores) but the operator is generating configs with `s3_force_path_style` (with underscores).

## Error Details

### Example Error Log
```
error loading config from /etc/mimir/mimir.yaml: Error parsing config file: 
can't unmarshal common config: key "blocks_storage": yaml: unmarshal errors:
  line 33: field s3_force_path_style not found in type s3.Config
```

### Affected Components
- mimir-compactor-0
- mimir-distributor
- mimir-ingester
- mimir-querier
- mimir-query-frontend
- mimir-store-gateway

### Current Status
All 6 Mimir components are in CrashLoopBackOff state due to this configuration error.

## Task

### Objective
Revert the Mimir S3 configuration to use `s3forcepathstyle` (without underscores) instead of `s3_force_path_style` (with underscores).

### File to Modify
`operator/oculus_operator/templates/mimir_config.py`

### Changes Required

Find all occurrences of `s3_force_path_style` in the Mimir configuration templates and replace them with `s3forcepathstyle`.

**Expected Locations:**
1. `MimirDistributorConfig` class - `common.blocks_storage.s3`
2. `MimirIngesterConfig` class - `common.blocks_storage.s3`
3. `MimirQuerierConfig` class - `common.blocks_storage.s3`
4. `MimirQueryFrontendConfig` class - `common.blocks_storage.s3`
5. `MimirStoreGatewayConfig` class - `common.blocks_storage.s3` and `common.ruler_storage.s3`
6. `MimirCompactorConfig` class - `common.blocks_storage.s3` and `common.alertmanager_storage.s3`

### Example Change

**Before (❌ Incorrect):**
```python
config = f"""
common:
  storage:
    backend: s3
    s3:
      endpoint: ${{S3_ENDPOINT}}
      region: ${{S3_REGION:-{s3_region}}}
      bucket_name: ${{MIMIR_BUCKET_NAME:-{bucket_name}}}
      s3_force_path_style: ${{S3_FORCE_PATH_STYLE:-{s3_force_path_style}}}
"""
```

**After (✅ Correct):**
```python
config = f"""
common:
  storage:
    backend: s3
    s3:
      endpoint: ${{S3_ENDPOINT}}
      region: ${{S3_REGION:-{s3_region}}}
      bucket_name: ${{MIMIR_BUCKET_NAME:-{bucket_name}}}
      s3forcepathstyle: ${{S3_FORCE_PATH_STYLE:-{s3_force_path_style}}}
"""
```

**Key Change:** `s3_force_path_style` → `s3forcepathstyle`

### Important Notes

1. **Only change the field name in the YAML config**, not the environment variable name `S3_FORCE_PATH_STYLE`
2. **Do NOT change the Python variable name** `s3_force_path_style`
3. **Only change the actual YAML field** that appears in the config string

### Implementation Steps

1. Open `operator/oculus_operator/templates/mimir_config.py`
2. Use search and replace to find all occurrences of `s3_force_path_style:` (with colon)
3. Replace with `s3forcepathstyle:` (without underscores)
4. Verify the change was made in all 6 config classes
5. Run linter to ensure no syntax errors: `cd operator && poetry run ruff check oculus_operator/templates/mimir_config.py`
6. Commit the change

### Verification

After making the change, verify the file:

```bash
cd /Users/northpowered/projects/oculus/operator
grep -n "s3forcepathstyle" oculus_operator/templates/mimir_config.py
```

Expected output: Should show 6-8 occurrences (depending on how many S3 storage blocks there are)

```bash
grep -n "s3_force_path_style:" oculus_operator/templates/mimir_config.py
```

Expected output: Should return nothing (no matches)

### Testing Plan

After the fix is applied and the operator is rebuilt:

1. **Rebuild the operator:**
   ```bash
   cd /Users/northpowered/projects/oculus/operator
   docker build -t northpowered/oculus-operator:latest .
   ```

2. **Restart the operator:**
   ```bash
   kubectl rollout restart deployment oculus-operator -n oculus-operator
   kubectl wait --for=condition=available --timeout=60s deployment/oculus-operator -n oculus-operator
   ```

3. **Delete and recreate the OculusPlatform:**
   ```bash
   kubectl delete oculusplatform oculus-local -n oculus-01
   kubectl apply -f /Users/northpowered/projects/oculus/examples/tests/oculus-platform.yaml
   ```

4. **Monitor Mimir pod status:**
   ```bash
   watch -n 2 'kubectl get pods -n oculus-01 | grep mimir'
   ```

5. **Check Mimir logs for success:**
   ```bash
   kubectl logs -n oculus-01 mimir-distributor-<pod-id> --tail=20
   kubectl logs -n oculus-01 mimir-compactor-0 --tail=20
   ```

### Success Criteria

✅ **Phase 1 Complete when:**
- All Mimir pods transition to `Running` state
- No `field s3_force_path_style not found` errors in logs
- Mimir components successfully parse their configuration files
- Mimir pods show log messages indicating successful module initialization

### Failure Indicators

❌ **If you see:**
- Continued CrashLoopBackOff on Mimir pods
- Same configuration parsing errors
- New errors related to S3 field naming

**Action:** Double-check that all occurrences were replaced and the operator was properly rebuilt and redeployed.

## Related Documentation

- [Mimir S3 Configuration](https://grafana.com/docs/mimir/latest/configure/configure-s3-object-storage/)
- [Mimir Configuration Reference](https://grafana.com/docs/mimir/latest/references/configuration-parameters/)

## Next Steps

After successfully completing this fix, proceed to:
- `02_fix_tempo_dns.md` - Fix Tempo MinIO DNS resolution

