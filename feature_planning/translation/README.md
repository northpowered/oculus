# Oculus Operator Documentation - Russian Translation Plan

## Overview

This directory contains a detailed plan for translating the Oculus Operator documentation from English to Russian. The translation is broken into manageable stages, each with specific prompts and instructions.

## Translation Stages

| Stage | Prompt | Files | Est. Time |
|-------|--------|-------|-----------|
| 1 | `01_setup_and_home.md` | Home page, setup Russian structure | 1 hour |
| 2 | `02_user_guide_core.md` | Installation, Quickstart, Configuration | 2-3 hours |
| 3 | `03_user_guide_components.md` | Mimir, Loki, Tempo, Grafana, Gateway, MinIO | 3-4 hours |
| 4 | `04_user_guide_advanced.md` | Multitenancy, Storage, Troubleshooting | 2-3 hours |
| 5 | `05_developer_guide_core.md` | Index, Architecture, Project Structure | 2-3 hours |
| 6 | `06_developer_guide_extending.md` | CRD Spec, Adding Components, Builders, Renderers | 3-4 hours |
| 7 | `07_developer_guide_dev.md` | Testing, Contributing | 2 hours |
| 8 | `08_api_reference.md` | API Reference Index, OculusPlatform, Tenant | 2-3 hours |
| 9 | `09_review_and_qa.md` | Review, consistency check, quality assurance | 2-3 hours |

**Total Estimated Time: 19-26 hours**

## File Structure

```
feature_planning/translation/
├── README.md                           # This file
├── TERMINOLOGY.md                      # Terminology glossary EN→RU
├── CHECKLIST.md                        # Progress tracking
└── prompts/
    ├── 01_setup_and_home.md           # Setup + Home page
    ├── 02_user_guide_core.md          # Core user guide pages
    ├── 03_user_guide_components.md    # Component documentation
    ├── 04_user_guide_advanced.md      # Advanced user topics
    ├── 05_developer_guide_core.md     # Core developer docs
    ├── 06_developer_guide_extending.md # Extension guides
    ├── 07_developer_guide_dev.md      # Testing + Contributing
    ├── 08_api_reference.md            # API documentation
    └── 09_review_and_qa.md            # Final review
```

## Translation Principles

### What to Translate

- All prose text and explanations
- Headings and titles
- Admonition titles (Note → Примечание)
- Navigation labels
- Alt text for images

### What NOT to Translate

- Code examples (YAML, Python, Bash)
- Technical terms (Kubernetes, Pod, Deployment, Service)
- Product names (Mimir, Loki, Tempo, Grafana, Oculus)
- CLI commands and flags
- Configuration field names
- File paths and URLs

### Quality Standards

1. **Accuracy**: Technical meaning must be preserved
2. **Naturalness**: Should read like original Russian text
3. **Consistency**: Same terms throughout all documents
4. **Completeness**: All content translated, nothing skipped

## Workflow

1. **Before starting each stage:**
   - Review the English source files
   - Check TERMINOLOGY.md for established translations
   - Create target directory structure

2. **During translation:**
   - Follow the prompt instructions
   - Keep code examples unchanged
   - Add Russian admonition titles
   - Update internal links to Russian paths

3. **After each stage:**
   - Update CHECKLIST.md
   - Build and test: `mkdocs build`
   - Visual review of translated pages
   - Note any terminology decisions in TERMINOLOGY.md

## Dependencies

Complete English documentation must exist before starting translation:
- `operator/docs/docs/` - All English pages
- `operator/docs/mkdocs.yml` - Configuration with i18n

## Getting Started

1. Review `TERMINOLOGY.md` for translation standards
2. Start with `prompts/01_setup_and_home.md`
3. Complete stages in order (1 → 9)
4. Update `CHECKLIST.md` after each stage


