# GitHub Issues Template for Oculus Operator Improvements

This document provides templates for creating GitHub issues for each improvement area. Copy the relevant template and customize as needed.

---

## Template: Performance Optimization

```markdown
## 🚀 [Performance] Parallel Resource Application

### Description
Implement parallel resource application to reduce deployment time by 60-80%.

### Current Behavior
Resources are applied sequentially, causing slow deployments for platforms with many components.

### Proposed Solution
- Implement async resource application using asyncio
- Build dependency graph to determine parallel-safe operations
- Apply independent resources concurrently
- Maintain ordering for dependent resources

### Requirements
1. Create resource dependency graph builder
2. Implement async resource application
3. Add concurrent application metrics
4. Configure max_concurrent_applications (default: 10)
5. Ensure thread-safety for Kubernetes client operations
6. Update tests to verify parallel application behavior

### Files to Modify
- `operator/src/oculus_operator/resource_applier.py`
- `operator/tests/test_resource_applier.py`

### Deliverables
- [ ] Parallel resource application implementation
- [ ] Dependency graph builder
- [ ] Performance benchmarks showing improvement
- [ ] Updated tests with async support

### Metrics
- Current deployment time: ___ seconds
- Target deployment time: ___ seconds (70% faster)
- Measure: time from `deploy_all_resources()` start to completion

### Priority
- [x] HIGH
- [ ] MEDIUM  
- [ ] LOW

### Phase
- [x] Phase 1
- [ ] Phase 2
- [ ] Phase 3
- [ ] Phase 4

### Agent Prompt Reference
See IMPROVEMENT_PLAN.md, Section 1.1

### Related Issues
- #___ (if any)

### Labels
`enhancement`, `performance`, `phase-1`, `high-priority`
```

---

## Template: Error Handling

```markdown
## 🛡️ [Resilience] Enhanced Error Handling Framework

### Description
Create comprehensive error handling framework with custom exceptions and recovery strategies.

### Current Behavior
Generic exception handling makes debugging difficult and recovery unclear.

### Proposed Solution
- Custom exception hierarchy with context
- Structured error logging with correlation IDs
- Error recovery strategies for common failures
- Error metrics by type and component

### Requirements
1. Create custom exception hierarchy (OculusOperatorError, TransientError, PermanentError, etc.)
2. Add error context: resource name, namespace, operation, original error
3. Implement structured error logging with correlation IDs
4. Create error recovery strategies
5. Add error metrics
6. Update all exception handling

### Files to Create/Modify
- `operator/src/oculus_operator/exceptions.py` (new)
- `operator/src/oculus_operator/error_handler.py` (new)
- All handler and manager files (update exception handling)
- `operator/tests/test_error_handling.py` (new)

### Deliverables
- [ ] Exception hierarchy implementation
- [ ] Error handler with recovery strategies
- [ ] Error metrics
- [ ] Documentation of error handling patterns
- [ ] Comprehensive tests

### Priority
- [x] HIGH
- [ ] MEDIUM
- [ ] LOW

### Phase
- [x] Phase 1
- [ ] Phase 2
- [ ] Phase 3
- [ ] Phase 4

### Agent Prompt Reference
See IMPROVEMENT_PLAN.md, Section 2.1

### Labels
`enhancement`, `resilience`, `phase-1`, `high-priority`
```

---

## Template: Security

```markdown
## 🔒 [Security] RBAC Hardening

### Description
Review and harden RBAC permissions following principle of least privilege.

### Current Behavior
RBAC permissions may be overly permissive.

### Proposed Solution
- Audit current RBAC permissions
- Remove unnecessary permissions
- Scope permissions to specific resources
- Create separate service accounts for different functions

### Requirements
1. Audit current RBAC in `operator/k8s/rbac.yaml`
2. Apply principle of least privilege
3. Remove unnecessary permissions
4. Scope permissions to specific resources
5. Create separate service accounts (operator, webhook, metrics)
6. Add security policy documentation
7. Test operator with hardened RBAC

### Files to Modify
- `operator/k8s/rbac.yaml`
- `operator/k8s/deployment.yaml`
- `operator/docs/SECURITY.md` (new)
- `operator/tests/test_rbac.py` (new)

### Deliverables
- [ ] Hardened RBAC configuration
- [ ] RBAC documentation
- [ ] RBAC tests

### Security Impact
- Reduces attack surface
- Limits potential damage from compromised operator
- Follows Kubernetes security best practices

### Priority
- [x] HIGH
- [ ] MEDIUM
- [ ] LOW

### Phase
- [x] Phase 1
- [ ] Phase 2
- [ ] Phase 3
- [ ] Phase 4

### Agent Prompt Reference
See IMPROVEMENT_PLAN.md, Section 5.1

### Labels
`security`, `phase-1`, `high-priority`
```

---

## Template: Testing

```markdown
## 🧪 [Testing] Integration Test Suite

### Description
Create comprehensive integration tests with real Kubernetes API.

### Current Behavior
Tests are mostly unit tests with heavy mocking. Integration issues not caught until deployment.

### Proposed Solution
- Set up integration test framework with kind/k3s
- Test complete workflows (OculusPlatform lifecycle, tenant lifecycle)
- Test failure scenarios
- Add integration tests to CI/CD

### Requirements
1. Set up integration test framework using pytest
2. Configure kind/k3s for test clusters
3. Test OculusPlatform creation, update, deletion
4. Test Tenant lifecycle
5. Test resource generation and application
6. Test failure scenarios (API unavailable, invalid configs, conflicts)
7. Add integration test CI/CD workflow

### Files to Create
- `operator/tests/integration/` (new directory)
- `operator/tests/integration/conftest.py`
- `operator/tests/integration/test_platform_lifecycle.py`
- `operator/tests/integration/test_tenant_lifecycle.py`
- `operator/tests/integration/test_reconciliation.py`
- `operator/tests/integration/test_failure_scenarios.py`
- `.github/workflows/integration-tests.yml` (new)

### Deliverables
- [ ] Integration test suite
- [ ] Test cluster setup automation
- [ ] CI/CD integration
- [ ] Integration test documentation

### Priority
- [x] HIGH
- [ ] MEDIUM
- [ ] LOW

### Phase
- [ ] Phase 1
- [x] Phase 2
- [ ] Phase 3
- [ ] Phase 4

### Agent Prompt Reference
See IMPROVEMENT_PLAN.md, Section 3.1

### Labels
`testing`, `phase-2`, `high-priority`
```

---

## Template: Observability

```markdown
## 📊 [Observability] Enhanced Metrics Collection

### Description
Add comprehensive metrics for operator operations.

### Current Behavior
Basic metrics exist but missing important operational metrics.

### Proposed Solution
- Add detailed metrics for resource generation, application, reconciliation
- Add histogram metrics for duration measurements
- Add counter metrics for operations
- Document all metrics

### Requirements
1. Add resource generation metrics (generation_time, resources_generated)
2. Add application metrics (application_time, errors by resource type)
3. Add reconciliation metrics (duration, queue_size)
4. Add API call metrics (k8s_api_calls, errors by endpoint)
5. Add cache metrics (hits, misses, size)
6. Implement metric labels (namespace, component, operation, status)
7. Document all metrics

### Files to Modify
- `operator/src/oculus_operator/metrics.py`
- `operator/src/oculus_operator/resource_applier.py` (instrument)
- `operator/src/oculus_operator/builders/*.py` (instrument)
- `operator/tests/test_metrics.py`

### Deliverables
- [ ] Enhanced metrics implementation
- [ ] Metrics documentation
- [ ] Metrics testing

### Metrics to Add
- `oculus_resource_generation_duration_seconds`
- `oculus_resource_application_duration_seconds`
- `oculus_reconciliation_duration_seconds`
- `oculus_k8s_api_calls_total`
- `oculus_cache_hits_total`
- And more (see detailed requirements)

### Priority
- [x] HIGH
- [ ] MEDIUM
- [ ] LOW

### Phase
- [ ] Phase 1
- [x] Phase 2
- [ ] Phase 3
- [ ] Phase 4

### Agent Prompt Reference
See IMPROVEMENT_PLAN.md, Section 4.1

### Labels
`observability`, `metrics`, `phase-2`, `high-priority`
```

---

## Template: Documentation

```markdown
## 📖 [Documentation] Comprehensive Documentation Portal

### Description
Create a comprehensive documentation portal using MkDocs.

### Current Behavior
Documentation is scattered across markdown files without organization or search.

### Proposed Solution
- Set up MkDocs with Material theme
- Organize documentation into logical sections
- Generate API documentation
- Add search functionality
- Deploy to GitHub Pages

### Requirements
1. Set up MkDocs documentation framework
2. Create documentation structure (Getting Started, Architecture, Config, API, etc.)
3. Add search functionality
4. Implement versioned documentation
5. Deploy to GitHub Pages
6. Add documentation CI/CD workflow

### Files to Create
- `docs/` (new directory)
- `docs/index.md`
- `docs/getting-started.md`
- `docs/architecture.md`
- `docs/configuration.md`
- `docs/troubleshooting.md`
- `mkdocs.yml`
- `.github/workflows/docs.yml`

### Deliverables
- [ ] Documentation portal
- [ ] Comprehensive documentation
- [ ] Documentation deployment
- [ ] Documentation CI/CD

### Priority
- [ ] HIGH
- [x] MEDIUM
- [ ] LOW

### Phase
- [ ] Phase 1
- [ ] Phase 2
- [x] Phase 3
- [ ] Phase 4

### Agent Prompt Reference
See IMPROVEMENT_PLAN.md, Section 8.1

### Labels
`documentation`, `phase-3`
```

---

## Template: CI/CD

```markdown
## 🔄 [CI/CD] Enhanced CI/CD Pipeline

### Description
Enhance CI/CD pipeline with comprehensive automation and quality gates.

### Current Behavior
Basic build and test workflow exists but missing many quality checks.

### Proposed Solution
- Add linting, type checking, security scanning stages
- Add integration and E2E tests
- Implement parallel test execution
- Create PR quality gates

### Requirements
1. Add linting and formatting checks stage
2. Add type checking (mypy) stage
3. Add security scanning stage
4. Add integration tests stage
5. Add E2E tests stage (on main)
6. Add matrix testing for multiple Python versions
7. Implement parallel test execution
8. Create PR quality gates (all tests pass, coverage > 90%, no security issues)
9. Add automated PR comments with results

### Files to Modify/Create
- `.github/workflows/operator-build.yml` (enhance)
- `.github/workflows/pr-checks.yml` (new)
- `.github/workflows/integration-tests.yml` (new)
- `.github/workflows/e2e-tests.yml` (new)

### Deliverables
- [ ] Enhanced CI/CD pipeline
- [ ] Quality gates
- [ ] Test result reporting

### Priority
- [x] HIGH
- [ ] MEDIUM
- [ ] LOW

### Phase
- [ ] Phase 1
- [x] Phase 2
- [ ] Phase 3
- [ ] Phase 4

### Agent Prompt Reference
See IMPROVEMENT_PLAN.md, Section 9.1

### Labels
`ci-cd`, `automation`, `phase-2`, `high-priority`
```

---

## Template: Advanced Features

```markdown
## 🌟 [Feature] GitOps Integration

### Description
Add GitOps integration with ArgoCD and Flux.

### Current Behavior
Operator must be deployed manually or via custom scripts.

### Proposed Solution
- Create ArgoCD Application manifests
- Create Flux Kustomization manifests
- Add GitOps-friendly configuration
- Document GitOps workflows

### Requirements
1. Create ArgoCD Application manifests
2. Create Flux Kustomization manifests
3. Add GitOps-friendly configuration (externalized, declarative)
4. Implement drift detection and reconciliation
5. Create example GitOps workflows
6. Add GitOps CI/CD integration
7. Document GitOps best practices

### Files to Create
- `gitops/` (new directory)
- `gitops/argocd/application.yaml`
- `gitops/flux/kustomization.yaml`
- `examples/gitops/` (example workflows)
- `docs/GITOPS_GUIDE.md` (new)

### Deliverables
- [ ] GitOps manifests
- [ ] GitOps integration
- [ ] GitOps documentation
- [ ] Example workflows

### Priority
- [ ] HIGH
- [x] MEDIUM
- [ ] LOW

### Phase
- [ ] Phase 1
- [ ] Phase 2
- [x] Phase 3
- [ ] Phase 4

### Agent Prompt Reference
See IMPROVEMENT_PLAN.md, Section 10.2

### Labels
`feature`, `gitops`, `phase-3`
```

---

## How to Use These Templates

1. **Choose the appropriate template** for your improvement area
2. **Copy the template** to a new GitHub issue
3. **Customize** the template with specific details
4. **Add appropriate labels** (enhancement, security, testing, etc.)
5. **Link related issues** if applicable
6. **Assign to team members** and set milestone
7. **Reference** IMPROVEMENT_PLAN.md for detailed implementation guidance

## Label Suggestions

### Priority
- `high-priority`
- `medium-priority`
- `low-priority`

### Type
- `enhancement`
- `security`
- `performance`
- `testing`
- `documentation`
- `ci-cd`
- `observability`
- `feature`

### Phase
- `phase-1` (Critical, Month 1-2)
- `phase-2` (Quality, Month 3-4)
- `phase-3` (Advanced, Month 5-6)
- `phase-4` (Long-term, Month 7+)

### Category
- `performance`
- `resilience`
- `security`
- `kubernetes`
- `code-quality`
- `developer-experience`
- `automation`

## Example Issue Creation Workflow

```bash
# 1. Create a branch
git checkout -b feature/parallel-resource-application

# 2. Create GitHub issue using template
# Copy template, fill in details, create issue

# 3. Reference issue in commits
git commit -m "feat: implement parallel resource application (#123)"

# 4. Create PR referencing issue
# PR title: "[Performance] Parallel Resource Application (#123)"
# Link to issue in PR description

# 5. After merge, issue auto-closes
```

---

**Tip**: Create issues in batches for each phase, then prioritize and assign as team capacity allows.

