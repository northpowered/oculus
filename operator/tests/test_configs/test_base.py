"""Tests for base configuration classes."""

import pytest
import yaml
from oculus_operator.configs.base import BaseConfig, LogLevel


class TestLogLevel:
    """Tests for LogLevel enum."""
    
    def test_valid_levels(self):
        """Test that all log levels are defined correctly."""
        assert LogLevel.DEBUG == "debug"
        assert LogLevel.INFO == "info"
        assert LogLevel.WARN == "warn"
        assert LogLevel.ERROR == "error"
    
    def test_case_handling(self):
        """Test that Pydantic handles log level cases."""
        from pydantic import BaseModel
        
        class TestConfig(BaseModel):
            level: LogLevel = LogLevel.INFO
        
        # Should handle exact match
        config = TestConfig(level="debug")
        assert config.level == LogLevel.DEBUG
        
        # Should handle INFO as well
        config2 = TestConfig(level="info")
        assert config2.level == LogLevel.INFO


class TestBaseConfig:
    """Tests for BaseConfig base class."""
    
    def test_to_yaml(self):
        """Test YAML serialization."""
        class SimpleConfig(BaseConfig):
            name: str
            value: int
        
        config = SimpleConfig(name="test", value=42)
        yaml_output = config.to_yaml()
        
        assert "name: test" in yaml_output
        assert "value: 42" in yaml_output
        
        # Verify it's valid YAML
        parsed = yaml.safe_load(yaml_output)
        assert parsed["name"] == "test"
        assert parsed["value"] == 42
    
    def test_to_dict_excludes_none(self):
        """Test that to_dict excludes None values."""
        from typing import Optional
        
        class ConfigWithOptional(BaseConfig):
            required: str
            optional: Optional[str] = None
        
        config = ConfigWithOptional(required="test")
        result = config.to_dict()
        
        assert "required" in result
        assert "optional" not in result  # Should be excluded
    
    def test_to_dict_includes_none_when_specified(self):
        """Test that to_dict can include None values."""
        from typing import Optional
        
        class ConfigWithOptional(BaseConfig):
            required: str
            optional: Optional[str] = None
        
        config = ConfigWithOptional(required="test")
        result = config.to_dict(exclude_none=False)
        
        assert "required" in result
        assert "optional" in result
        assert result["optional"] is None
    
    def test_extra_fields_forbidden(self):
        """Test that extra fields are rejected."""
        from pydantic import ValidationError
        
        class StrictConfig(BaseConfig):
            name: str
        
        with pytest.raises(ValidationError):
            StrictConfig(name="test", unknown_field="value")
    
    def test_nested_config_serialization(self):
        """Test nested configuration serialization."""
        class NestedConfig(BaseConfig):
            inner_value: str
        
        class OuterConfig(BaseConfig):
            outer_value: str
            nested: NestedConfig
        
        config = OuterConfig(
            outer_value="outer",
            nested=NestedConfig(inner_value="inner")
        )
        
        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)
        
        assert parsed["outer_value"] == "outer"
        assert parsed["nested"]["inner_value"] == "inner"
    
    def test_yaml_preserves_types(self):
        """Test that YAML serialization preserves types."""
        class TypedConfig(BaseConfig):
            string_field: str
            int_field: int
            bool_field: bool
            float_field: float
        
        config = TypedConfig(
            string_field="test",
            int_field=42,
            bool_field=True,
            float_field=3.14
        )
        
        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)
        
        assert isinstance(parsed["string_field"], str)
        assert isinstance(parsed["int_field"], int)
        assert isinstance(parsed["bool_field"], bool)
        assert isinstance(parsed["float_field"], float)

