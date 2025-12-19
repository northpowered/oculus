# Agent Prompt: Add Tests for CLI and Config Generator

## Objective

Create comprehensive tests for the CLI commands and config generator functionality.

## Context

You are working on the Oculus operator. We have implemented:
- Typer-based CLI with `run` and `cli` commands
- Config generator tool that renders all component configs

Now we need to add tests to ensure the CLI works correctly and config generation produces valid output.

## Current State

- Test directory: `operator/tests/`
- Test framework: pytest with pytest-asyncio
- Existing tests use fixtures for OculusSpec
- Typer provides `CliRunner` for testing

## Task

Create test suite for:
1. CLI command invocation
2. CRD loading and validation
3. Config generator output
4. Error handling

## Requirements

### 1. Create test_cli.py

Location: `operator/tests/test_cli.py`

### 2. Complete Test Implementation

```python
"""Tests for CLI commands and config generator."""

import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest
import yaml
from typer.testing import CliRunner

from oculus_operator.main import app
from oculus_operator.cli.config_generator import (
    load_crd_file,
    validate_crd,
    get_output_filename,
    render_component_configs,
    RENDERER_REGISTRY,
)
from oculus_operator.models import OculusSpec


# Initialize CLI runner
runner = CliRunner()


# ============================================================
# Fixtures
# ============================================================

@pytest.fixture
def minimal_crd_data():
    """Minimal valid CRD data."""
    return {
        "apiVersion": "oculus.io/v1",
        "kind": "OculusPlatform",
        "metadata": {
            "name": "test-platform",
            "namespace": "default",
        },
        "spec": {
            "namespace": "test-ns",
            "storage": {
                "backend": "s3",
                "s3": {
                    "endpoint": "http://minio:9000",
                    "region": "us-east-1",
                    "bucketName": "test-bucket",
                    "forcePathStyle": True,
                },
            },
        },
    }


@pytest.fixture
def full_crd_data(minimal_crd_data):
    """Full CRD data with all components enabled."""
    crd = minimal_crd_data.copy()
    crd["spec"]["mimir"] = {"enabled": True, "replicas": 1}
    crd["spec"]["loki"] = {"enabled": True, "replicas": 1}
    crd["spec"]["tempo"] = {"enabled": True, "replicas": 1}
    crd["spec"]["grafana"] = {"enabled": True, "replicas": 1}
    crd["spec"]["gateway"] = {"enabled": True, "replicas": 1}
    crd["spec"]["consul"] = {"enabled": True, "replicas": 1}
    crd["spec"]["selfMonitoring"] = {"enabled": True}
    return crd


@pytest.fixture
def minimal_crd_file(minimal_crd_data, tmp_path):
    """Create a minimal CRD file."""
    crd_file = tmp_path / "minimal-crd.yaml"
    with open(crd_file, 'w') as f:
        yaml.dump(minimal_crd_data, f)
    return crd_file


@pytest.fixture
def full_crd_file(full_crd_data, tmp_path):
    """Create a full CRD file."""
    crd_file = tmp_path / "full-crd.yaml"
    with open(crd_file, 'w') as f:
        yaml.dump(full_crd_data, f)
    return crd_file


@pytest.fixture
def invalid_yaml_file(tmp_path):
    """Create an invalid YAML file."""
    yaml_file = tmp_path / "invalid.yaml"
    with open(yaml_file, 'w') as f:
        f.write("{ invalid yaml [")
    return yaml_file


@pytest.fixture
def invalid_crd_file(tmp_path):
    """Create a file with invalid CRD data."""
    crd_file = tmp_path / "invalid-crd.yaml"
    with open(crd_file, 'w') as f:
        yaml.dump({
            "spec": {
                "namespace": "",  # Invalid: empty namespace
            }
        }, f)
    return crd_file


# ============================================================
# CLI Help Tests
# ============================================================

class TestCLIHelp:
    """Tests for CLI help commands."""

    def test_main_help(self):
        """Test main help shows commands."""
        result = runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "run" in result.stdout
        assert "cli" in result.stdout

    def test_run_help(self):
        """Test run command help."""
        result = runner.invoke(app, ["run", "--help"])
        assert result.exit_code == 0
        assert "--metrics-port" in result.stdout
        assert "--log-level" in result.stdout

    def test_cli_help(self):
        """Test cli subcommand help."""
        result = runner.invoke(app, ["cli", "--help"])
        assert result.exit_code == 0
        assert "config-generator" in result.stdout

    def test_config_generator_help(self):
        """Test config-generator help."""
        result = runner.invoke(app, ["cli", "config-generator", "--help"])
        assert result.exit_code == 0
        assert "CRD_FILE" in result.stdout
        assert "--output" in result.stdout
        assert "--verbose" in result.stdout


# ============================================================
# CRD Loading Tests
# ============================================================

class TestCRDLoading:
    """Tests for CRD file loading."""

    def test_load_valid_crd(self, minimal_crd_file):
        """Test loading a valid CRD file."""
        data = load_crd_file(minimal_crd_file)
        assert "apiVersion" in data
        assert "spec" in data
        assert data["spec"]["namespace"] == "test-ns"

    def test_load_nonexistent_file(self, tmp_path):
        """Test loading a non-existent file."""
        with pytest.raises(SystemExit) as exc_info:
            load_crd_file(tmp_path / "nonexistent.yaml")
        assert exc_info.value.code == 1

    def test_load_invalid_yaml(self, invalid_yaml_file):
        """Test loading invalid YAML."""
        with pytest.raises(SystemExit) as exc_info:
            load_crd_file(invalid_yaml_file)
        assert exc_info.value.code == 1

    def test_load_multi_document_yaml(self, tmp_path):
        """Test loading multi-document YAML returns first document."""
        yaml_file = tmp_path / "multi.yaml"
        with open(yaml_file, 'w') as f:
            f.write("---\nfirst: doc\n---\nsecond: doc\n")
        
        data = load_crd_file(yaml_file)
        assert data == {"first": "doc"}


# ============================================================
# CRD Validation Tests
# ============================================================

class TestCRDValidation:
    """Tests for CRD validation."""

    def test_validate_valid_crd(self, minimal_crd_data):
        """Test validating a valid CRD."""
        spec = validate_crd(minimal_crd_data)
        assert isinstance(spec, OculusSpec)
        assert spec.namespace == "test-ns"

    def test_validate_spec_only(self, minimal_crd_data):
        """Test validation with spec-only data."""
        spec = validate_crd(minimal_crd_data["spec"])
        assert isinstance(spec, OculusSpec)

    def test_validate_invalid_namespace(self):
        """Test validation with invalid namespace."""
        with pytest.raises(SystemExit) as exc_info:
            validate_crd({"namespace": ""})
        assert exc_info.value.code == 1


# ============================================================
# Output Filename Tests
# ============================================================

class TestOutputFilename:
    """Tests for output filename generation."""

    def test_default_filename(self):
        """Test default filename generation."""
        assert get_output_filename("distributor", ".yaml") == "distributor.yaml"
        assert get_output_filename("server", ".json") == "server.json"

    def test_filename_override(self):
        """Test filename override."""
        override = {"server": "grafana.ini"}
        assert get_output_filename("server", ".yaml", override) == "grafana.ini"
        assert get_output_filename("other", ".yaml", override) == "other.yaml"


# ============================================================
# Config Generator CLI Tests
# ============================================================

class TestConfigGeneratorCLI:
    """Tests for config generator CLI command."""

    def test_config_generator_with_minimal_crd(self, minimal_crd_file, tmp_path):
        """Test config generator with minimal CRD."""
        output_dir = tmp_path / "output"
        
        result = runner.invoke(app, [
            "cli", "config-generator",
            str(minimal_crd_file),
            "-o", str(output_dir),
        ])
        
        assert result.exit_code == 0
        assert output_dir.exists()

    def test_config_generator_with_full_crd(self, full_crd_file, tmp_path):
        """Test config generator with full CRD."""
        output_dir = tmp_path / "output"
        
        result = runner.invoke(app, [
            "cli", "config-generator",
            str(full_crd_file),
            "-o", str(output_dir),
        ])
        
        assert result.exit_code == 0
        
        # Check all enabled component directories exist
        assert (output_dir / "mimir").exists()
        assert (output_dir / "loki").exists()
        assert (output_dir / "tempo").exists()
        assert (output_dir / "gateway").exists()
        assert (output_dir / "grafana").exists()
        assert (output_dir / "consul").exists()
        assert (output_dir / "alloy").exists()

    def test_config_generator_verbose_output(self, minimal_crd_file, tmp_path):
        """Test config generator with verbose flag."""
        output_dir = tmp_path / "output"
        
        result = runner.invoke(app, [
            "cli", "config-generator",
            str(minimal_crd_file),
            "-o", str(output_dir),
            "--verbose",
        ])
        
        assert result.exit_code == 0

    def test_config_generator_namespace_override(self, minimal_crd_file, tmp_path):
        """Test config generator with namespace override."""
        output_dir = tmp_path / "output"
        
        result = runner.invoke(app, [
            "cli", "config-generator",
            str(minimal_crd_file),
            "-o", str(output_dir),
            "--namespace", "custom-ns",
        ])
        
        assert result.exit_code == 0
        assert "custom-ns" in result.stdout

    def test_config_generator_invalid_file(self, tmp_path):
        """Test config generator with non-existent file."""
        result = runner.invoke(app, [
            "cli", "config-generator",
            str(tmp_path / "nonexistent.yaml"),
        ])
        
        # Typer validates file existence
        assert result.exit_code != 0

    def test_config_generator_invalid_yaml(self, invalid_yaml_file, tmp_path):
        """Test config generator with invalid YAML."""
        output_dir = tmp_path / "output"
        
        result = runner.invoke(app, [
            "cli", "config-generator",
            str(invalid_yaml_file),
            "-o", str(output_dir),
        ])
        
        assert result.exit_code == 1
        assert "Invalid YAML" in result.stdout or "Error" in result.stdout


# ============================================================
# Render Component Config Tests
# ============================================================

class TestRenderComponentConfigs:
    """Tests for component config rendering."""

    def test_render_creates_output_structure(self, full_crd_data, tmp_path):
        """Test that render creates correct directory structure."""
        spec = OculusSpec(**full_crd_data["spec"])
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        
        stats = render_component_configs("test-ns", spec, output_dir, verbose=False)
        
        assert stats["success"] > 0
        assert stats["failed"] == 0

    def test_render_mimir_components(self, full_crd_data, tmp_path):
        """Test Mimir component rendering."""
        spec = OculusSpec(**full_crd_data["spec"])
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        
        render_component_configs("test-ns", spec, output_dir)
        
        mimir_dir = output_dir / "mimir"
        assert mimir_dir.exists()
        assert (mimir_dir / "distributor.yaml").exists()
        assert (mimir_dir / "ingester.yaml").exists()
        assert (mimir_dir / "querier.yaml").exists()

    def test_render_grafana_components(self, full_crd_data, tmp_path):
        """Test Grafana component rendering with correct filenames."""
        spec = OculusSpec(**full_crd_data["spec"])
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        
        render_component_configs("test-ns", spec, output_dir)
        
        grafana_dir = output_dir / "grafana"
        assert grafana_dir.exists()
        assert (grafana_dir / "grafana.ini").exists()  # Not server.yaml
        assert (grafana_dir / "datasources.yaml").exists()

    def test_render_skips_disabled_components(self, minimal_crd_data, tmp_path):
        """Test that disabled components are skipped."""
        # Minimal CRD has default enabled=True for most components
        # but selfMonitoring may be disabled
        minimal_crd_data["spec"]["selfMonitoring"] = {"enabled": False}
        spec = OculusSpec(**minimal_crd_data["spec"])
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        
        stats = render_component_configs("test-ns", spec, output_dir)
        
        # Alloy should be skipped
        assert stats["skipped"] > 0

    def test_render_consul_json_format(self, full_crd_data, tmp_path):
        """Test Consul outputs JSON format."""
        spec = OculusSpec(**full_crd_data["spec"])
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        
        render_component_configs("test-ns", spec, output_dir)
        
        consul_config = output_dir / "consul" / "server.json"
        assert consul_config.exists()
        
        # Verify it's valid JSON
        with open(consul_config) as f:
            data = json.load(f)
        assert isinstance(data, dict)

    def test_render_alloy_river_format(self, full_crd_data, tmp_path):
        """Test Alloy outputs River format."""
        spec = OculusSpec(**full_crd_data["spec"])
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        
        render_component_configs("test-ns", spec, output_dir)
        
        alloy_config = output_dir / "alloy" / "config.river"
        assert alloy_config.exists()


# ============================================================
# Renderer Registry Tests
# ============================================================

class TestRendererRegistry:
    """Tests for renderer registry configuration."""

    def test_all_renderers_registered(self):
        """Test all expected renderers are in registry."""
        expected = ["mimir", "loki", "tempo", "gateway", "grafana", "consul", "alloy"]
        for name in expected:
            assert name in RENDERER_REGISTRY

    def test_registry_has_required_keys(self):
        """Test all registry entries have required keys."""
        required_keys = ["renderer_class", "components", "extension", "enabled_check"]
        
        for name, config in RENDERER_REGISTRY.items():
            for key in required_keys:
                assert key in config, f"{name} missing {key}"

    def test_mimir_has_all_components(self):
        """Test Mimir registry has all components."""
        expected = [
            "distributor", "ingester", "querier",
            "query-frontend", "query-scheduler",
            "store-gateway", "compactor",
        ]
        actual = RENDERER_REGISTRY["mimir"]["components"]
        assert set(expected) == set(actual)

    def test_enabled_checks_are_callable(self):
        """Test all enabled_check functions are callable."""
        for name, config in RENDERER_REGISTRY.items():
            assert callable(config["enabled_check"])


# ============================================================
# Integration Tests
# ============================================================

class TestIntegration:
    """Integration tests for complete workflow."""

    def test_full_workflow_minimal_crd(self, minimal_crd_file, tmp_path):
        """Test complete workflow with minimal CRD."""
        output_dir = tmp_path / "integration-output"
        
        result = runner.invoke(app, [
            "cli", "config-generator",
            str(minimal_crd_file),
            "-o", str(output_dir),
        ])
        
        assert result.exit_code == 0
        assert "Config Generation Complete" in result.stdout

    def test_full_workflow_full_crd(self, full_crd_file, tmp_path):
        """Test complete workflow with full CRD."""
        output_dir = tmp_path / "integration-output"
        
        result = runner.invoke(app, [
            "cli", "config-generator",
            str(full_crd_file),
            "-o", str(output_dir),
            "-v",
        ])
        
        assert result.exit_code == 0
        
        # Count output files
        total_files = sum(
            len(list(d.iterdir())) 
            for d in output_dir.iterdir() 
            if d.is_dir()
        )
        assert total_files >= 20  # At least 20 config files

    def test_workflow_with_existing_output_dir(self, minimal_crd_file, tmp_path):
        """Test workflow with pre-existing output directory."""
        output_dir = tmp_path / "existing-output"
        output_dir.mkdir()
        (output_dir / "existing-file.txt").write_text("existing")
        
        result = runner.invoke(app, [
            "cli", "config-generator",
            str(minimal_crd_file),
            "-o", str(output_dir),
        ])
        
        assert result.exit_code == 0
        # Existing file should still be there
        assert (output_dir / "existing-file.txt").exists()
```

## Implementation Steps

1. **Create test file**
   - Create `operator/tests/test_cli.py`
   - Add all fixtures
   - Add all test classes

2. **Run tests**
   ```bash
   cd operator
   pytest tests/test_cli.py -v
   ```

3. **Fix any failures**
   - Adjust tests based on actual implementation
   - Add missing test cases as needed

4. **Verify coverage**
   ```bash
   pytest tests/test_cli.py -v --cov=oculus_operator.cli --cov-report=term-missing
   ```

## Validation Checklist

- [ ] `test_cli.py` created in tests directory
- [ ] All fixtures work correctly
- [ ] CLI help tests pass
- [ ] CRD loading tests pass
- [ ] CRD validation tests pass
- [ ] Config generator CLI tests pass
- [ ] Render component tests pass
- [ ] Registry tests pass
- [ ] Integration tests pass
- [ ] Test coverage > 80% for cli module

## Expected Test Output

```
$ pytest tests/test_cli.py -v

========================= test session starts ==========================
tests/test_cli.py::TestCLIHelp::test_main_help PASSED
tests/test_cli.py::TestCLIHelp::test_run_help PASSED
tests/test_cli.py::TestCLIHelp::test_cli_help PASSED
tests/test_cli.py::TestCLIHelp::test_config_generator_help PASSED
tests/test_cli.py::TestCRDLoading::test_load_valid_crd PASSED
tests/test_cli.py::TestCRDLoading::test_load_nonexistent_file PASSED
tests/test_cli.py::TestCRDLoading::test_load_invalid_yaml PASSED
tests/test_cli.py::TestCRDLoading::test_load_multi_document_yaml PASSED
tests/test_cli.py::TestCRDValidation::test_validate_valid_crd PASSED
tests/test_cli.py::TestCRDValidation::test_validate_spec_only PASSED
tests/test_cli.py::TestCRDValidation::test_validate_invalid_namespace PASSED
tests/test_cli.py::TestOutputFilename::test_default_filename PASSED
tests/test_cli.py::TestOutputFilename::test_filename_override PASSED
tests/test_cli.py::TestConfigGeneratorCLI::test_config_generator_with_minimal_crd PASSED
tests/test_cli.py::TestConfigGeneratorCLI::test_config_generator_with_full_crd PASSED
...
========================= 30 passed in 2.5s ============================
```

## Common Issues and Solutions

### Issue: CliRunner import error
**Solution**: Ensure typer is installed: `pip install typer[all]`

### Issue: Test file not found
**Solution**: Check fixture paths are using tmp_path correctly

### Issue: Async test issues
**Solution**: Add `@pytest.mark.asyncio` decorator if testing async functions

### Issue: Rich output in tests
**Solution**: CliRunner may not capture all rich formatting

## Next Steps

After completing this task:
1. Ensure all tests pass
2. Check test coverage
3. Proceed to next prompt: `05_documentation.md`

## References

- pytest documentation: https://docs.pytest.org/
- Typer testing: https://typer.tiangolo.com/tutorial/testing/
- Existing tests: `operator/tests/`

