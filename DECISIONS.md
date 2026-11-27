# Decision log

| Date | Decision | Reason |
| --- | --- | --- |
| 2026-11-30 | Build the Power BI dashboard on Windows (Power BI Desktop is Windows-only). | Tooling constraint. |
| 2026-11-30 | `fact_performance` holds real organisations only; SPC results go in `fact_spc`, which includes a synthetic `CLUSTER` series. | Prevents double counting when DAX sums numerators and denominators for the cluster. |
| 2026-11-30 | Use all A&E types for the 4-hour measure. ICB-level scope (acute trusts only vs all providers in the footprint): TO DECIDE in Phase 1. | The national 4-hour target is measured across all types. |
| 2026-11-30 | 12-hour measure source: TO CONFIRM in Phase 1 (ECDS supplementary, Type 1 & 2). | Must match how the England figure is published. |
| 2026-11-30 | Cancer history starts October 2023. | New standards began then; avoids a break in the series. |
