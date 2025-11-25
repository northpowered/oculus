# Oculus Project Documentation Index

> Comprehensive index of all documentation files for AI agents and developers

This index provides a structured overview of all documentation in the `aimd/` directory, organized by category and purpose. Use this index to quickly locate relevant documentation for your task.

## 📋 Quick Navigation

- [Root Documentation](#root-documentation) - Main project documentation
- [Configuration](#configuration) - Configuration guides and references
- [Operator Documentation](#operator-documentation) - Kubernetes operator docs
- [Feature Planning](#feature-planning) - Implementation plans and summaries
- [Kubernetes Manifests](#kubernetes-manifests) - K8s manifest documentation

---

## Root Documentation

Core project documentation moved from repository root.

| File | Description | Use Case |
|------|-------------|----------|
| `ARCHITECTURE.md` | Overall platform architecture and design | Understanding system design |
| `PROJECT_STRUCTURE.md` | Project directory structure and organization | Navigating codebase |
| `DEPLOYMENT.md` | Comprehensive deployment guide | Deploying the platform |
| `CONFIGURATION.md` | Configuration guide and reference | Configuring components |
| `QUICKSTART.md` | Quick start guide for getting started | Getting started quickly |
| `MICROSERVICES.md` | Detailed microservices documentation | Understanding microservices |
| `MICROSERVICES_SUMMARY.md` | Quick reference guide for microservices | Quick microservices reference |
| `CHANGELOG_MICROSERVICES.md` | Changelog for microservices features | Tracking microservices changes |
| `GATEWAY_INTEGRATION_REVIEW.md` | Gateway integration review and status | Gateway implementation status |
| `IMPROVEMENT_PLAN_README.md` | Improvement plan documentation | Planning improvements |
| `REORGANIZATION_SUMMARY.md` | Summary of project reorganization | Understanding project structure changes |

---

## Configuration

Configuration-related documentation.

| File | Description | Use Case |
|------|-------------|----------|
| `config/MULTITENANCY.md` | Multitenancy configuration guide | Setting up multitenancy |
| `config/PER_COMPONENT_BUCKETS.md` | Per-component S3 bucket configuration | Configuring component buckets |
| `config/MINIO_BUCKET_AUTOCREATION.md` | MinIO bucket auto-creation guide | MinIO bucket setup |
| `config/MINIO_PERSISTENCE.md` | MinIO persistence configuration | MinIO storage setup |

---

## Operator Documentation

Kubernetes operator documentation, organized by category.

### Core Operator Docs

| File | Description | Use Case |
|------|-------------|----------|
| `operator/README.md` | Operator overview and usage | Understanding the operator |
| `operator/OPERATOR_FLOWS.md` | Detailed operational flows and architecture | Understanding operator behavior |
| `operator/DEVELOPER_QUICKSTART.md` | Quick reference for developers | Developer setup |
| `operator/PROJECT_STRUCTURE.md` | Operator project structure | Navigating operator codebase |
| `operator/MANIFEST_GENERATION.md` | Dynamic manifest generation system | Understanding manifest generation |
| `operator/DYNAMIC_GENERATION.md` | Dynamic generation overview | Quick overview of generation |
| `operator/REDUNDANT_MANIFESTS.md` | Analysis of redundant manifests | Understanding manifest cleanup |

### Operator Management

| File | Description | Use Case |
|------|-------------|----------|
| `operator/NAMESPACE_MANAGEMENT.md` | Namespace management guide | Managing namespaces |
| `operator/VERSION_MANAGEMENT.md` | Component version management | Managing component versions |
| `operator/RESOURCE_MANAGEMENT.md` | Resource and HPA management | Managing resources |
| `operator/DEPLOYMENT_PLAN.md` | Complete deployment guide | Planning deployments |

### Gateway Documentation

| File | Description | Use Case |
|------|-------------|----------|
| `operator/GATEWAY.md` | Gateway implementation guide | Implementing gateway |
| `operator/GATEWAY_MTLS_SETUP.md` | mTLS setup guide | Setting up mTLS |
| `operator/GATEWAY_TROUBLESHOOTING.md` | Gateway troubleshooting guide | Troubleshooting gateway issues |

### Improvement & Planning

| File | Description | Use Case |
|------|-------------|----------|
| `operator/IMPROVEMENT_PLAN.md` | Complete improvement plan | Planning improvements |
| `operator/IMPROVEMENT_SUMMARY.md` | Improvement summary | Quick improvement overview |
| `operator/IMPROVEMENT_CHECKLIST.md` | Improvement checklist | Tracking improvements |
| `operator/GITHUB_ISSUES_TEMPLATE.md` | GitHub issue templates | Creating issues |

### Operator Development

| File | Description | Use Case |
|------|-------------|----------|
| `operator/AGENT_PROMPTS.md` | Agent prompts for development | AI-assisted development |
| `operator/CHANGELOG_NAMESPACE.md` | Namespace changelog | Tracking namespace changes |
| `operator/LOGGING_ENHANCEMENTS.md` | Logging enhancements | Understanding logging |
| `operator/MIGRATION_TO_UV.md` | Migration to UV package manager | Migrating to UV |
| `operator/UV_DOCKER_SUMMARY.md` | UV Docker integration summary | UV Docker setup |
| `operator/UV_SYNC_OPTIMIZATION.md` | UV sync optimization | Optimizing UV usage |

### Docker & Build

| File | Description | Use Case |
|------|-------------|----------|
| `operator/DOCKERFILE_UPDATE.md` | Dockerfile update guide | Updating Dockerfile |
| `operator/DOCKERFILE_IMPROVEMENTS_SUMMARY.md` | Dockerfile improvements | Understanding Dockerfile changes |
| `operator/DOCKERFILE_BEST_PRACTICES.md` | Dockerfile best practices | Following best practices |
| `operator/DOCKERFILE_BEFORE_AFTER.md` | Dockerfile before/after comparison | Comparing Dockerfile versions |
| `operator/README_DOCKERFILE.md` | Dockerfile documentation | Understanding Dockerfile |

### Bug Fixes & Debugging

| File | Description | Use Case |
|------|-------------|----------|
| `operator/BUGFIX_MINIO_BUCKET_CREATION.md` | MinIO bucket creation bugfix | Fixing bucket issues |
| `operator/DEBUGGING_MINIO.md` | MinIO debugging guide | Debugging MinIO issues |

### Operator Documentation (docs/)

| File | Description | Use Case |
|------|-------------|----------|
| `operator/docs/CONFIG_MODELS.md` | Configuration models documentation | Understanding config models |
| `operator/docs/CONSUL_HEADLESS_SERVICE_FIX.md` | Consul headless service fix | Fixing Consul services |
| `operator/docs/CONSUL_IMPLEMENTATION_REVIEW.md` | Consul implementation review | Reviewing Consul implementation |
| `operator/docs/CONSUL_IMPROVEMENTS_APPLIED.md` | Consul improvements applied | Understanding Consul changes |
| `operator/docs/CONSUL_PVC_PERMISSIONS_FIX.md` | Consul PVC permissions fix | Fixing PVC permissions |
| `operator/docs/EXTENDING.md` | Extending the operator | Extending functionality |
| `operator/docs/INGRESS_CONFIGURATION.md` | Ingress configuration guide | Configuring ingress |
| `operator/docs/INGRESS_TROUBLESHOOTING.md` | Ingress troubleshooting | Troubleshooting ingress |
| `operator/docs/PYDANTIC_MIGRATION.md` | Pydantic migration guide | Migrating to Pydantic |
| `operator/docs/RENDERERS.md` | Renderers documentation | Understanding renderers |
| `operator/docs/WEBHOOK_CERTIFICATES.md` | Webhook certificates guide | Setting up webhooks |
| `operator/docs/WEBHOOK_QUICKSTART.md` | Webhook quickstart | Quick webhook setup |

### Operator Tests

| File | Description | Use Case |
|------|-------------|----------|
| `operator/tests/TEST_MANIFEST_GENERATION.md` | Manifest generation tests | Testing manifest generation |

---

## Feature Planning

> **Note**: Feature planning documentation is located in `../feature_planning/` (not in `aimd/`). This section references those files for context.

Feature planning and implementation documentation, organized by feature.

### Gateway Feature

| File | Description | Use Case |
|------|-------------|----------|
| `../feature_planning/gateway/ARCHITECTURE.md` | Gateway architecture | Understanding gateway design |
| `../feature_planning/gateway/CRD_SPEC.md` | Gateway CRD specification | Implementing CRD |
| `../feature_planning/gateway/IMPLEMENTATION_PLAN.md` | Gateway implementation plan | Planning implementation |
| `../feature_planning/gateway/IMPLEMENTATION_SUMMARY.md` | Gateway implementation summary | Quick implementation overview |
| `../feature_planning/gateway/TEST_IMPLEMENTATION_SUMMARY.md` | Gateway test summary | Testing gateway |
| `../feature_planning/gateway/DOCUMENTATION_SUMMARY.md` | Gateway documentation summary | Gateway docs overview |
| `../feature_planning/gateway/CHECKLIST.md` | Gateway implementation checklist | Tracking gateway progress |

### Ingress Feature

| File | Description | Use Case |
|------|-------------|----------|
| `../feature_planning/ingress/ARCHITECTURE.md` | Ingress architecture | Understanding ingress design |
| `../feature_planning/ingress/CRD_SPEC.md` | Ingress CRD specification | Implementing ingress CRD |
| `../feature_planning/ingress/IMPLEMENTATION_PLAN.md` | Ingress implementation plan | Planning ingress implementation |
| `../feature_planning/ingress/SUMMARY.md` | Ingress implementation summary | Quick ingress overview |
| `../feature_planning/ingress/GATEWAY_INGRESS_SUMMARY.md` | Gateway ingress summary | Gateway ingress details |
| `../feature_planning/ingress/GRAFANA_INGRESS_SUMMARY.md` | Grafana ingress summary | Grafana ingress details |
| `../feature_planning/ingress/CRD_UPDATE_SUMMARY.md` | CRD update summary | CRD changes |
| `../feature_planning/ingress/MODELS_UPDATE_SUMMARY.md` | Models update summary | Model changes |
| `../feature_planning/ingress/INTEGRATION_TESTING_SUMMARY.md` | Integration testing summary | Testing ingress |
| `../feature_planning/ingress/MANUAL_TESTING_GUIDE.md` | Manual testing guide | Manual testing |
| `../feature_planning/ingress/FINAL_REVIEW_CHECKLIST.md` | Final review checklist | Final review |
| `../feature_planning/ingress/DOCUMENTATION_SUMMARY.md` | Documentation summary | Ingress docs overview |

### Pydantic Migration

| File | Description | Use Case |
|------|-------------|----------|
| `../feature_planning/pydantic/ARCHITECTURE.md` | Pydantic migration architecture | Understanding migration |
| `../feature_planning/pydantic/IMPLEMENTATION_PLAN.md` | Pydantic implementation plan | Planning migration |
| `../feature_planning/pydantic/CHECKLIST.md` | Pydantic migration checklist | Tracking migration |
| `../feature_planning/pydantic/CONFIG_VALIDATION.md` | Config validation guide | Understanding validation |
| `../feature_planning/pydantic/COMPLETE_SESSION_SUMMARY.md` | Complete session summary | Migration overview |
| `../feature_planning/pydantic/SESSION_SUMMARY.md` | Session summary | Session details |
| `../feature_planning/pydantic/PROJECT_COMPLETION_SUMMARY.md` | Project completion summary | Completion status |
| `../feature_planning/pydantic/CRD_ALIGNMENT_SUMMARY.md` | CRD alignment summary | CRD alignment |
| `../feature_planning/pydantic/VALIDATION_ENHANCEMENT_SUMMARY.md` | Validation enhancement summary | Validation improvements |
| `../feature_planning/pydantic/RENDERER_IMPLEMENTATION_SUMMARY.md` | Renderer implementation summary | Renderer details |
| `../feature_planning/pydantic/MIMIR_CONFIG_IMPLEMENTATION_SUMMARY.md` | Mimir config implementation | Mimir config details |
| `../feature_planning/pydantic/LOKI_CONFIG_IMPLEMENTATION_SUMMARY.md` | Loki config implementation | Loki config details |
| `../feature_planning/pydantic/TEMPO_CONFIG_IMPLEMENTATION_SUMMARY.md` | Tempo config implementation | Tempo config details |
| `../feature_planning/pydantic/GRAFANA_CONFIG_IMPLEMENTATION_SUMMARY.md` | Grafana config implementation | Grafana config details |
| `../feature_planning/pydantic/TRAEFIK_CONFIG_IMPLEMENTATION_SUMMARY.md` | Traefik config implementation | Traefik config details |
| `../feature_planning/pydantic/CONSUL_CONFIG_IMPLEMENTATION_SUMMARY.md` | Consul config implementation | Consul config details |
| `../feature_planning/pydantic/PROMPT_05_COMPLETE_SUMMARY.md` | Prompt 5 summary | Implementation step 5 |
| `../feature_planning/pydantic/PROMPT_07_COMPLETE_SUMMARY.md` | Prompt 7 summary | Implementation step 7 |
| `../feature_planning/pydantic/PROMPT_08_COMPLETE_SUMMARY.md` | Prompt 8 summary | Implementation step 8 |
| `../feature_planning/pydantic/PROMPT_08_TESTING_SUMMARY.md` | Prompt 8 testing summary | Testing step 8 |
| `../feature_planning/pydantic/PROMPT_09_COMPLETE_SUMMARY.md` | Prompt 9 summary | Implementation step 9 |
| `../feature_planning/pydantic/PROMPT_10_COMPLETE_SUMMARY.md` | Prompt 10 summary | Implementation step 10 |
| `../feature_planning/pydantic/PROMPT_11_COMPLETE_SUMMARY.md` | Prompt 11 summary | Implementation step 11 |

### Bug Fixes

#### Bugfixes 01

| File | Description | Use Case |
|------|-------------|----------|
| `../feature_planning/bugfixes01/CHANGES.md` | Changes made | Understanding changes |
| `../feature_planning/bugfixes01/CHECKLIST.md` | Bugfix checklist | Tracking fixes |
| `../feature_planning/bugfixes01/DEPLOYMENT_GUIDE.md` | Deployment guide | Deploying fixes |
| `../feature_planning/bugfixes01/FINAL_SUMMARY.md` | Final summary | Fix overview |
| `../feature_planning/bugfixes01/INDEX.md` | Bugfix index | Quick reference |
| `../feature_planning/bugfixes01/QUICK_REFERENCE.md` | Quick reference | Quick lookup |
| `../feature_planning/bugfixes01/SUMMARY.md` | Summary | Fix summary |

#### Mimir Fixes

| File | Description | Use Case |
|------|-------------|----------|
| `../feature_planning/mimir_fixes/CHECKLIST.md` | Mimir fixes checklist | Tracking fixes |
| `../feature_planning/mimir_fixes/QUICK_REFERENCE.md` | Quick reference | Quick lookup |
| `../feature_planning/mimir_fixes/SUMMARY.md` | Summary | Fix summary |

#### Mimir Fixes 2

| File | Description | Use Case |
|------|-------------|----------|
| `../feature_planning/mimir_fixes_2/00_COMPLETE_SUMMARY.md` | Complete summary | Full fix overview |
| `../feature_planning/mimir_fixes_2/04_RESOLUTION_SUMMARY.md` | Resolution summary | Resolution details |
| `../feature_planning/mimir_fixes_2/FRONTEND_WORKER_ANALYSIS.md` | Frontend worker analysis | Analyzing frontend |
| `../feature_planning/mimir_fixes_2/INVESTIGATION_STATUS.md` | Investigation status | Investigation details |
| `../feature_planning/mimir_fixes_2/ISSUES_FOUND.md` | Issues found | Issue list |
| `../feature_planning/mimir_fixes_2/SUMMARY.md` | Summary | Fix summary |

### MinIO Features

| File | Description | Use Case |
|------|-------------|----------|
| `../feature_planning/MINIO_BUCKET_AUTOCREATION_SUMMARY.md` | MinIO bucket auto-creation | Bucket setup |
| `../feature_planning/MINIO_PERSISTENCE_SUMMARY.md` | MinIO persistence | Persistence setup |

---

## Kubernetes Manifests

| File | Description | Use Case |
|------|-------------|----------|
| `k8s/README.md` | K8s manifests documentation | Understanding manifests |
| `k8s/CLEANUP_SUMMARY.md` | Manifest cleanup summary | Understanding cleanup |

---

## Agent Prompts

All feature planning directories contain `prompts/` subdirectories with detailed agent prompts for implementation. These are organized by feature:

- `../feature_planning/gateway/prompts/` - Gateway implementation prompts
- `../feature_planning/ingress/prompts/` - Ingress implementation prompts
- `../feature_planning/pydantic/prompts/` - Pydantic migration prompts
- `../feature_planning/bugfixes01/prompts/` - Bugfix prompts
- `../feature_planning/mimir_fixes/prompts/` - Mimir fix prompts
- `../feature_planning/mimir_fixes_2/prompts/` - Additional Mimir fix prompts

---

## Usage for AI Agents

When working on this project, use this index to:

1. **Find relevant documentation** - Search by category or use case
2. **Understand context** - Read architecture and planning docs before implementation
3. **Follow patterns** - Review similar implementations in feature planning
4. **Track progress** - Use checklists and summaries to track work
5. **Reference specifications** - Use CRD specs and implementation plans as reference

### Recommended Reading Order

For new agents or developers:

1. Start with root documentation: `ARCHITECTURE.md`, `PROJECT_STRUCTURE.md`
2. Read operator docs: `operator/README.md`, `operator/OPERATOR_FLOWS.md`
3. Review relevant feature planning: Check `feature_planning/` for your feature
4. Use prompts: Follow prompts in `feature_planning/*/prompts/` for implementation
5. Reference implementation summaries: Check summaries for completed work

---

## Statistics

- **Total Documentation Files**: 170+
- **Categories**: 5 main categories
- **Feature Planning Directories**: 7
- **Agent Prompt Directories**: 6

---

## Last Updated

This index was generated automatically. For the most current documentation, check the `aimd/` directory structure.

---

## Contributing

When adding new documentation:

1. Place markdown files in appropriate `aimd/` subdirectories
2. Update this index with new entries
3. Maintain consistent naming conventions
4. Include descriptions and use cases

