---
name: profile-data-science
description: Enforces anti-data-leakage, reproducibility, and baseline benchmarks for ML, chemometrics, and quantitative research.
---
# Data Science & Quantitative Research Profile

## Mandatory Invariants (`RN-DS`)
1. **Zero Data Leakage (`RN-DS-01`):** Scalers, PCA, imputers, and feature selectors MUST fit strictly inside training folds (`sklearn.pipeline.Pipeline` / `TimeSeriesSplit`). Fitting on full datasets is a Critical rejection.
2. **Deterministic Reproducibility (`RN-DS-02`):** Every stochastic split, model init, and simulation must declare an explicit `random_state` / seed in `contracts/domain_contract.yaml`.
3. **Baseline & Out-of-Sample Gate (`RN-DS-03`):** No model or trading strategy promotes to Track 2 completion unless it beats the documented naive baseline on out-of-sample validation metrics (e.g., F1, RMSE, Sharpe, max drawdown) without overfitting.
4. **Raw Data Immutability (`RN-DS-04`):** `data/raw/` is read-only. Feature matrices write to `data/processed/` with SHA-256 manifest hashes.
