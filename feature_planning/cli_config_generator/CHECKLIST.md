# CLI Config Generator Implementation Checklist

## Phase 1: Add Typer Dependency

- [ ] Add `typer[all]>=0.9.0` to pyproject.toml dependencies
- [ ] Run `uv sync` to update lock file
- [ ] Verify typer imports work

## Phase 2: Refactor Main Entrypoint

- [ ] Create `cli/` directory in oculus_operator
- [ ] Create `cli/__init__.py` with cli_app Typer instance
- [ ] Refactor `main.py` to use Typer
- [ ] Move existing startup logic to `run` command
- [ ] Add cli subcommand group
- [ ] Verify `python main.py run` works (backward compatibility)
- [ ] Verify `python main.py --help` shows both commands

## Phase 3: Implement Config Generator

- [ ] Create `cli/config_generator.py`
- [ ] Implement CRD file loading
- [ ] Implement YAML parsing
- [ ] Implement OculusSpec validation
- [ ] Create renderer registry with all components:
  - [ ] Mimir (7 components)
  - [ ] Loki (5 components)
  - [ ] Tempo (5 components)
  - [ ] Gateway/Traefik (2 components)
  - [ ] Grafana (2 components)
  - [ ] Consul (1 component)
  - [ ] Alloy (1 component)
- [ ] Implement output directory creation
- [ ] Implement config file writing
- [ ] Add progress output with Rich
- [ ] Add error handling for validation failures
- [ ] Add error handling for rendering failures
- [ ] Test with example CRD files

## Phase 4: Add Tests

- [ ] Create `tests/test_cli.py`
- [ ] Test `run` command invocation
- [ ] Test `cli config-generator` command
- [ ] Test CRD file loading
- [ ] Test CRD validation errors
- [ ] Test output directory creation
- [ ] Test all renderers are called for enabled components
- [ ] Test disabled components are skipped
- [ ] Test output file structure
- [ ] Test with minimal CRD
- [ ] Test with full CRD

## Phase 5: Documentation

- [ ] Update operator README with CLI usage
- [ ] Add CLI reference documentation
- [ ] Add examples for common use cases
- [ ] Document output file structure
- [ ] Add troubleshooting section

## Phase 6: Update Dockerfile and Helm Chart

- [ ] Update Dockerfile to use ENTRYPOINT + CMD pattern
- [ ] Dockerfile ENTRYPOINT: `["uv", "run", "python", "-m", "oculus_operator.main"]`
- [ ] Dockerfile CMD: `["run"]`
- [ ] Test Docker image locally
- [ ] Verify `docker run <image> --help` shows CLI help
- [ ] Verify `docker run <image> run` starts operator
- [ ] Update `helm/oculus-operator/values.yaml` with command/args options
- [ ] Update `helm/oculus-operator/templates/deployment.yaml` with command/args support
- [ ] Test Helm template generation
- [ ] Test Helm install with default values
- [ ] Test Helm install with custom args override

## Validation Criteria

### Functional Requirements

- [ ] `python main.py run` starts the Kopf operator
- [ ] `python main.py cli config-generator <crd>` generates configs
- [ ] Output organized by component directory
- [ ] All enabled components have configs generated
- [ ] Disabled components are skipped
- [ ] CRD validation errors shown clearly
- [ ] Rendering errors handled gracefully

### Quality Requirements

- [ ] All tests pass
- [ ] No regressions in operator functionality
- [ ] CLI help text is clear and useful
- [ ] Error messages are actionable
- [ ] Output is well-formatted with Rich

## Files Changed/Created

### New Files

- [ ] `operator/oculus_operator/cli/__init__.py`
- [ ] `operator/oculus_operator/cli/config_generator.py`
- [ ] `operator/tests/test_cli.py`
- [ ] `operator/docs/cli-reference.md`

### Modified Files

- [ ] `operator/pyproject.toml` (add typer dependency)
- [ ] `operator/oculus_operator/main.py` (refactor for Typer)
- [ ] `operator/README.md` (add CLI usage)
- [ ] `operator/Dockerfile` (update CMD to ENTRYPOINT + CMD)
- [ ] `helm/oculus-operator/values.yaml` (add command/args options)
- [ ] `helm/oculus-operator/templates/deployment.yaml` (add command/args support)

## Test Commands

```bash
# Verify dependency
cd operator
uv sync
python -c "import typer; print(typer.__version__)"

# Test run command
python -m oculus_operator.main run --help

# Test config generator
python -m oculus_operator.main cli config-generator --help
python -m oculus_operator.main cli config-generator ../examples/crd/oculus-platform.yaml -o ./test-output

# Run tests
pytest tests/test_cli.py -v

# Test Docker image
docker build -t oculus-operator:test -f operator/Dockerfile operator/
docker run oculus-operator:test --help
docker run oculus-operator:test run --help

# Test Helm chart
helm template oculus-operator ./helm/oculus-operator
```

## Progress Tracking

| Phase | Started | Completed | Notes |
|-------|---------|-----------|-------|
| 1. Typer Dependency | | | |
| 2. Refactor Main | | | |
| 3. Config Generator | | | |
| 4. Tests | | | |
| 5. Documentation | | | |
| 6. Dockerfile & Helm | | | |

