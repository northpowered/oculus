# Architecture, Implementation, and Migration Documentation (AIMD)

This directory contains all architecture, implementation, and migration documentation for the Oculus project, organized for easy access by AI agents and developers.

## 📚 Documentation Index

**👉 [See INDEX.md](INDEX.md) for complete documentation catalog**

The index provides:
- Complete list of all 170+ documentation files
- Organized by category and purpose
- Use cases for each document
- Quick navigation for agents
- Recommended reading order

## Quick Navigation

### Core Documentation
- [INDEX.md](INDEX.md) - **START HERE** - Complete documentation index
- [ARCHITECTURE.md](ARCHITECTURE.md) - Platform architecture
- [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) - Project structure
- [DEPLOYMENT.md](DEPLOYMENT.md) - Deployment guide
- [QUICKSTART.md](QUICKSTART.md) - Quick start guide

### Operator Documentation
- [operator/README.md](operator/README.md) - Operator overview
- [operator/OPERATOR_FLOWS.md](operator/OPERATOR_FLOWS.md) - Operator flows
- [operator/MANIFEST_GENERATION.md](operator/MANIFEST_GENERATION.md) - Manifest generation

### Feature Planning
- [feature_planning/gateway/](feature_planning/gateway/) - Gateway implementation
- [feature_planning/ingress/](feature_planning/ingress/) - Ingress implementation
- [feature_planning/pydantic/](feature_planning/pydantic/) - Pydantic migration

## Directory Structure

```
aimd/
├── INDEX.md                    # Complete documentation index (START HERE)
├── README.md                   # This file
├── ARCHITECTURE.md             # Platform architecture
├── PROJECT_STRUCTURE.md       # Project structure
├── DEPLOYMENT.md               # Deployment guide
├── CONFIGURATION.md            # Configuration guide
├── QUICKSTART.md               # Quick start
├── MICROSERVICES.md            # Microservices docs
├── config/                     # Configuration documentation
├── operator/                   # Operator documentation
│   ├── docs/                   # Operator technical docs
│   └── tests/                  # Test documentation
├── feature_planning/           # Feature implementation plans
│   ├── gateway/                # Gateway feature
│   ├── ingress/                # Ingress feature
│   ├── pydantic/               # Pydantic migration
│   └── ...                     # Other features
└── k8s/                        # Kubernetes manifest docs
```

## For AI Agents

This directory is optimized for AI agent consumption:

1. **Start with INDEX.md** - Complete catalog of all documentation
2. **Use structured paths** - All docs follow consistent organization
3. **Check feature planning** - Implementation plans and prompts available
4. **Reference summaries** - Quick summaries for completed work
5. **Follow prompts** - Detailed prompts in `feature_planning/*/prompts/`

## Quick Links

- [Main README](../README.md) - Project overview
- [Operator Documentation](operator/README.md) - Operator docs
- [Configuration Guide](../config/README.md) - Configuration reference

## Statistics

- **Total Files**: 170+ markdown files
- **Categories**: 5 main categories
- **Features Documented**: 7+ major features
- **Agent Prompts**: 6+ prompt directories

