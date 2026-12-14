from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pytest
import yaml
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

settings.register_profile(
    "ci",
    max_examples=200,
    derandomize=True,
    database=None,
    suppress_health_check=[HealthCheck.too_slow],
)
settings.register_profile("default", max_examples=100)
settings.load_profile(os.getenv("HYPOTHESIS_PROFILE", "default"))

CONTRACT_PATH = Path("contracts/domain_contract.yaml")
VALID_PERMS = frozenset({"rw", "r", "none"})
ALLOWED_FIELD_META_KEYS = frozenset({"access", "type", "pii", "unit", "bounds", "description"})


def load_domain_contract() -> dict[str, Any]:
    """Load and type-narrow contracts/domain_contract.yaml."""
    assert CONTRACT_PATH.exists(), f"Missing contract file: {CONTRACT_PATH}"
    with CONTRACT_PATH.open("r", encoding="utf-8") as f:
        data: Any = yaml.safe_load(f)
    assert isinstance(data, dict), "Contract root must be a YAML mapping."
    return data


def _validate_role_map(role_map: dict[Any, Any], roles: set[str], context: str) -> None:
    assert all(isinstance(k, str) for k in role_map), f"Non-string role key in {context}"
    assert set(role_map.keys()) == roles, (
        f"Role mismatch in {context}: expected {roles}, got {set(role_map.keys())}"
    )
    invalid = {str(v) for v in role_map.values()} - VALID_PERMS
    assert not invalid, f"Invalid permission(s) {invalid} in {context}"


def test_contract_schema_sync() -> None:
    """
    RN-01 Baseline Check: Ensures contracts/domain_contract.yaml is well-formed
    and defines valid permissions ('rw', 'r', 'none') or typed multi-domain
    field descriptors with strict key and bounds validation.
    """
    contract = load_domain_contract()
    raw_roles = contract.get("roles", [])
    assert isinstance(raw_roles, list) and raw_roles, "Contract must define at least one role."
    assert all(isinstance(r, str) and r for r in raw_roles), "All roles must be non-empty strings."
    roles = set(raw_roles)

    never_expose = contract.get("never_expose", {})
    assert isinstance(never_expose, dict), "never_expose must be a mapping."
    for entity_name, hidden_fields in never_expose.items():
        assert isinstance(entity_name, str) and isinstance(hidden_fields, list), (
            f"Invalid never_expose entry for {entity_name!r}."
        )

    entities = contract.get("entities", {})
    assert isinstance(entities, dict), "entities must be a mapping."
    for entity_name, entity_def in entities.items():
        assert isinstance(entity_def, dict), f"Entity '{entity_name}' must be a mapping."
        fields = entity_def.get("fields", {})
        assert isinstance(fields, dict) and fields, (
            f"Entity '{entity_name}' must declare at least one field."
        )
        for field_name, field_spec in fields.items():
            context = f"{entity_name}.{field_name}"
            assert isinstance(field_spec, dict), f"Field spec for {context} must be a mapping."

            if set(field_spec.keys()) & roles:
                _validate_role_map(field_spec, roles, context)
                continue

            unknown_keys = set(field_spec.keys()) - ALLOWED_FIELD_META_KEYS
            assert not unknown_keys, f"Unknown field descriptor key(s) {unknown_keys} in {context}"

            if "access" in field_spec:
                access = field_spec["access"]
                assert isinstance(access, dict), f"'access' must be a mapping in {context}"
                _validate_role_map(access, roles, f"{context}.access")

            if "pii" in field_spec:
                assert isinstance(field_spec["pii"], bool), f"'pii' must be boolean in {context}"

            if "bounds" in field_spec:
                bounds = field_spec["bounds"]
                assert isinstance(bounds, dict), f"'bounds' must be a mapping in {context}"
                low = bounds.get("min")
                high = bounds.get("max")
                if low is not None:
                    assert isinstance(low, (int, float)), (
                        f"'bounds.min' must be numeric in {context}"
                    )
                if high is not None:
                    assert isinstance(high, (int, float)), (
                        f"'bounds.max' must be numeric in {context}"
                    )
                if low is not None and high is not None:
                    assert low <= high, f"Invalid bounds in {context}: min ({low}) > max ({high})"


def validate_conservation_transition(initial_qty: float, next_qty: float) -> None:
    """Legacy helper retained for numerical non-negativity checks."""
    if initial_qty < 0 or next_qty < 0:
        raise ValueError("Quantities must be non-negative.")
    if next_qty > initial_qty:
        raise ValueError(f"next_qty ({next_qty}) exceeds initial_qty ({initial_qty})")


def test_rn02_local_only_contract() -> None:
    """
    RN-02: Verify domain contract enforces local-only runtime protection
    (sensitive runtime paths and host env vars are listed in never_expose).
    """
    contract = load_domain_contract()
    never_expose = contract.get("never_expose", {})
    runtime_hidden = set(never_expose.get("SystemRuntime", []))
    required_hidden = {"temp_root_abs_path", "internal_error_traceback", "host_env_vars"}
    assert required_hidden.issubset(runtime_hidden)


def validate_upload_size(file_size_bytes: int, max_file_size_mb: int) -> None:
    """RN-03: Enforce configurable max_file_size_mb within contract bounds [1, 2048]."""
    if not (1 <= max_file_size_mb <= 2048):
        raise ValueError("RN-03 Violation: max_file_size_mb out of contract bounds [1, 2048].")
    if file_size_bytes < 1 or file_size_bytes > max_file_size_mb * 1024 * 1024:
        raise ValueError("RN-03 Violation: file_size_bytes exceeds configured limit or is empty.")


@given(
    max_mb=st.integers(min_value=1, max_value=2048),
    excess_bytes=st.integers(min_value=1, max_value=10_000_000),
)
def test_rn03_file_size_bounds_property(max_mb: int, excess_bytes: int) -> None:
    """Property-Based Test (RN-03): Rejects any upload exceeding max_file_size_mb."""
    limit_bytes = max_mb * 1024 * 1024
    validate_upload_size(limit_bytes, max_mb)
    with pytest.raises(ValueError, match="RN-03"):
        validate_upload_size(limit_bytes + excess_bytes, max_mb)


def validate_ttl_seconds(ttl_seconds: int) -> None:
    """RN-04: Enforce ephemeral temp TTL bounds [30, 86400] seconds."""
    if not (30 <= ttl_seconds <= 86400):
        raise ValueError("RN-04 Violation: temp_ttl_seconds out of bounds [30, 86400].")


@given(ttl=st.integers(min_value=30, max_value=86400))
def test_rn04_ttl_bounds_property(ttl: int) -> None:
    """Property-Based Test (RN-04): Valid TTLs within [30, 86400] always pass."""
    validate_ttl_seconds(ttl)


def sanitize_filename(raw_name: str) -> str:
    """RN-05: Strip directory components and reject traversal or null bytes."""
    if "\x00" in raw_name:
        raise ValueError("RN-05 Violation: null byte in filename.")
    cleaned = raw_name.replace("\\", "/").split("/")[-1]
    if cleaned in {"", ".", ".."}:
        raise ValueError("RN-05 Violation: invalid or traversal filename.")
    return cleaned


@given(segment=st.text(min_size=1, max_size=64).filter(lambda s: "/" not in s and "\\" not in s))
def test_rn05_safe_filename_isolation_property(segment: str) -> None:
    """Property-Based Test (RN-05): Sanitized filenames exclude separators and traversal."""
    candidate = f"../../{segment}"
    if "\x00" in candidate or segment in {".", ".."}:
        with pytest.raises(ValueError, match="RN-05"):
            sanitize_filename(candidate)
    else:
        result = sanitize_filename(candidate)
        assert "/" not in result and "\\" not in result and result not in {"", ".", ".."}
