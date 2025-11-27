# Russian Translation Plan

## Overview

This document outlines the plan for translating all Oculus Operator documentation to Russian.

**Total Scope**: ~10,500 lines across 26 files  
**Estimated Effort**: 15-20 hours for complete translation  
**Translation Guidelines**: See `feature_planning/documentation/prompts/05_russian_translation.md`

---

## Translation Status

### ✅ Completed (2/26 files - 8%)

| File | Lines | Status | Date |
|------|-------|--------|------|
| `ru/index.md` | ~70 | ✅ Complete | Nov 26 |
| `ru/user-guide/index.md` | In progress | 🔄 | Nov 26 |

### ⏳ High Priority (To Complete Next)

These files are most frequently accessed by users:

| File | Lines | Priority | Est. Time |
|------|-------|----------|-----------|
| `ru/user-guide/installation.md` | ~600 | High | 2h |
| `ru/user-guide/quickstart.md` | ~350 | High | 1h |
| `ru/user-guide/troubleshooting.md` | ~800 | High | 2.5h |
| `ru/api-reference/index.md` | ~500 | High | 1.5h |

**Subtotal**: ~2,250 lines, ~7 hours

### 🟡 Medium Priority

| File | Lines | Priority | Est. Time |
|------|-------|----------|-----------|
| `ru/user-guide/configuration.md` | ~700 | Medium | 2h |
| `ru/user-guide/multitenancy.md` | ~600 | Medium | 2h |
| `ru/user-guide/storage.md` | ~650 | Medium | 2h |
| `ru/user-guide/components/index.md` | ~400 | Medium | 1h |
| `ru/api-reference/oculusplatform.md` | ~1,400 | Medium | 4h |
| `ru/api-reference/tenant.md` | ~500 | Medium | 1.5h |

**Subtotal**: ~4,250 lines, ~12.5 hours

### 🔵 Component Documentation

| File | Lines | Priority | Est. Time |
|------|-------|----------|-----------|
| `ru/user-guide/components/mimir.md` | ~600 | Medium | 2h |
| `ru/user-guide/components/loki.md` | ~550 | Medium | 1.5h |
| `ru/user-guide/components/tempo.md` | ~500 | Medium | 1.5h |
| `ru/user-guide/components/grafana.md` | ~450 | Medium | 1.5h |
| `ru/user-guide/components/gateway.md` | ~600 | Medium | 2h |
| `ru/user-guide/components/minio.md` | ~500 | Medium | 1.5h |

**Subtotal**: ~3,200 lines, ~10 hours

### 🟣 Developer Documentation

| File | Lines | Priority | Est. Time |
|------|-------|----------|-----------|
| `ru/developer-guide/index.md` | ~1,600 | Low | 4h |
| `ru/developer-guide/architecture.md` | ~700 | Low | 2h |
| `ru/developer-guide/testing.md` | ~500 | Low | 1.5h |
| `ru/developer-guide/contributing.md` | ~400 | Low | 1h |

**Subtotal**: ~3,200 lines, ~8.5 hours

---

## Translation Guidelines

### Technical Terms (Keep in English)

- **Kubernetes Objects**: Pod, Deployment, Service, ConfigMap, Secret, Namespace
- **Tools**: kubectl, Helm, Docker, MinIO
- **Components**: Mimir, Loki, Tempo, Grafana, Traefik, Consul
- **Technologies**: S3, mTLS, HPA, CRD, API, YAML, JSON
- **Product**: Oculus Operator

### Translated Terms

| English | Russian |
|---------|---------|
| Installation | Установка |
| Configuration | Конфигурация |
| Quickstart | Быстрый старт |
| User Guide | Руководство пользователя |
| Developer Guide | Руководство разработчика |
| API Reference | Справочник API |
| Troubleshooting | Устранение неполадок |
| Storage | Хранилище |
| Component | Компонент |
| Metrics | Метрики |
| Logs | Логи |
| Traces | Трейсы / Трассировки |
| Gateway | Шлюз / Gateway |
| Scaling | Масштабирование |
| Deployment | Развёртывание |

### Admonition Translations

```markdown
!!! note "Примечание"
!!! tip "Совет"
!!! warning "Предупреждение"
!!! danger "Внимание"
!!! example "Пример"
!!! info "Информация"
```

### Code Blocks

**Do NOT translate**:
- Command-line commands
- YAML configuration
- Code examples
- Field names
- URLs

**DO translate**:
- Comments in code (if explanatory)
- Description text around code
- Markdown headings and prose

---

## Recommended Translation Order

### Phase 1: Essential User Documentation (Priority 1)

1. ✅ `ru/index.md` (Home page)
2. 🔄 `ru/user-guide/index.md` (User guide overview)
3. ⏳ `ru/user-guide/installation.md`
4. ⏳ `ru/user-guide/quickstart.md`
5. ⏳ `ru/user-guide/troubleshooting.md`

**Total**: ~2,000 lines, ~6 hours  
**Goal**: Users can install, start, and troubleshoot

### Phase 2: Configuration & API (Priority 2)

6. ⏳ `ru/user-guide/configuration.md`
7. ⏳ `ru/user-guide/storage.md`
8. ⏳ `ru/user-guide/multitenancy.md`
9. ⏳ `ru/api-reference/index.md`

**Total**: ~2,200 lines, ~7 hours  
**Goal**: Users can configure and reference API

### Phase 3: Component Documentation (Priority 3)

10. ⏳ `ru/user-guide/components/index.md`
11. ⏳ `ru/user-guide/components/mimir.md`
12. ⏳ `ru/user-guide/components/loki.md`
13. ⏳ `ru/user-guide/components/tempo.md`
14. ⏳ `ru/user-guide/components/grafana.md`
15. ⏳ `ru/user-guide/components/gateway.md`
16. ⏳ `ru/user-guide/components/minio.md`

**Total**: ~3,600 lines, ~11 hours  
**Goal**: Complete component reference

### Phase 4: API Reference (Priority 4)

17. ⏳ `ru/api-reference/oculusplatform.md`
18. ⏳ `ru/api-reference/tenant.md`

**Total**: ~1,900 lines, ~5.5 hours  
**Goal**: Complete API documentation

### Phase 5: Developer Documentation (Priority 5 - Optional)

19. ⏳ `ru/developer-guide/index.md`
20. ⏳ `ru/developer-guide/architecture.md`
21. ⏳ `ru/developer-guide/testing.md`
22. ⏳ `ru/developer-guide/contributing.md`

**Total**: ~3,200 lines, ~8.5 hours  
**Goal**: Developer onboarding in Russian

---

## Translation Tools & Resources

### Terminology Reference

Create a glossary file to ensure consistency:

```
operator/docs/RUSSIAN_GLOSSARY.md
```

### Quality Checks

Before considering a file "complete":

- [ ] All headings translated
- [ ] All prose text translated
- [ ] Technical terms kept in English
- [ ] Code examples unchanged
- [ ] Links updated to `/ru/` paths
- [ ] Admonitions have Russian titles
- [ ] Natural Russian language flow
- [ ] No machine translation artifacts
- [ ] Proofread by native speaker (recommended)

### Build Verification

After each translation:

```bash
cd operator/docs
uv run --group docs mkdocs build --config-file mkdocs.yml
# Check for errors

uv run --group docs mkdocs serve --config-file mkdocs.yml
# Test Russian pages at http://localhost:8000/ru/
```

---

## Incremental Deployment Strategy

### Option 1: Deploy As You Go

Deploy Russian pages as they're completed:
- Users see partial Russian documentation
- Better than nothing for Russian speakers
- Can be done incrementally

### Option 2: Complete Before Deploy

Wait until all major sections complete:
- More professional appearance
- No broken links or gaps
- Requires more upfront effort

**Recommendation**: Use Option 1 for user guide, Option 2 for API reference

---

## Sample Translation (Installation Guide Header)

### English

```markdown
# Installation

This guide covers installing the Oculus Operator in your Kubernetes cluster.

## Prerequisites

Before installing Oculus, ensure you have:

- Kubernetes cluster version 1.25 or later
- `kubectl` configured to communicate with your cluster
- `helm` (version 3.8 or later) for Helm-based installation

!!! warning
    Oculus requires S3-compatible storage for production use.
```

### Russian

```markdown
# Установка

Это руководство описывает установку Oculus Operator в вашем Kubernetes кластере.

## Предварительные требования

Перед установкой Oculus убедитесь, что у вас есть:

- Kubernetes кластер версии 1.25 или выше
- `kubectl`, настроенный для работы с вашим кластером
- `helm` (версия 3.8 или выше) для установки через Helm

!!! warning "Предупреждение"
    Oculus требует S3-совместимое хранилище для production использования.
```

---

## Progress Tracking

### Current Status

**Completed**: 2/26 files (8%)  
**In Progress**: 0 files  
**Remaining**: 24 files (92%)

**Total Lines Translated**: ~70 / ~10,500 (<1%)

### Milestones

- [ ] **Milestone 1**: Phase 1 complete (Essential docs) - Target: ~6 hours
- [ ] **Milestone 2**: Phase 2 complete (Config & API) - Target: +7 hours
- [ ] **Milestone 3**: Phase 3 complete (Components) - Target: +11 hours
- [ ] **Milestone 4**: Phase 4 complete (API Reference) - Target: +5.5 hours
- [ ] **Milestone 5**: Phase 5 complete (Developer docs) - Target: +8.5 hours

**Total Estimated Time**: 38 hours

---

## Translation Team Recommendations

For faster completion, consider:

1. **Parallel Translation**: Multiple translators working on different sections
2. **Native Speaker Review**: Have translations reviewed by native Russian speakers
3. **Translation Memory**: Use tools like Trados or similar for consistency
4. **Automated Tools**: Use machine translation for first pass, then manually refine
5. **Community Contribution**: Open translation to community contributors

---

## Continuation Instructions

To continue translation in next session:

```markdown
@05_russian_translation.md

Continue Russian translation from Phase 1.

Completed:
- ✅ ru/index.md
- 🔄 ru/user-guide/index.md (in progress)

Next:
1. Complete ru/user-guide/index.md
2. Translate ru/user-guide/installation.md
3. Translate ru/user-guide/quickstart.md
4. Translate ru/user-guide/troubleshooting.md

Guidelines:
- Keep technical terms in English
- Use formal "вы" form
- Translate admonitions
- Don't translate code blocks
- Update links to /ru/ paths

Source: feature_planning/documentation/prompts/05_russian_translation.md
```

---

## Conclusion

Russian translation is a substantial effort requiring 15-20 hours for complete coverage. Recommend incremental approach:

1. Start with most-used pages (installation, quickstart, troubleshooting)
2. Deploy incrementally
3. Complete API reference as a unit
4. Consider community contributions for developer documentation

**Current Focus**: Complete Phase 1 (Essential User Documentation) first for maximum user impact.

---

**Created**: November 26, 2024  
**Status**: Translation 8% complete (2/26 files)  
**Next**: Complete user guide index, then proceed with installation guide

