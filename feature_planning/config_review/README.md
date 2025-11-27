# Configuration Review and Fixes

## Overview

This directory contains the plan and prompts for fixing configuration errors discovered during the `oculus-01` deployment review.

## Deployment Status Summary

| Component | Pods | Status | Root Cause |
|-----------|------|--------|------------|
| **Consul** | 1/1 | ✅ Running | - |
| **Grafana** | 1/1 | ✅ Running | - |
| **MinIO** | 1/1 | ✅ Running | - |
| **Gateway** | 2/2 | ✅ Running | - |
| **Tempo** | 4/4 | ✅ Running | Minor restarts but stable |
| **Mimir** | 0/6 | ❌ CrashLoopBackOff | Configuration schema errors |
| **Loki** | 0/5 | ❌ CrashLoopBackOff | Consul cluster + config issues |

## Root Cause Analysis

### 1. Mimir Configuration Errors (CRITICAL)

**Error Summary:**
```
mimir-distributor: field replication_factor not found in type distributor.RingConfig
mimir-querier: field worker not found in type mimir.Config
mimir-query-frontend: missing address
```

**Root Cause:** The Pydantic models use a generic `MimirRingConfig` for all components, but Mimir 3.0 has different ring schemas per component:

| Component | Ring Config Fields |
|-----------|-------------------|
| Distributor | `kvstore`, `heartbeat_period`, `heartbeat_timeout` ONLY |
| Ingester | All fields including `replication_factor`, `num_tokens`, `final_sleep` |
| Querier | Uses `frontend_worker` NOT `worker` |
| Query-Frontend | Needs proper `frontend_address` configuration |

### 2. Consul Cluster Configuration (CRITICAL)

**Error Summary:**
```
Unexpected response code: 500 (No cluster leader)
```

**Root Cause:** Consul is configured with `bootstrap_expect: 3` but only 1 pod is deployed. This prevents leader election.

### 3. Loki/Tempo Builders Not Migrated (HIGH)

**Issue:** LokiBuilder and TempoBuilder still use legacy f-string templates instead of Pydantic-based renderers, making it harder to maintain and validate configurations.

## Fix Priority

1. **P0 - Critical:** Fix Mimir Pydantic models to match Mimir 3.0 schema
2. **P0 - Critical:** Fix Consul configuration (single-node mode)
3. **P1 - High:** Migrate LokiBuilder to use LokiRenderer
4. **P1 - High:** Migrate TempoBuilder to use TempoRenderer
5. **P2 - Medium:** Validate all configs against official documentation
6. **P3 - Low:** Remove legacy template files

## Documents

| File | Description |
|------|-------------|
| [ERRORS_DETAILED.md](./ERRORS_DETAILED.md) | Detailed error analysis from pod logs |
| [CHECKLIST.md](./CHECKLIST.md) | Implementation checklist |
| [prompts/](./prompts/) | Agent prompts for each fix |

## Prompts for Agents

1. [01_fix_mimir_ring_configs.md](./prompts/01_fix_mimir_ring_configs.md) - Fix Mimir ring configuration schemas
2. [02_fix_mimir_querier_worker.md](./prompts/02_fix_mimir_querier_worker.md) - Fix querier worker → frontend_worker
3. [03_fix_consul_single_node.md](./prompts/03_fix_consul_single_node.md) - Fix Consul for single-node mode
4. [04_migrate_loki_builder.md](./prompts/04_migrate_loki_builder.md) - Migrate LokiBuilder to LokiRenderer
5. [05_migrate_tempo_builder.md](./prompts/05_migrate_tempo_builder.md) - Migrate TempoBuilder to TempoRenderer
6. [06_validate_all_configs.md](./prompts/06_validate_all_configs.md) - Validate against official docs

## Official Documentation References

- [Grafana Mimir Configuration](https://grafana.com/docs/mimir/latest/configure/)
- [Grafana Loki Configuration](https://grafana.com/docs/loki/latest/configure/)
- [Grafana Tempo Configuration](https://grafana.com/docs/tempo/latest/configuration/)
- [HashiCorp Consul Configuration](https://developer.hashicorp.com/consul/docs/agent/config)

## Success Criteria

- [ ] All Mimir pods running without configuration errors
- [ ] All Loki pods running without configuration errors
- [ ] All Tempo pods running without configuration errors
- [ ] All unit tests passing
- [ ] No f-string templates in active use
- [ ] Configurations validated against official documentation

