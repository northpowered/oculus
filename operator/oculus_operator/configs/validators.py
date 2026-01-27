"""Reusable configuration validators."""

import re
import warnings
from typing import Optional


def validate_duration(v: Optional[str], field_name: str = "duration") -> Optional[str]:
    """
    Validate duration format (e.g., 1s, 5m, 2h, 1d).

    Args:
        v: Duration string to validate
        field_name: Name of field being validated (for error messages)

    Returns:
        Validated duration string

    Raises:
        ValueError: If format is invalid
    """
    if v is None:
        return v

    pattern = r"^(\d+)(s|m|h|d)$"
    if not re.match(pattern, v):
        raise ValueError(
            f"{field_name} must be in format: <number><unit> "
            f"where unit is s (seconds), m (minutes), h (hours), or d (days). "
            f"Examples: '30s', '5m', '2h', '1d'. Got: '{v}'"
        )
    return v


def validate_size(v: Optional[str], field_name: str = "size") -> Optional[str]:
    """
    Validate size format (e.g., 1KB, 10MB, 1GB).

    Args:
        v: Size string to validate
        field_name: Name of field being validated (for error messages)

    Returns:
        Validated size string

    Raises:
        ValueError: If format is invalid
    """
    if v is None:
        return v

    pattern = r"^(\d+)(B|KB|MB|GB|TB|PB)$"
    if not re.match(pattern, v):
        raise ValueError(
            f"{field_name} must be in format: <number><unit> "
            f"where unit is B, KB, MB, GB, TB, or PB. "
            f"Examples: '256KB', '10MB', '1GB'. Got: '{v}'"
        )
    return v


def parse_duration_to_seconds(duration: str) -> int:
    """
    Convert duration string to seconds.

    Args:
        duration: Duration string (e.g., "30s", "5m", "2h", "1d")

    Returns:
        Duration in seconds

    Raises:
        ValueError: If format is invalid
    """
    match = re.match(r"^(\d+)(s|m|h|d)$", duration)
    if not match:
        raise ValueError(f"Invalid duration format: {duration}")

    value = int(match.group(1))
    unit = match.group(2)

    multipliers = {"s": 1, "m": 60, "h": 3600, "d": 86400}
    return value * multipliers[unit]


def parse_size_to_bytes(size: str) -> int:
    """
    Convert size string to bytes.

    Args:
        size: Size string (e.g., "10MB", "1GB")

    Returns:
        Size in bytes

    Raises:
        ValueError: If format is invalid
    """
    match = re.match(r"^(\d+)(B|KB|MB|GB|TB|PB)$", size)
    if not match:
        raise ValueError(f"Invalid size format: {size}")

    value = int(match.group(1))
    unit = match.group(2)

    multipliers = {
        "B": 1,
        "KB": 1024,
        "MB": 1024**2,
        "GB": 1024**3,
        "TB": 1024**4,
        "PB": 1024**5,
    }
    return value * multipliers[unit]


def warn_short_retention(duration_str: str, min_days: int, field_name: str) -> None:
    """
    Warn if retention period is shorter than recommended.

    Args:
        duration_str: Duration string
        min_days: Minimum recommended days
        field_name: Field name for warning message
    """
    seconds = parse_duration_to_seconds(duration_str)
    min_seconds = min_days * 24 * 3600

    if seconds < min_seconds:
        warnings.warn(
            f"{field_name} of '{duration_str}' is quite short. "
            f"Consider at least {min_days} days for production workloads.",
            UserWarning,
            stacklevel=3,
        )


def warn_even_replication_factor(factor: int) -> None:
    """
    Warn if replication factor is even (should be odd for proper quorum).

    Args:
        factor: Replication factor value
    """
    if factor > 1 and factor % 2 == 0:
        warnings.warn(
            f"replication_factor of {factor} is even. "
            f"Consider using odd numbers (3, 5, 7) for proper quorum.",
            UserWarning,
            stacklevel=3,
        )


def validate_service_reference(value: str, namespace: str, field_name: str = "service") -> str:
    """
    Validate that service reference follows correct FQDN format.

    Args:
        value: Service reference string
        namespace: Expected namespace
        field_name: Field name for error messages

    Returns:
        Validated service reference

    Raises:
        ValueError: If format is invalid
    """
    if ".svc.cluster.local" not in value:
        return value  # Not a service reference

    fqdn_pattern = rf"^[\w-]+\.{re.escape(namespace)}\.svc\.cluster\.local(:\d+)?$"

    if not re.match(fqdn_pattern, value):
        raise ValueError(
            f"Invalid service reference in {field_name}: '{value}'. "
            f"Expected format: <service>.{namespace}.svc.cluster.local[:port]"
        )

    return value


def validate_positive_int(value: int, field_name: str, min_value: int = 1) -> int:
    """
    Validate that integer is positive and above minimum.

    Args:
        value: Integer value to validate
        field_name: Field name for error messages
        min_value: Minimum allowed value

    Returns:
        Validated integer

    Raises:
        ValueError: If value is below minimum
    """
    if value < min_value:
        raise ValueError(
            f"{field_name} must be >= {min_value}, got {value}"
        )
    return value

