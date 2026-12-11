# Changelog

## v0.2.0 — 2026-12-10

- Exported full register/bitfield names: `map/register_map.csv`, `map/register_fields.csv`.
- Exported fixed-row map, per-card values and cross-card differences.
- Exported bit-level Chain-1/Chain-2 maps and die-local Chain-23/33 records.
- Per-card plain 6144-dword window, named non-zero fuses, decoded FF/IFF records.
- Added measured lock-stack map (PLMs/DSOV), glossary/field dictionary, IFF/aux-chain notes,
  errata/corrected-claims page, prior-work/attribution page, contributors and citation.
- Added `tools/repo_guard.py` to CI (no blobs/keys/unmasked KFUSE), and deterministic checksums.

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
