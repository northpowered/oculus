# Oculus Gateway Implementation Checklist

Use this checklist to track progress during implementation.

## Phase 1: Planning ✅ COMPLETE

- [x] Define requirements
- [x] Design architecture
- [x] Create CRD schema
- [x] Write implementation plan
- [x] Create agent prompts
- [x] Create examples

## Phase 2: CRD and Models

### CRD Updates
- [ ] Open `operator/k8s/crd.yaml`
- [ ] Add gateway section to spec
- [ ] Add all required fields
- [ ] Set appropriate defaults
- [ ] Test CRD syntax
- [ ] Apply CRD to test cluster: `kubectl apply -f operator/k8s/crd.yaml`
- [ ] Verify CRD accepted: `kubectl get crd oculusplatforms.oculus.io`

### Pydantic Models
- [ ] Open `operator/src/oculus_operator/models.py`
- [ ] Create GatewayTLSConfig
- [ ] Create GatewayIngressConfig
- [ ] Create GatewayMTLSConfig
- [ ] Create GatewayRateLimitConfig
- [ ] Create GatewayCORSConfig
- [ ] Create GatewayTimeoutConfig
- [ ] Create GatewayRoutingConfig
- [ ] Create GatewayServiceConfig
- [ ] Create GatewayHealthCheckConfig
- [ ] Create GatewayConfig
- [ ] Add gateway field to OculusSpec
- [ ] Add client_auth validator
- [ ] Test model import
- [ ] Test model validation
- [ ] Test serialization

### Base Builder Update
- [ ] Open `operator/src/oculus_operator/builders/base.py`
- [ ] Add gateway case to `_get_component_config`
- [ ] Test import

## Phase 3: Builder and Templates

### Gateway Builder
- [ ] Create `operator/src/oculus_operator/builders/gateway_builder.py`
- [ ] Implement `__init__` method
- [ ] Implement `build_all` method
- [ ] Implement `_build_rbac` method
- [ ] Implement `_build_static_config_map` method
- [ ] Implement `_build_dynamic_config_map` method
- [ ] Implement `_build_deployment` method
- [ ] Implement `_build_service` method
- [ ] Implement `_build_metrics_service` method
- [ ] Implement `_build_ingress` method
- [ ] Implement `_create_container` method
- [ ] Implement `_generate_static_config` method
- [ ] Implement `_generate_dynamic_config` method
- [ ] Test builder instantiation
- [ ] Test resource generation

### Configuration Templates
- [ ] Create `operator/src/oculus_operator/templates/gateway_config.py`
- [ ] Implement TraefikStaticConfigTemplate class
- [ ] Implement `render` method (static)
- [ ] Implement `_build_config` method (static)
- [ ] Implement `_build_entrypoints` method
- [ ] Implement `_build_providers` method
- [ ] Implement `_build_metrics` method
- [ ] Implement `_build_logging` method
- [ ] Implement `_build_tls` method
- [ ] Implement TraefikDynamicConfigTemplate class
- [ ] Implement `render` method (dynamic)
- [ ] Implement `_build_config` method (dynamic)
- [ ] Implement `_build_routers` method
- [ ] Implement `_build_services` method
- [ ] Implement `_build_middlewares` method
- [ ] Test YAML generation
- [ ] Test YAML validity

## Phase 4: Integration

### Image Manager
- [ ] Open `operator/src/oculus_operator/image_manager.py`
- [ ] Add gateway to IMAGE_REPOS
- [ ] Add gateway to DEFAULT_VERSIONS
- [ ] Update `_get_component_config` method
- [ ] Update `get_all_images` method
- [ ] Test gateway image retrieval

### Component Builder
- [ ] Open `operator/src/oculus_operator/builders/component_builder.py`
- [ ] Import GatewayBuilder
- [ ] Add gateway to builders dict
- [ ] Add gateway to build_all method
- [ ] Ensure correct build order
- [ ] Update docstring
- [ ] Test integration

### Update __init__ Files
- [ ] Update `builders/__init__.py`
- [ ] Update `templates/__init__.py`
- [ ] Test imports

### Handler (Optional)
- [ ] Open `operator/src/oculus_operator/oculus_handler.py`
- [ ] Add gateway status tracking
- [ ] Test status updates

## Phase 5: Testing

### Unit Tests
- [ ] Create `operator/tests/test_gateway_builder.py`
- [ ] Test builder initialization
- [ ] Test resource generation (enabled)
- [ ] Test resource generation (disabled)
- [ ] Test RBAC resources
- [ ] Test ConfigMaps
- [ ] Test Deployment
- [ ] Test Services
- [ ] Test Ingress
- [ ] Test mTLS volumes
- [ ] Test labels consistency

### Configuration Tests
- [ ] Create `operator/tests/test_gateway_config.py`
- [ ] Test static config rendering
- [ ] Test dynamic config rendering
- [ ] Test YAML validity
- [ ] Test conditional sections
- [ ] Test component-aware routing
- [ ] Test namespace interpolation

### Integration Tests
- [ ] Create `operator/tests/test_gateway_integration.py`
- [ ] Test ComponentBuilder integration
- [ ] Test build order
- [ ] Test enabled/disabled behavior
- [ ] Test ImageManager integration

### Run Tests
- [ ] Run all gateway tests: `pytest tests/test_gateway_*.py -v`
- [ ] Check coverage: `pytest tests/test_gateway_*.py --cov`
- [ ] Fix failing tests
- [ ] Achieve > 80% coverage

## Phase 6: Documentation

### Main Documentation
- [ ] Create `operator/GATEWAY.md`
- [ ] Add overview section
- [ ] Add architecture section
- [ ] Add configuration reference
- [ ] Add usage examples
- [ ] Add best practices
- [ ] Add monitoring section
- [ ] Add troubleshooting quick tips

### mTLS Setup Guide
- [ ] Create `operator/GATEWAY_MTLS_SETUP.md`
- [ ] Add overview and prerequisites
- [ ] Add step-by-step setup
- [ ] Add certificate generation steps
- [ ] Add secret creation steps
- [ ] Add gateway configuration
- [ ] Add Alloy agent configuration
- [ ] Add verification steps
- [ ] Add troubleshooting

### Troubleshooting Guide
- [ ] Create `operator/GATEWAY_TROUBLESHOOTING.md`
- [ ] Add quick diagnostics
- [ ] Add common issues and solutions
- [ ] Add debugging procedures
- [ ] Add log analysis guide
- [ ] Add performance troubleshooting

### Update Existing Docs
- [ ] Update `operator/README.md`
- [ ] Update `ARCHITECTURE.md`
- [ ] Update `DEPLOYMENT.md`
- [ ] Add links to new docs

### Examples
- [ ] Verify `examples/crd/gateway-examples.yaml` exists
- [ ] Test all examples with --dry-run
- [ ] Verify examples are valid

## Phase 7: Final Validation

### Deployment Testing
- [ ] Deploy to test cluster
- [ ] Verify all resources created
- [ ] Check pod status
- [ ] Check service endpoints
- [ ] Test ingress access

### Functional Testing
- [ ] Test Mimir write path
- [ ] Test Mimir query path
- [ ] Test Loki write path
- [ ] Test Loki query path
- [ ] Test Tempo write path
- [ ] Test Tempo query path
- [ ] Test metrics endpoint
- [ ] Test health endpoints

### mTLS Testing (if enabled)
- [ ] Test with valid client certificate
- [ ] Test with invalid client certificate
- [ ] Test without client certificate
- [ ] Test certificate rotation

### Performance Testing
- [ ] Measure request latency (p50, p99)
- [ ] Test throughput
- [ ] Test HPA scaling
- [ ] Test with high load

### Security Testing
- [ ] Verify TLS configuration
- [ ] Test mTLS authentication
- [ ] Verify RBAC permissions
- [ ] Check for exposed secrets

## Phase 8: Release Preparation

### Code Quality
- [ ] Run linters
- [ ] Fix any linter errors
- [ ] Format code consistently
- [ ] Add docstrings where missing

### Documentation Review
- [ ] Review all documentation
- [ ] Fix typos and errors
- [ ] Verify all links work
- [ ] Test all code examples

### Git
- [ ] Commit all changes
- [ ] Write clear commit messages
- [ ] Create feature branch
- [ ] Push to repository

### Pull Request
- [ ] Create pull request
- [ ] Add description
- [ ] Link to planning docs
- [ ] Request reviews

### Post-Merge
- [ ] Update changelog
- [ ] Tag release
- [ ] Update project documentation
- [ ] Announce feature

## Progress Tracking

**Start Date:** __________

**Target Completion:** __________

**Actual Completion:** __________

**Team Members:**
- [ ] Developer 1: __________
- [ ] Developer 2: __________
- [ ] Reviewer: __________

**Blockers/Issues:**
1. ___________________________________________
2. ___________________________________________
3. ___________________________________________

**Notes:**
___________________________________________
___________________________________________
___________________________________________

---

## Quick Status

| Phase | Status | Completion |
|-------|--------|------------|
| Planning | ✅ Complete | 100% |
| CRD & Models | ⏳ | __% |
| Builder & Templates | ⏳ | __% |
| Integration | ⏳ | __% |
| Testing | ⏳ | __% |
| Documentation | ⏳ | __% |
| Validation | ⏳ | __% |
| Release | ⏳ | __% |

**Overall Progress:** ___%

