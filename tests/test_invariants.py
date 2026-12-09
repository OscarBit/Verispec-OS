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
    """Domain invariant validator (RN-02): output quantity cannot exceed intake."""
    if initial_qty < 0 or next_qty < 0:
        raise ValueError("RN-02 Violation: quantities must be non-negative.")
    if next_qty > initial_qty:
        raise ValueError(
            f"RN-02 Violation: next_qty ({next_qty}) exceeds initial_qty ({initial_qty})"
        )


@given(
    initial_qty=st.floats(min_value=0.01, max_value=1e6, allow_nan=False, allow_infinity=False),
    excess=st.floats(min_value=0.0001, max_value=1e6, allow_nan=False, allow_infinity=False),
)
def test_rn02_conservation_property(initial_qty: float, excess: float) -> None:
    """
    Property-Based Invariant Test (RN-02):
    Falsifies any transition where output quantity exceeds initial intake across
    randomized floating-point edge cases.
    """
    with pytest.raises(ValueError, match="RN-02"):
        validate_conservation_transition(initial_qty, initial_qty + excess)


@given(
    initial_qty=st.floats(min_value=0.0, max_value=1e6, allow_nan=False, allow_infinity=False),
    ratio=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
)
def test_rn02_valid_conservation_property(initial_qty: float, ratio: float) -> None:
    """Property-Based Invariant Test (RN-02): valid non-negative reductions always pass."""
    validate_conservation_transition(initial_qty, initial_qty * ratio)
