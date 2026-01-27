# Contributing

Thank you for your interest in contributing to the Oculus Operator! This guide will help you get started.

## Quick Start

```bash
# 1. Fork and clone
git clone https://github.com/YOUR_USERNAME/oculus-operator.git
cd oculus-operator/operator

# 2. Install dependencies
uv sync --all-groups

# 3. Apply CRDs
kubectl apply -f k8s/crd.yaml

# 4. Run tests
uv run pytest

# 5. Make changes
# ... edit code ...

# 6. Format and lint
uv run black oculus_operator/
uv run isort oculus_operator/
uv run flake8 oculus_operator/

# 7. Run tests again
uv run pytest --cov=oculus_operator

# 8. Commit and push
git add .
git commit -m "feat: your feature description"
git push origin your-branch

# 9. Open Pull Request
```

## Development Setup

### Prerequisites

- **Python 3.13+**
- **uv** - Fast Python package manager ([install](https://docs.astral.sh/uv/))
- **kubectl** - Kubernetes CLI
- **Docker** - For building images
- **Kubernetes cluster** - kind, minikube, or real cluster

### Initial Setup

```bash
# Clone repository
git clone https://github.com/oculus/oculus-operator.git
cd oculus-operator/operator

# Install all dependencies (including dev and docs)
uv sync --all-groups

# Verify installation
uv run python -c "import oculus_operator; print('OK')"
```

### Running the Operator Locally

```bash
# Apply CRDs to your cluster
kubectl apply -f k8s/crd.yaml

# Run operator in verbose mode
uv run kopf run oculus_operator/main.py --verbose

# In another terminal, apply a test platform
kubectl apply -f ../examples/crd/oculus-platform.yaml
```

## Code Style

We use several tools to maintain code quality:

### Black (Code Formatting)

```bash
# Format all code
uv run black oculus_operator/

# Check without modifying
uv run black --check oculus_operator/
```

**Configuration** (in `pyproject.toml`):
```toml
[tool.black]
line-length = 100
target-version = ['py313']
```

### isort (Import Sorting)

```bash
# Sort imports
uv run isort oculus_operator/

# Check without modifying
uv run isort --check oculus_operator/
```

**Configuration** (in `pyproject.toml`):
```toml
[tool.isort]
profile = "black"
line_length = 100
src_paths = ["oculus_operator", "tests"]
```

### Flake8 (Linting)

```bash
# Run linter
uv run flake8 oculus_operator/
```

**Configuration** (in `.flake8` or `setup.cfg`):
```ini
[flake8]
max-line-length = 100
extend-ignore = E203, W503
exclude = .git,__pycache__,build,dist
```

### Mypy (Type Checking)

```bash
# Run type checker
uv run mypy oculus_operator/
```

**Configuration** (in `pyproject.toml`):
```toml
[tool.mypy]
python_version = "3.13"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = false
ignore_missing_imports = true
```

### Pre-commit All

Run all checks before committing:

```bash
#!/bin/bash
# Save as scripts/pre-commit.sh

set -e

echo "Running black..."
uv run black oculus_operator/

echo "Running isort..."
uv run isort oculus_operator/

echo "Running flake8..."
uv run flake8 oculus_operator/

echo "Running mypy..."
uv run mypy oculus_operator/

echo "Running tests..."
uv run pytest

echo "✅ All checks passed!"
```

## Testing

### Running Tests

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=oculus_operator --cov-report=html

# Run specific test file
uv run pytest tests/test_handlers.py

# Run specific test
uv run pytest tests/test_handlers.py::test_create_platform

# Run by marker
uv run pytest -m unit
uv run pytest -m integration
```

### Writing Tests

Place tests in the `tests/` directory:

```python
import pytest
from oculus_operator.models import OculusSpec

def test_oculusspec_validation():
    """Test OculusSpec validation."""
    spec = OculusSpec(
        namespace="test",
        storage={
            "backend": "s3",
            "s3": {
                "endpoint": "s3.amazonaws.com",
                "region": "us-east-1",
                "bucketName": "test-bucket"
            }
        }
    )
    assert spec.namespace == "test"
    assert spec.storage.s3.endpoint == "s3.amazonaws.com"

@pytest.mark.unit
def test_component_builder():
    """Test component builder."""
    # Your test here
    pass
```

### Test Coverage

We aim for **>80% test coverage**:

```bash
# Generate coverage report
uv run pytest --cov=oculus_operator --cov-report=term --cov-report=html

# View HTML report
open htmlcov/index.html
```

## Commit Messages

We follow [Conventional Commits](https://www.conventionalcommits.org/):

### Format

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types

- **feat**: New feature
- **fix**: Bug fix
- **docs**: Documentation changes
- **style**: Code style changes (formatting, etc.)
- **refactor**: Code refactoring
- **test**: Adding or updating tests
- **chore**: Maintenance tasks

### Examples

```bash
# New feature
git commit -m "feat(mimir): add configurable retention period"

# Bug fix
git commit -m "fix(gateway): correct mTLS certificate validation"

# Documentation
git commit -m "docs: update installation guide for Helm"

# Multiple lines
git commit -m "feat(loki): add multi-tenancy support

- Add tenant header configuration
- Implement tenant validation
- Update tests

Closes #123"
```

## Pull Request Process

### 1. Create Feature Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/bug-description
```

### 2. Make Changes

- Write code
- Add/update tests
- Update documentation
- Run all checks

### 3. Commit Changes

```bash
git add .
git commit -m "feat: your feature description"
```

### 4. Push Branch

```bash
git push origin feature/your-feature-name
```

### 5. Open Pull Request

On GitHub:
1. Click "New Pull Request"
2. Select your branch
3. Fill in the PR template
4. Request review

### Pull Request Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
- [ ] Unit tests added/updated
- [ ] Integration tests added/updated
- [ ] Manual testing performed

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Comments added for complex code
- [ ] Documentation updated
- [ ] No new warnings generated
- [ ] Tests pass locally
- [ ] Coverage maintained/improved
```

## Code Review

### For Authors

- Respond to feedback promptly
- Don't take criticism personally
- Ask questions if unclear
- Update based on feedback
- Request re-review when ready

### For Reviewers

- Be respectful and constructive
- Explain the "why" behind suggestions
- Appreciate good code
- Focus on important issues
- Approve when satisfied

## Release Process

### Versioning

We use [Semantic Versioning](https://semver.org/):

- **MAJOR**: Breaking changes
- **MINOR**: New features (backwards compatible)
- **PATCH**: Bug fixes

### Release Steps

1. **Update Version**
   ```bash
   # In pyproject.toml
   version = "0.2.0"
   ```

2. **Update Changelog**
   ```markdown
   ## [0.2.0] - 2024-11-26
   ### Added
   - New feature X
   ### Fixed
   - Bug Y
   ```

3. **Create Tag**
   ```bash
   git tag v0.2.0
   git push origin v0.2.0
   ```

4. **GitHub Release**
   - Create release from tag
   - Add release notes
   - Attach binaries if applicable

## Documentation

### User Documentation

Located in `operator/docs/docs/user-guide/`:

```bash
# Edit markdown files
vim docs/docs/user-guide/installation.md

# Preview locally
cd docs
./scripts/serve-docs.sh
```

### Developer Documentation

Located in `operator/docs/docs/developer-guide/`:

```bash
# Edit markdown files
vim docs/docs/developer-guide/architecture.md

# Build documentation
cd operator
uv run --group docs mkdocs build --config-file docs/mkdocs.yml
```

### API Documentation

Update docstrings in code:

```python
def deploy_platform(self, namespace: str, spec: OculusSpec) -> bool:
    """
    Deploy Oculus platform to Kubernetes.
    
    Args:
        namespace: Target Kubernetes namespace
        spec: OculusSpec with platform configuration
        
    Returns:
        True if deployment successful, False otherwise
        
    Raises:
        ValueError: If spec validation fails
        ApiException: If Kubernetes API call fails
    """
    pass
```

## Getting Help

- **GitHub Issues**: [Report bugs or request features](https://github.com/oculus/oculus-operator/issues)
- **Discussions**: [Ask questions](https://github.com/oculus/oculus-operator/discussions)
- **Slack**: Join our community channel
- **Email**: dev@oculus.io

## Code of Conduct

### Our Pledge

We pledge to make participation in our project a harassment-free experience for everyone.

### Our Standards

**Positive behavior:**
- Using welcoming and inclusive language
- Being respectful of differing viewpoints
- Accepting constructive criticism gracefully
- Focusing on what is best for the community

**Unacceptable behavior:**
- Harassment or discriminatory language
- Trolling or insulting comments
- Public or private harassment
- Publishing others' private information

### Enforcement

Violations may result in temporary or permanent ban from the project.

## License

By contributing, you agree that your contributions will be licensed under the same license as the project (Apache License 2.0 / MIT - check LICENSE file).

## Recognition

Contributors are recognized in:
- GitHub contributors page
- Release notes
- CONTRIBUTORS.md file
- Project README

Thank you for contributing to Oculus! 🎉

