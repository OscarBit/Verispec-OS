---
name: profile-data-eng
description: Enforces Medallion data contracts, PII masking, idempotent pipelines, and schema drift gates for Databricks/Iceberg/dbt.
---
# Data Engineering & BI Profile

## Mandatory Invariants (`RN-DE`)
1. **Contract-First Schemas (`RN-DE-01`):** Every Bronze, Silver, and Gold table schema must be declared in `contracts/domain_contract.yaml` (or dbt `schema.yml`). Breaking column removals or type narrows require Track 3 `/grill-me` + ADR.
2. **PII Governance (`RN-DE-02`):** Columns tagged `pii: true` must be hashed, tokenized, or masked via row/column access policies before entering Gold or BI semantic layers.
3. **Idempotent Ingestion (`RN-DE-03`):** Re-running any batch or streaming pipeline over the same partition/watermark must produce identical target state without duplicate records (`MERGE` / deterministic overwrite).
4. **Certified Semantic Layer (`RN-DE-04`):** BI dashboards and executive reports must query certified Gold models only—never raw Bronze tables.
