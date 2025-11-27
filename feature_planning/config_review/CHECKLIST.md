# Implementation Checklist

## Phase 1: Critical Mimir Fixes

### 1.1 Fix Mimir Ring Configuration Models
- [ ] Create separate ring config classes for different components:
  - [ ] `MimirDistributorRingConfig` - kvstore, heartbeat_period, heartbeat_timeout ONLY
  - [ ] `MimirIngesterRingConfig` - Full ring config with replication_factor, num_tokens, final_sleep
  - [ ] `MimirCompactorShardingRingConfig` - Specific to compactor sharding
  - [ ] `MimirStoreGatewayShardingRingConfig` - Specific to store-gateway sharding
- [ ] Update `configs/mimir/distributor.py` to use `MimirDistributorRingConfig`
- [ ] Update `configs/mimir/common.py` with new ring config classes
- [ ] Verify ingester.py uses correct full ring config
- [ ] Update tests for new ring configurations

### 1.2 Fix Mimir Querier Worker Configuration
- [ ] Rename `MimirWorkerConfig` to `MimirFrontendWorkerConfig`
- [ ] Change YAML field alias from `worker` to `frontend_worker`
- [ ] Update `configs/mimir/querier.py`
- [ ] Update tests for querier configuration

### 1.3 Fix Mimir Query-Frontend Configuration
- [ ] Review query-frontend address requirements
- [ ] Add necessary address configuration fields
- [ ] Verify against Mimir 3.0 documentation
- [ ] Update tests

### 1.4 Run Mimir Tests
- [ ] `pytest tests/test_configs/test_mimir_configs.py -v`
- [ ] `pytest tests/test_configs/test_yaml_comparison.py -v`
- [ ] Verify generated YAML matches expected schema

## Phase 2: Consul Single-Node Fix

### 2.1 Fix Consul Server Configuration
- [ ] Update `configs/consul/server.py` for single-node mode
- [ ] Add option to specify number of expected nodes
- [ ] Update ConsulBuilder to use correct node count
- [ ] Update renderer to generate correct config

### 2.2 Test Consul Configuration
- [ ] Deploy single consul node
- [ ] Verify leader election succeeds
- [ ] Test Mimir/Loki ring registration

## Phase 3: Builder Migration

### 3.1 Migrate LokiBuilder
- [ ] Import `LokiRenderer` in `builders/loki_builder.py`
- [ ] Remove template imports
- [ ] Initialize renderer in `build_all()`
- [ ] Update all `_build_*` methods to use `self.renderer.render()`
- [ ] Update tests for LokiBuilder

### 3.2 Migrate TempoBuilder
- [ ] Import `TempoRenderer` in `builders/tempo_builder.py`
- [ ] Remove template imports
- [ ] Initialize renderer in `build_all()`
- [ ] Update all `_build_*` methods to use `self.renderer.render()`
- [ ] Update tests for TempoBuilder

### 3.3 Migrate GatewayBuilder (if applicable)
- [ ] Review GatewayBuilder current state
- [ ] Import `TraefikRenderer` if not done
- [ ] Update config generation methods

## Phase 4: Validation Against Official Docs

### 4.1 Mimir Configuration Validation
- [ ] Compare generated config with [Mimir 3.0 docs](https://grafana.com/docs/mimir/latest/configure/)
- [ ] Validate all field names
- [ ] Validate all default values
- [ ] Check for deprecated fields

### 4.2 Loki Configuration Validation
- [ ] Compare generated config with [Loki 2.9 docs](https://grafana.com/docs/loki/latest/configure/)
- [ ] Validate all field names
- [ ] Validate all default values
- [ ] Check for deprecated fields

### 4.3 Tempo Configuration Validation
- [ ] Compare generated config with [Tempo 2.6 docs](https://grafana.com/docs/tempo/latest/configuration/)
- [ ] Validate all field names
- [ ] Validate all default values
- [ ] Check for deprecated fields

## Phase 5: Cleanup

### 5.1 Remove Legacy Templates
- [ ] Verify all builders use renderers
- [ ] Delete `templates/mimir_config.py`
- [ ] Delete `templates/loki_config.py`
- [ ] Delete `templates/tempo_config.py`
- [ ] Update `templates/__init__.py`

### 5.2 Update Tests
- [ ] Remove template-based tests
- [ ] Add renderer-based tests
- [ ] Run full test suite

### 5.3 Documentation
- [ ] Update CONFIG_MODELS.md
- [ ] Update RENDERERS.md
- [ ] Update CURRENT_STATUS.md

## Phase 6: Integration Testing

### 6.1 Local Deployment Test
- [ ] Deploy to test cluster
- [ ] Verify all Mimir pods running
- [ ] Verify all Loki pods running
- [ ] Verify all Tempo pods running
- [ ] Verify Consul leader election

### 6.2 Functional Tests
- [ ] Test metrics ingestion (Mimir)
- [ ] Test log ingestion (Loki)
- [ ] Test trace ingestion (Tempo)
- [ ] Verify Grafana datasource connections

---

## Progress Tracking

| Phase | Status | Completion Date |
|-------|--------|-----------------|
| Phase 1 | ⏳ Not Started | - |
| Phase 2 | ⏳ Not Started | - |
| Phase 3 | ⏳ Not Started | - |
| Phase 4 | ⏳ Not Started | - |
| Phase 5 | ⏳ Not Started | - |
| Phase 6 | ⏳ Not Started | - |

