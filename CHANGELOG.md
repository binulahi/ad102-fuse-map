# Changelog

## v0.1.0 — 2026-12-10

Initial public corpus.

- Read-only collector, portable verifier, differential solver.
- Fixed-row map (860 fields) validated across three AD102 dies.
- Chain-1 floorsweep 100% (115/115; bit 378 = `TPC_GPC4_RECONFIG`).
- Chain-2 cross-die attribution: 158/417 one-bits, 46 uniquely located fields.
- Per-die defect atlas and unlock ceilings:
  `37c3` 61–62 TPC, `df9c` 70–71, `1f74` 71–72.
- Masked datasets with PDI provenance; KFUSE rows zeroed by policy.
- GitHub Actions: per-card verification + generated-file drift check; Pages site.
