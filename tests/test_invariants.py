import pytest
import yaml
from pathlib import Path
from hypothesis import given, strategies as st

CONTRACT_PATH = Path("contracts/domain_contract.yaml")


def load_domain_contract() -> dict:
    assert CONTRACT_PATH.exists(), f"Missing contract file: {CONTRACT_PATH}"
    with CONTRACT_PATH.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def test_contract_structure_valid():
    """
    RN-01 Baseline Check: Ensures contracts/domain_contract.yaml is well-formed
    and defines valid permissions ('rw', 'r', 'none') for every declared role.
    """
    contract = load_domain_contract()
    roles = set(contract.get("roles", []))
    assert roles, "Contract must define at least one role."

    valid_perms = {"rw", "r", "none"}
    for entity_name, entity_def in contract.get("entities", {}).items():
        fields = entity_def.get("fields", {})
        assert fields, f"Entity '{entity_name}' must declare at least one field."
        for field_name, role_map in fields.items():
            assert set(role_map.keys()) == roles, (
                f"Role mismatch in {entity_name}.{field_name}: "
                f"expected {roles}, got {set(role_map.keys())}"
            )
            invalid = set(role_map.values()) - valid_perms
            assert not invalid, (
                f"Invalid permission(s) {invalid} in {entity_name}.{field_name}"
            )


def validate_conservation_transition(initial_qty: float, next_qty: float) -> None:
    """Domain invariant validator (RN-02): output quantity cannot exceed intake."""
    if next_qty > initial_qty:
        raise ValueError(
            f"RN-02 Violation: next_qty ({next_qty}) exceeds initial_qty ({initial_qty})"
        )


@given(
    initial_qty=st.floats(min_value=0.01, max_value=1e6, allow_nan=False, allow_infinity=False),
    excess=st.floats(min_value=0.0001, max_value=1e6, allow_nan=False, allow_infinity=False),
)
def test_rn02_conservation_property(initial_qty: float, excess: float):
    """
    Property-Based Invariant Test (RN-02):
    Falsifies any transition where output quantity exceeds initial intake across
    hundreds of randomized floating-point edge cases.
    """
    with pytest.raises(ValueError, match="RN-02"):
        validate_conservation_transition(initial_qty, initial_qty + excess)
