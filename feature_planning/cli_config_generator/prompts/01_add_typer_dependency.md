# Agent Prompt: Add Typer Dependency

## Objective

Add the Typer CLI library as a dependency to the Oculus operator project.

## Context

You are working on the Oculus operator, a Kubernetes operator built with Kopf. We are adding a CLI interface using Typer to enable both operator execution and debugging tools. Typer provides a modern CLI framework with automatic help generation and rich terminal output.

## Current State

- Project uses `uv` for dependency management
- Dependencies defined in: `operator/pyproject.toml`
- Lock file: `operator/uv.lock`

## Task

Add Typer with all optional dependencies (rich support) to the project.

## Requirements

### 1. Update pyproject.toml

Location: `operator/pyproject.toml`

Add to the `dependencies` list:

```toml
"typer[all]>=0.9.0",
```

The `[all]` extra includes:
- `rich` - Beautiful terminal formatting
- `shellingham` - Shell detection for completion

### 2. Complete Dependencies Section

The dependencies section should look like:

```toml
dependencies = [
    "kopf>=1.38.0",
    "kubernetes>=28.0.0",
    "pydantic>=2.0.0",
    "pyyaml>=6.0",
    "aiohttp>=3.9.0",
    "prometheus-client>=0.20.0",
    "typer[all]>=0.9.0",
]
```

### 3. Sync Dependencies

After modifying pyproject.toml, run:

```bash
cd operator
uv sync
```

This will:
- Update `uv.lock` with resolved dependencies
- Install typer and its dependencies

## Implementation Steps

1. **Open pyproject.toml**
   - File: `operator/pyproject.toml`
   - Find the `dependencies` array

2. **Add typer dependency**
   - Add `"typer[all]>=0.9.0",` to the dependencies list
   - Place it after the existing dependencies
   - Ensure proper comma placement

3. **Sync dependencies**
   ```bash
   cd operator
   uv sync
   ```

4. **Verify installation**
   ```bash
   cd operator
   python -c "import typer; print(f'Typer version: {typer.__version__}')"
   ```

## Validation Checklist

- [ ] `typer[all]>=0.9.0` added to pyproject.toml dependencies
- [ ] `uv sync` completes successfully
- [ ] `uv.lock` is updated with typer and rich
- [ ] Python can import typer: `python -c "import typer"`
- [ ] Python can import rich: `python -c "from rich.console import Console"`

## Expected Changes

### pyproject.toml (diff)

```diff
 dependencies = [
     "kopf>=1.38.0",
     "kubernetes>=28.0.0",
     "pydantic>=2.0.0",
     "pyyaml>=6.0",
     "aiohttp>=3.9.0",
     "prometheus-client>=0.20.0",
+    "typer[all]>=0.9.0",
 ]
```

### uv.lock

The lock file will be automatically updated with:
- typer package
- rich package
- click package (typer dependency)
- Other transitive dependencies

## Common Issues and Solutions

### Issue: uv command not found
**Solution**: Install uv or use pip:
```bash
pip install typer[all]
```

### Issue: Version conflict
**Solution**: Check for conflicting click versions. Typer requires click>=8.0.0.

### Issue: Import error after install
**Solution**: Ensure you're in the correct virtual environment:
```bash
source .venv/bin/activate  # or equivalent
```

## Next Steps

After completing this task:
1. Verify typer works with a quick test
2. Proceed to next prompt: `02_refactor_main_entrypoint.md`

## References

- Typer documentation: https://typer.tiangolo.com/
- Rich documentation: https://rich.readthedocs.io/
- Current pyproject.toml: `operator/pyproject.toml`

