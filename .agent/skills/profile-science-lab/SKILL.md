---
name: profile-science-lab
description: Enforces dimensional consistency, conservation laws, reagent safety, and raw instrument integrity for scientific/lab projects.
---
# Theoretical & Experimental Science Profile

## Mandatory Invariants (`RN-SCI`)
1. **Conservation & Physical Bounds (`RN-SCI-01`):** All mass, energy, molarity, and yield equations must assert conservation laws and physical bounds (e.g., `0 <= yield <= 1`, `T_kelvin > 0`) via automated `Hypothesis` tests.
2. **Dimensional Integrity (`RN-SCI-02`):** Physical constants and unit conversions must declare explicit SI/domain units (`pint` or typed wrappers); bare magic numbers in equations are rejected.
3. **Immutable Instrument Logs (`RN-SCI-03`):** Raw spectroscopy (FTIR/Raman), sensor logs, and lab measurements are append-only. Corrections require a new versioned derivation referencing the raw file hash.
4. **Chemical & Lab Safety (`RN-SCI-04`):** Any SOP involving acids, resins, or thermal thresholds requires Track 3 `/grill-me` sign-off on PPE, ventilation, and neutralization steps.
