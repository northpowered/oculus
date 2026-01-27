"""Tests for configuration validators."""

import pytest
import warnings
from oculus_operator.configs.validators import (
    validate_duration,
    validate_size,
    parse_duration_to_seconds,
    parse_size_to_bytes,
    warn_short_retention,
    warn_even_replication_factor,
    validate_service_reference,
    validate_positive_int,
)


class TestDurationValidator:
    """Test duration validation."""

    def test_valid_durations(self):
        """Test valid duration formats."""
        assert validate_duration("30s") == "30s"
        assert validate_duration("5m") == "5m"
        assert validate_duration("2h") == "2h"
        assert validate_duration("1d") == "1d"
        assert validate_duration("100s") == "100s"

    def test_none_duration(self):
        """Test None duration passes through."""
        assert validate_duration(None) == None

    def test_invalid_durations(self):
        """Test invalid duration formats raise ValueError."""
        with pytest.raises(ValueError, match="must be in format"):
            validate_duration("30")  # Missing unit

        with pytest.raises(ValueError, match="must be in format"):
            validate_duration("30x")  # Invalid unit

        with pytest.raises(ValueError, match="must be in format"):
            validate_duration("abc")  # Not a number

        with pytest.raises(ValueError, match="must be in format"):
            validate_duration("s30")  # Wrong order

    def test_custom_field_name(self):
        """Test custom field name appears in error."""
        with pytest.raises(ValueError, match="my_timeout"):
            validate_duration("invalid", "my_timeout")


class TestSizeValidator:
    """Test size validation."""

    def test_valid_sizes(self):
        """Test valid size formats."""
        assert validate_size("1B") == "1B"
        assert validate_size("1KB") == "1KB"
        assert validate_size("10MB") == "10MB"
        assert validate_size("1GB") == "1GB"
        assert validate_size("100TB") == "100TB"
        assert validate_size("5PB") == "5PB"

    def test_none_size(self):
        """Test None size passes through."""
        assert validate_size(None) == None

    def test_invalid_sizes(self):
        """Test invalid size formats raise ValueError."""
        with pytest.raises(ValueError, match="must be in format"):
            validate_size("10")  # Missing unit

        with pytest.raises(ValueError, match="must be in format"):
            validate_size("10mb")  # Lowercase not allowed

        with pytest.raises(ValueError, match="must be in format"):
            validate_size("MB10")  # Wrong order

    def test_custom_field_name(self):
        """Test custom field name appears in error."""
        with pytest.raises(ValueError, match="buffer_size"):
            validate_size("invalid", "buffer_size")


class TestParseDurationToSeconds:
    """Test duration parsing."""

    def test_parse_seconds(self):
        """Test parsing seconds."""
        assert parse_duration_to_seconds("30s") == 30
        assert parse_duration_to_seconds("1s") == 1

    def test_parse_minutes(self):
        """Test parsing minutes."""
        assert parse_duration_to_seconds("5m") == 300
        assert parse_duration_to_seconds("1m") == 60

    def test_parse_hours(self):
        """Test parsing hours."""
        assert parse_duration_to_seconds("2h") == 7200
        assert parse_duration_to_seconds("1h") == 3600

    def test_parse_days(self):
        """Test parsing days."""
        assert parse_duration_to_seconds("1d") == 86400
        assert parse_duration_to_seconds("7d") == 604800

    def test_parse_invalid(self):
        """Test parsing invalid duration."""
        with pytest.raises(ValueError, match="Invalid duration format"):
            parse_duration_to_seconds("invalid")


class TestParseSizeToBytes:
    """Test size parsing."""

    def test_parse_bytes(self):
        """Test parsing bytes."""
        assert parse_size_to_bytes("100B") == 100

    def test_parse_kilobytes(self):
        """Test parsing kilobytes."""
        assert parse_size_to_bytes("1KB") == 1024
        assert parse_size_to_bytes("10KB") == 10240

    def test_parse_megabytes(self):
        """Test parsing megabytes."""
        assert parse_size_to_bytes("1MB") == 1048576
        assert parse_size_to_bytes("10MB") == 10485760

    def test_parse_gigabytes(self):
        """Test parsing gigabytes."""
        assert parse_size_to_bytes("1GB") == 1073741824

    def test_parse_terabytes(self):
        """Test parsing terabytes."""
        assert parse_size_to_bytes("1TB") == 1099511627776

    def test_parse_petabytes(self):
        """Test parsing petabytes."""
        assert parse_size_to_bytes("1PB") == 1125899906842624

    def test_parse_invalid(self):
        """Test parsing invalid size."""
        with pytest.raises(ValueError, match="Invalid size format"):
            parse_size_to_bytes("invalid")


class TestWarnShortRetention:
    """Test retention warning."""

    def test_short_retention_warns(self):
        """Test that short retention triggers warning."""
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            warn_short_retention("1d", 7, "test_field")
            assert len(w) == 1
            assert "quite short" in str(w[0].message)
            assert "7 days" in str(w[0].message)

    def test_adequate_retention_no_warn(self):
        """Test that adequate retention doesn't warn."""
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            warn_short_retention("168h", 7, "test_field")  # Exactly 7 days
            assert len(w) == 0


class TestWarnEvenReplicationFactor:
    """Test replication factor warning."""

    def test_even_factor_warns(self):
        """Test that even factors trigger warning."""
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            warn_even_replication_factor(4)
            assert len(w) == 1
            assert "even" in str(w[0].message)
            assert "odd numbers" in str(w[0].message)

    def test_odd_factor_no_warn(self):
        """Test that odd factors don't warn."""
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            warn_even_replication_factor(3)
            assert len(w) == 0

    def test_one_factor_no_warn(self):
        """Test that factor of 1 doesn't warn."""
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            warn_even_replication_factor(1)
            assert len(w) == 0


class TestValidateServiceReference:
    """Test service reference validation."""

    def test_valid_service_reference(self):
        """Test valid service references."""
        ref = "mimir-distributor.oculus.svc.cluster.local:8080"
        result = validate_service_reference(ref, "oculus")
        assert result == ref

    def test_valid_without_port(self):
        """Test valid service reference without port."""
        ref = "loki-querier.production.svc.cluster.local"
        result = validate_service_reference(ref, "production")
        assert result == ref

    def test_non_service_reference_passes(self):
        """Test non-service references pass through."""
        assert validate_service_reference("http://example.com", "oculus") == "http://example.com"
        assert validate_service_reference("localhost:9000", "oculus") == "localhost:9000"

    def test_invalid_namespace(self):
        """Test invalid namespace in service reference."""
        with pytest.raises(ValueError, match="Invalid service reference"):
            validate_service_reference(
                "mimir.wrong-namespace.svc.cluster.local",
                "oculus"
            )

    def test_invalid_format(self):
        """Test completely invalid service reference."""
        with pytest.raises(ValueError, match="Invalid service reference"):
            validate_service_reference(
                "invalid.svc.cluster.local",  # Missing namespace
                "oculus"
            )


class TestValidatePositiveInt:
    """Test positive integer validation."""

    def test_valid_positive_int(self):
        """Test valid positive integers."""
        assert validate_positive_int(1, "test") == 1
        assert validate_positive_int(100, "test") == 100
        assert validate_positive_int(10, "test", min_value=5) == 10

    def test_zero_fails_by_default(self):
        """Test zero fails with default min_value of 1."""
        with pytest.raises(ValueError, match="must be >= 1"):
            validate_positive_int(0, "test_field")

    def test_negative_fails(self):
        """Test negative values fail."""
        with pytest.raises(ValueError, match="must be >="):
            validate_positive_int(-1, "test_field")

    def test_custom_min_value(self):
        """Test custom minimum value."""
        with pytest.raises(ValueError, match="must be >= 10"):
            validate_positive_int(5, "test_field", min_value=10)

        assert validate_positive_int(10, "test_field", min_value=10) == 10


class TestIntegrationScenarios:
    """Test realistic validation scenarios."""

    def test_validate_ingestion_rate_burst(self):
        """Test validating ingestion rate and burst relationship."""
        rate = 10000
        burst = 20000

        # Both should be positive
        assert validate_positive_int(rate, "ingestion_rate") == rate
        assert validate_positive_int(burst, "ingestion_burst_size") == burst

        # Burst should be >= rate (would be validated in model)
        assert burst >= rate

    def test_validate_heartbeat_timing(self):
        """Test validating heartbeat period vs timeout."""
        period = "15s"
        timeout = "1m"

        # Both should be valid durations
        assert validate_duration(period, "heartbeat_period") == period
        assert validate_duration(timeout, "heartbeat_timeout") == timeout

        # Timeout should be > period (would be validated in model)
        period_secs = parse_duration_to_seconds(period)
        timeout_secs = parse_duration_to_seconds(timeout)
        assert timeout_secs > period_secs

    def test_validate_retention_period(self):
        """Test validating retention period with warning."""
        # Short retention should warn
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            duration = validate_duration("24h", "retention_period")
            warn_short_retention(duration, 7, "retention_period")
            assert duration == "24h"
            assert len(w) == 1

