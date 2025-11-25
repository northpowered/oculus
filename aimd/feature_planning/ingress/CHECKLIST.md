# Ingress Feature Implementation Checklist

## Phase 1: CRD Updates ✅❌

### Gateway Ingress Enhancement
- [ ] Locate existing `gateway.ingress` section in CRD (line ~380)
- [ ] Add `pathPrefix` field with default `""`
- [ ] Add `pathType` field with enum and default `Prefix`
- [ ] Add `labels` field with `additionalProperties`
- [ ] Verify `annotations` field is properly configured
- [ ] Test CRD validation: `kubectl apply --dry-run=client`
- [ ] Verify YAML syntax with yamllint

### Grafana Ingress Addition
- [ ] Locate grafana section in CRD (after `grafana.hpa`, line ~305)
- [ ] Add complete `ingress` section to grafana properties
- [ ] Set `enabled` default to `false`
- [ ] Add all fields: enabled, className, host, pathPrefix, pathType, tls, annotations, labels
- [ ] Set appropriate defaults for all fields
- [ ] Verify YAML indentation matches existing structure
- [ ] Test CRD validation

### Validation
- [ ] Run yamllint on CRD file
- [ ] Apply CRD with `--dry-run=client`
- [ ] Apply CRD with `--dry-run=server` (if CRD exists)
- [ ] Verify no syntax errors
- [ ] Commit: "feat(crd): Add ingress configuration for Gateway and Grafana"

---

## Phase 2: Pydantic Models Update ✅❌

### New Model Classes
- [ ] Open `operator/oculus_operator/models.py`
- [ ] Add necessary imports (Literal, Optional, Dict, Field, validator)
- [ ] Create `IngressTLSConfig` class
  - [ ] Add `enabled: bool = True`
  - [ ] Add `secretName: Optional[str]`
  - [ ] Add docstrings
  - [ ] Add `Config` class with `extra = "forbid"`
- [ ] Create `IngressConfig` class
  - [ ] Add all fields (enabled, className, host, pathPrefix, pathType, tls, annotations, labels)
  - [ ] Add `@validator` for `pathPrefix` (must start with `/`, not end with `/`)
  - [ ] Add `@validator` for `host` (required if enabled)
  - [ ] Add docstrings
  - [ ] Add `Config` class with `extra = "forbid"`

### Update Existing Models
- [ ] Locate `GatewayConfig` class
- [ ] Add `ingress: Optional[IngressConfig] = None`
- [ ] Verify no conflicts with existing fields
- [ ] Locate `GrafanaConfig` class
- [ ] Add `ingress: Optional[IngressConfig] = None`
- [ ] Verify no conflicts with existing fields

### Unit Tests for Models
- [ ] Create `operator/tests/test_ingress_models.py`
- [ ] Test `IngressConfig` with valid data
- [ ] Test `IngressConfig` path validation (must start with `/`)
- [ ] Test `IngressConfig` path validation (must not end with `/`)
- [ ] Test `IngressConfig` requires host when enabled
- [ ] Test `IngressConfig` allows no host when disabled
- [ ] Test `IngressTLSConfig` basic functionality
- [ ] Test full model with all options
- [ ] Run tests: `pytest operator/tests/test_ingress_models.py -v`
- [ ] Verify all tests pass
- [ ] Commit: "feat(models): Add Ingress configuration models"

---

## Phase 3: Gateway Ingress Builder ✅❌

### Update GatewayBuilder
- [ ] Open `operator/oculus_operator/builders/gateway_builder.py`
- [ ] Locate `build()` method
- [ ] Add ingress generation check after service/configmap
  ```python
  if self.config.ingress and self.config.ingress.enabled:
      ingress = self._build_ingress()
      if ingress:
          resources.append(ingress)
  ```
- [ ] Create `_build_ingress()` method
  - [ ] Check if host is specified, log warning if not
  - [ ] Determine path (pathPrefix or "/")
  - [ ] Build base ingress dict with apiVersion, kind, metadata
  - [ ] Add base labels + component label + custom labels
  - [ ] Add spec with ingressClassName, rules, paths, backend
  - [ ] Set service name and port (80)
  - [ ] Add annotations if provided
  - [ ] Add TLS configuration if enabled
  - [ ] Log ingress creation info
  - [ ] Return ingress dict
- [ ] Add `Optional` import if not present
- [ ] Verify logging is configured

### Unit Tests for Gateway Ingress
- [ ] Create `operator/tests/test_gateway_ingress.py`
- [ ] Test: ingress disabled → no ingress created
- [ ] Test: ingress enabled basic → ingress created with correct structure
- [ ] Test: ingress with TLS → TLS section in spec
- [ ] Test: ingress with custom annotations → annotations present
- [ ] Test: ingress with custom labels → labels present
- [ ] Test: ingress with path prefix → correct path in spec
- [ ] Test: ingress without host → warning logged, no ingress
- [ ] Test: TLS enabled without secretName → warning logged
- [ ] Run tests: `pytest operator/tests/test_gateway_ingress.py -v`
- [ ] Verify all tests pass

### Integration Check
- [ ] Run existing gateway tests: `pytest operator/tests/test_gateway_builder.py`
- [ ] Fix any broken tests
- [ ] Verify no regressions
- [ ] Commit: "feat(gateway): Add Ingress resource generation"

---

## Phase 4: Grafana Ingress Builder ✅❌

### Update GrafanaBuilder
- [ ] Open `operator/oculus_operator/builders/grafana_builder.py`
- [ ] Locate `build()` method
- [ ] Add ingress generation check after service/configmap
  ```python
  if self.config.ingress and self.config.ingress.enabled:
      ingress = self._build_ingress()
      if ingress:
          resources.append(ingress)
  ```

### Implement _build_ingress() Method
- [ ] Create `_build_ingress()` method
- [ ] Check if host is specified
- [ ] Determine path: pathPrefix or "/"
- [ ] Handle NGINX regex pattern for subpath: `/grafana(/|$)(.*)`
- [ ] Build base ingress dict
- [ ] Add labels (base + component + custom)
- [ ] Add spec with ingressClassName, rules, backend
- [ ] Set service port to 3000
- [ ] Prepare annotations dict from config
- [ ] Add NGINX path rewrite annotations if subpath + NGINX:
  - [ ] `nginx.ingress.kubernetes.io/rewrite-target: /$2`
  - [ ] `nginx.ingress.kubernetes.io/configuration-snippet` with redirect
- [ ] Add TLS configuration if enabled
- [ ] Log ingress creation info
- [ ] Return ingress dict

### Update _build_configmap() Method
- [ ] Locate `_build_configmap()` method
- [ ] Add check: if `self.config.ingress and self.config.ingress.pathPrefix`
- [ ] Determine protocol (https if TLS enabled, else http)
- [ ] Build root_url: `{protocol}://{host}{pathPrefix}`
- [ ] Add to grafana.ini:
  ```ini
  [server]
  root_url = {root_url}
  serve_from_sub_path = true
  ```
- [ ] Log subpath configuration info
- [ ] Return updated configmap

### Unit Tests for Grafana Ingress
- [ ] Create `operator/tests/test_grafana_ingress.py`
- [ ] Test: ingress disabled → no ingress created
- [ ] Test: ingress enabled root path → ingress with path "/"
- [ ] Test: ingress with subpath → NGINX regex pattern
- [ ] Test: ingress with subpath → rewrite annotations added
- [ ] Test: configmap with subpath → root_url configured
- [ ] Test: configmap with subpath → serve_from_sub_path = true
- [ ] Test: ingress with TLS → TLS section present
- [ ] Test: ingress with custom annotations → annotations present
- [ ] Test: ingress without host → warning, no ingress
- [ ] Test: Traefik ingress (no auto annotations)
- [ ] Run tests: `pytest operator/tests/test_grafana_ingress.py -v`
- [ ] Verify all tests pass

### Integration Check
- [ ] Run existing grafana tests: `pytest operator/tests/test_grafana_builder.py` (if exists)
- [ ] Fix any broken tests
- [ ] Verify no regressions
- [ ] Commit: "feat(grafana): Add Ingress resource generation with subpath support"

---

## Phase 5: Integration and Testing ✅❌

### Integration Tests
- [ ] Create `operator/tests/test_ingress_integration.py`
- [ ] Test: Full platform with both ingresses enabled
- [ ] Test: Gateway ingress only
- [ ] Test: Grafana ingress only
- [ ] Test: Both ingresses disabled
- [ ] Test: Update ingress configuration
- [ ] Test: Disable then re-enable ingress
- [ ] Run tests: `pytest operator/tests/test_ingress_integration.py -v`

### Full Test Suite
- [ ] Run complete test suite: `pytest operator/tests/ -v`
- [ ] Fix any broken tests
- [ ] Verify code coverage is adequate
- [ ] Check for any skipped tests

### Manual Testing Setup
- [ ] Set up test Kubernetes cluster
- [ ] Install NGINX ingress controller
  ```bash
  kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.8.1/deploy/static/provider/cloud/deploy.yaml
  ```
- [ ] Wait for ingress controller to be ready
- [ ] Create test namespace: `kubectl create ns oculus`
- [ ] Create test TLS secrets
  ```bash
  kubectl create secret tls gateway-tls --cert=cert.pem --key=key.pem -n oculus
  kubectl create secret tls grafana-tls --cert=cert.pem --key=key.pem -n oculus
  ```

### Manual Test: Gateway Ingress (Root Path)
- [ ] Create OculusPlatform with gateway ingress enabled
- [ ] Apply resource: `kubectl apply -f test-platform.yaml`
- [ ] Verify ingress created: `kubectl get ingress -n oculus`
- [ ] Describe ingress: `kubectl describe ingress oculus-gateway-ingress -n oculus`
- [ ] Check ingress status (ADDRESS assigned)
- [ ] Test access (if DNS/hosts configured)
- [ ] Verify TLS works
- [ ] Check logs for errors

### Manual Test: Grafana Ingress (Root Path)
- [ ] Update OculusPlatform with grafana ingress
- [ ] Apply updated resource
- [ ] Verify ingress created: `kubectl get ingress -n oculus`
- [ ] Check ingress configuration
- [ ] Test Grafana UI access
- [ ] Verify login works
- [ ] Check for any UI issues

### Manual Test: Grafana Ingress (Subpath)
- [ ] Update grafana ingress with pathPrefix: "/grafana"
- [ ] Apply updated resource
- [ ] Verify ingress path is correct
- [ ] Verify rewrite annotations present
- [ ] Check grafana configmap for root_url
- [ ] Check grafana configmap for serve_from_sub_path
- [ ] Test Grafana UI at subpath: `http://host/grafana`
- [ ] Verify redirect works: `http://host/grafana` → `http://host/grafana/`
- [ ] Verify all UI links work correctly
- [ ] Verify images/CSS load correctly
- [ ] Test dashboard creation and viewing

### Manual Test: Custom Annotations
- [ ] Add custom annotations to gateway ingress:
  ```yaml
  annotations:
    nginx.ingress.kubernetes.io/proxy-body-size: "100m"
    cert-manager.io/cluster-issuer: "selfsigned"
  ```
- [ ] Apply and verify annotations present
- [ ] Add custom annotations to grafana ingress
- [ ] Verify annotations work as expected

### Manual Test: Labels
- [ ] Add custom labels to ingresses
- [ ] Verify labels are applied
- [ ] Test label selectors

### Manual Test: Traefik Ingress Controller (Optional)
- [ ] Install Traefik ingress controller
- [ ] Update className to "traefik"
- [ ] Test gateway ingress with Traefik
- [ ] Test grafana ingress with Traefik
- [ ] Document any differences

### Documentation of Test Results
- [ ] Document all test scenarios
- [ ] Note any issues found
- [ ] Capture example output
- [ ] Document workarounds if needed
- [ ] Create issue tickets for bugs found
- [ ] Commit: "test(ingress): Add comprehensive integration tests"

---

## Phase 6: Documentation ✅❌

### Update Operator README
- [ ] Open `operator/README.md`
- [ ] Add "Ingress Configuration" section
- [ ] Add brief overview of ingress support
- [ ] Add simple example for gateway ingress
- [ ] Add simple example for grafana ingress
- [ ] Link to detailed guide
- [ ] Update table of contents

### Create Ingress Configuration Guide
- [ ] Create `operator/docs/INGRESS_CONFIGURATION.md`
- [ ] Add overview section
- [ ] Add prerequisites section (ingress controller required)
- [ ] Document gateway ingress configuration
  - [ ] Basic configuration
  - [ ] TLS configuration
  - [ ] Custom annotations
  - [ ] Path prefix (if needed)
- [ ] Document grafana ingress configuration
  - [ ] Root path deployment
  - [ ] Subpath deployment
  - [ ] TLS configuration
  - [ ] Custom annotations
- [ ] Add NGINX-specific examples
- [ ] Add Traefik-specific examples
- [ ] Add cert-manager integration examples
- [ ] Add troubleshooting section
  - [ ] Common issues
  - [ ] Debug commands
  - [ ] Known limitations
- [ ] Add best practices section
- [ ] Add FAQ section

### Create Migration Guide
- [ ] Create `operator/docs/INGRESS_MIGRATION.md`
- [ ] Document migration from manual ingress
- [ ] Provide step-by-step migration process
- [ ] Include before/after examples
- [ ] Document potential issues
- [ ] Add rollback procedure

### Update Helm Chart Documentation
- [ ] Open `helm/oculus-operator/README.md`
- [ ] Add ingress configuration to values documentation
- [ ] Add examples of common configurations
- [ ] Document all parameters

### Create Example Files
- [ ] Create example manifests in appropriate directory
- [ ] Gateway ingress with NGINX
- [ ] Gateway ingress with Traefik
- [ ] Grafana ingress root path
- [ ] Grafana ingress subpath
- [ ] Complete platform with both ingresses
- [ ] With cert-manager annotations

### Update Project Documentation
- [ ] Update main project README if needed
- [ ] Add to feature list
- [ ] Update architecture diagrams if needed

### Review All Documentation
- [ ] Check for spelling/grammar
- [ ] Verify all links work
- [ ] Test all example configurations
- [ ] Ensure consistency across docs
- [ ] Commit: "docs(ingress): Add comprehensive ingress documentation"

---

## Phase 7: Examples ✅❌

### Create Example Directory
- [ ] Create `feature_planning/ingress/examples/` directory (if not exists)

### Gateway Ingress Examples
- [ ] Create `gateway-ingress-nginx.yaml` - Basic NGINX example
- [ ] Create `gateway-ingress-traefik.yaml` - Basic Traefik example
- [ ] Create `gateway-ingress-tls-certmanager.yaml` - With cert-manager

### Grafana Ingress Examples
- [ ] Create `grafana-ingress-nginx.yaml` - Root path
- [ ] Create `grafana-ingress-subpath.yaml` - Subpath deployment
- [ ] Create `grafana-ingress-traefik.yaml` - Traefik example

### Complete Platform Example
- [ ] Create `complete-platform.yaml` - Both ingresses configured
- [ ] Include comments explaining each section
- [ ] Include multiple configuration options (commented out)

### Test All Examples
- [ ] Validate YAML syntax for all examples
- [ ] Test each example can be parsed
- [ ] Verify all examples have proper documentation
- [ ] Commit: "docs(ingress): Add example configurations"

---

## Phase 8: Final Review and Release ✅❌

### Code Review
- [ ] Self-review all code changes
- [ ] Check for code style consistency
- [ ] Verify all docstrings are present
- [ ] Check for commented-out code (remove)
- [ ] Verify imports are organized
- [ ] Check for any TODOs or FIXMEs

### Testing Review
- [ ] Run full test suite one final time
- [ ] Verify test coverage is adequate
- [ ] Check that all new code has tests
- [ ] Review test quality and completeness

### Documentation Review
- [ ] Review all documentation for completeness
- [ ] Check for broken links
- [ ] Verify all examples work
- [ ] Ensure consistency in terminology
- [ ] Check formatting and readability

### Update CHANGELOG
- [ ] Open `operator/CHANGELOG.md`
- [ ] Add new version section
- [ ] Document all new features
- [ ] Document any changes
- [ ] Document any breaking changes
- [ ] Add upgrade instructions if needed

### Create Release Notes
- [ ] Create release notes document
- [ ] Highlight key features
- [ ] Include configuration examples
- [ ] Note any breaking changes
- [ ] Add upgrade instructions
- [ ] Include links to documentation

### Final Validation
- [ ] Build operator image
- [ ] Deploy to test cluster
- [ ] Perform end-to-end validation
- [ ] Verify all features work
- [ ] Check for any last-minute issues

### Git Operations
- [ ] Ensure all changes are committed
- [ ] Push all commits to remote
- [ ] Create pull request (if using PR workflow)
- [ ] Get code review approval
- [ ] Merge to main branch
- [ ] Tag release: `git tag -a v1.x.0 -m "Add Ingress support"`
- [ ] Push tags: `git push origin v1.x.0`

### Post-Release
- [ ] Update GitHub releases with release notes
- [ ] Announce release in appropriate channels
- [ ] Monitor for issues
- [ ] Prepare for hotfixes if needed

---

## Overall Progress Tracking

### Summary Status

**Phase 1: CRD Updates** - ⏳ Not Started / 🔄 In Progress / ✅ Complete  
**Phase 2: Models** - ⏳ Not Started / 🔄 In Progress / ✅ Complete  
**Phase 3: Gateway Ingress** - ⏳ Not Started / 🔄 In Progress / ✅ Complete  
**Phase 4: Grafana Ingress** - ⏳ Not Started / 🔄 In Progress / ✅ Complete  
**Phase 5: Testing** - ⏳ Not Started / 🔄 In Progress / ✅ Complete  
**Phase 6: Documentation** - ⏳ Not Started / 🔄 In Progress / ✅ Complete  
**Phase 7: Examples** - ⏳ Not Started / 🔄 In Progress / ✅ Complete  
**Phase 8: Release** - ⏳ Not Started / 🔄 In Progress / ✅ Complete  

### Key Milestones

- [ ] CRD updated and validated
- [ ] Models implemented and tested
- [ ] Gateway ingress working
- [ ] Grafana ingress working
- [ ] Grafana subpath working
- [ ] All tests passing
- [ ] Documentation complete
- [ ] Examples created
- [ ] Manual testing complete
- [ ] Release tagged

### Blockers and Issues

_(Document any blockers or issues encountered during implementation)_

- Issue #1: _Description_
- Issue #2: _Description_

### Notes

_(Add any additional notes, observations, or decisions made during implementation)_

---

## Quick Reference

### Test Commands
```bash
# Run all tests
pytest operator/tests/ -v

# Run specific test file
pytest operator/tests/test_ingress_models.py -v

# Run with coverage
pytest operator/tests/ --cov=oculus_operator --cov-report=html

# Lint code
flake8 operator/oculus_operator/
black --check operator/oculus_operator/
```

### Validation Commands
```bash
# Validate CRD
kubectl apply --dry-run=client -f helm/oculus-operator/templates/crd.yaml

# Check ingress
kubectl get ingress -n oculus
kubectl describe ingress <name> -n oculus

# Check logs
kubectl logs -n oculus -l app.kubernetes.io/name=oculus-gateway
kubectl logs -n oculus -l app.kubernetes.io/name=oculus-grafana
```

### Common Paths
- CRD: `helm/oculus-operator/templates/crd.yaml`
- Models: `operator/oculus_operator/models.py`
- Gateway Builder: `operator/oculus_operator/builders/gateway_builder.py`
- Grafana Builder: `operator/oculus_operator/builders/grafana_builder.py`
- Tests: `operator/tests/`
- Docs: `operator/docs/`

