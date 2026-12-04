# Canonical Business Rules & Domain Invariants (`RN-XX`)

> **Source of Truth:** Every rule listed here MUST have a corresponding automated test or property check in `tests/test_invariants.py`.

---

## 1. Domain Overview & Entity Relationships

*(Replace this section during project bootstrap with your domain description and ERD.)*

```text
[ Entity A ] 1 ────< * [ Entity B ]
```

---

## 2. Invariant Catalog (`RN-01` .. `RN-NN`)

### `RN-01`: Contract Coverage & Zero Undeclared Exposure
- **Rule:** Every persisted model field, API response attribute, or certified dataset column must be explicitly declared in `contracts/domain_contract.yaml` (`fields` or `never_expose`).
- **Verification:** `tests/test_invariants.py::test_contract_schema_sync`

### `RN-02`: Upper-Bound / Conservation Invariant *(Template Example)*
- **Rule:** For any stateful quantity transfer or transformation, `output_quantity <= input_quantity` unless an explicit, audited augmentation rule applies.
- **Verification:** `tests/test_invariants.py::test_rn02_conservation_property`

---

## 3. Evolution & Deprecation Policy
- Existing `RN-XX` identifiers are **never** renumbered.
- Modifying or retiring an `RN-XX` rule requires **Track 3** (`/grill-me` + formal `ADR-NNN`).
