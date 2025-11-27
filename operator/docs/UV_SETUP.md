# Documentation Dependencies with uv

This project uses [uv](https://docs.astral.sh/uv/) for fast, reliable Python package management. Documentation dependencies are managed as a dependency group in `pyproject.toml`.

## Current Setup

### Dependencies in pyproject.toml

```toml
[dependency-groups]
docs = [
    "mkdocs>=1.6.1",
    "mkdocs-material>=9.7.0",
    "mkdocs-mermaid2-plugin>=1.2.3",
    "mkdocs-static-i18n>=1.3.0",
    "pymdown-extensions>=10.17.1",
]
```

This uses uv's [dependency groups](https://docs.astral.sh/uv/concepts/dependencies/#dependency-groups) feature, which is part of PEP 735.

## Common Commands

### Install Documentation Dependencies

```bash
# From the operator directory
cd /path/to/operator

# Sync docs dependencies
uv sync --group docs
```

### Run MkDocs Commands

```bash
# Serve documentation locally
uv run --group docs mkdocs serve --config-file docs/mkdocs.yml

# Build static site
uv run --group docs mkdocs build --config-file docs/mkdocs.yml

# Build with strict mode (fail on warnings)
uv run --group docs mkdocs build --config-file docs/mkdocs.yml --strict
```

### Use the Convenience Script

The `serve-docs.sh` script automatically uses uv:

```bash
cd operator/docs
./scripts/serve-docs.sh

# Custom host/port
./scripts/serve-docs.sh 8080 0.0.0.0
```

### Add New Documentation Dependencies

```bash
# From operator directory
cd /path/to/operator

# Add a new package to the docs group
uv add --group docs <package-name>

# Example: add a new mkdocs plugin
uv add --group docs mkdocs-awesome-plugin
```

### Remove Documentation Dependencies

```bash
# From operator directory
uv remove --group docs <package-name>
```

## Why uv?

**Speed**: uv is 10-100x faster than pip  
**Reliability**: Deterministic, reproducible installs  
**Modern**: Supports PEP 735 dependency groups  
**Simple**: No need for separate requirements.txt files  
**Integrated**: Works seamlessly with pyproject.toml

## Working with Multiple Dependency Groups

```bash
# Install all dependencies (main + docs + dev)
uv sync --all-groups

# Install only docs dependencies
uv sync --group docs

# Install docs and dev dependencies
uv sync --group docs --group dev

# Run command with docs dependencies
uv run --group docs mkdocs serve --config-file docs/mkdocs.yml
```

## CI/CD Integration

For CI/CD pipelines:

```yaml
# GitHub Actions example
- name: Install uv
  uses: astral-sh/setup-uv@v1
  
- name: Install dependencies
  run: uv sync --group docs
  
- name: Build documentation
  run: uv run --group docs mkdocs build --config-file docs/mkdocs.yml --strict
  
- name: Deploy to GitHub Pages
  run: uv run --group docs mkdocs gh-deploy --config-file docs/mkdocs.yml
```

## Migrating from requirements.txt

If you previously had a `requirements-docs.txt` file, it has been migrated to `pyproject.toml`. The old approach:

```bash
# Old way (no longer used)
pip install -r docs/requirements-docs.txt
mkdocs serve
```

New approach:

```bash
# New way with uv
uv sync --group docs
uv run --group docs mkdocs serve --config-file docs/mkdocs.yml
```

## Troubleshooting

### "uv: command not found"

Install uv:

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# With pip
pip install uv
```

### Dependencies not found when running mkdocs

Make sure to use `uv run --group docs`:

```bash
# Wrong (won't have docs dependencies)
mkdocs serve

# Correct (will install and use docs dependencies)
uv run --group docs mkdocs serve --config-file docs/mkdocs.yml
```

### Build fails with import errors

Sync dependencies first:

```bash
cd operator
uv sync --group docs
```

## References

- [uv Documentation](https://docs.astral.sh/uv/)
- [PEP 735: Dependency Groups](https://peps.python.org/pep-0735/)
- [MkDocs Documentation](https://www.mkdocs.org/)
- [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/)

