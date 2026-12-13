# Changelog

## v0.4.0 — 2026-12-12

Strict clean-room refactor, pure read-only scope, and metadata/PLM/site fixes.

- **Strict clean-room schema:** Removed bulk vendor-derived coordinate tables and generator
  (`tools/field_table.json`, `tools/gen_field_table.py`, `map/register_map.csv`,
  `map/register_fields.csv`, `map/fixed_row_map.csv`, `map/fixed_differences.csv`, and their
  `site/data/*.json` mirrors). Replaced with `tools/empirical_schema.py` (`280`
  hardware-validated registers), `map/empirical_registers.csv`, and `map/fixed_row_parity.csv`.
  `tools/repo_guard.py` now enforces clean-room rules in CI.
- **Pure read-only fuse-map scope:** Removed speculative unlock/glitch campaign docs
  (`docs/06-rtl-gating-open.md`, `docs/07-hardware-campaign.md`), removed overstated
  `"proven dead"` claims on `37c3`'s `GPC4.TPC0`, reframed per-die tables honestly as
  read-only unmarked silicon inventories, and removed out-of-scope unlock issues.
- **Fresh clean-room repository history:** Reinitialized from a single spotless `v0.4.0`
  commit with zero legacy tables, zero historical KFUSE exposure, and clean open issues `#1–#8`.
- **Accurate PLM decoding (`docs/08` & `map/security_registers.csv`):** Fixed inverted bit
  descriptions (`0xFFFFFF8F` = `R:L0-L3 / W:L3`, `0xFFFFFFFC` = `R:L2+L3 / W:L0-L3` explaining
  PL0 `0xBADF510C`, `0xFFFFFFFF` = open `R:L0-L3 / W:L0-L3`) and added automated `decode_plm()`
  output and pre-driver vs. post-driver verification (`0` diffs across 6,144 `NV_FUSE` dwords).
- **Collector & card metadata fixes:** Fixed `ad102_collect.py`'s `nvidia_smi_line(bdf)` bug
  that returned `lines[0]` on multi-GPU hosts, fixed `--vbios` docstring and 14/14 stability
  check log count, rebuilt `dump/ad102_rowdump_kit.tar.gz`, corrected `1f74` VBIOS to
  `95.02.6C.00.3E`, and filled `df9c` board metadata (`GALAX`, `0x1b4c:0x18d4`).
- **Verifier & site fixes:** `verify_card.py` now checks `53/53` even/odd parity (`rows
  0..105`), raw-row PDI (`172..174`), `14/14` Chain 1, `12/12` `STATUS_OPT_TPC == RAW |
  RECONFIG` closure, and cross-die IFF identity. Fixed `chain1.html` (filtered to reference
  die `37c3`, `14/14` fields, `427` bits, explicit `74..79`/`275..280` tie note). Updated
  `.github/workflows/rebuild.yml` to run the full export + site pipeline.

## v0.3.0 — 2026-12-12

Security and mapping correction release after external review (`champion0369`).

- **KFUSE/privacy fix:** Collector kit capped at `row < 0x340`, zeroes controller residue,
  strips host metadata and omits VBIOS by default; committed data sanitized; history rewritten.
- **Chain-1 fix:** `TPC_GPC0..11_RECONFIG` mapped to Chain-1 bits `354..425` (`GPC8 = 402`)
  and `FS_DUMMY_DISABLE` = `426`; removed false Chain-2 match for `GPC8_RECONFIG`.
- **IFF corrected:** On-die IFF rows (`0x2E3..0x33F`) confirmed byte-identical across all raw
  dies (platform-common boot program).
- **Fourth die:** Merged PR #11 (`dogethdev` / Jack): GALAX `9f65b6b1fb85f446`.

## v0.2.0 — 2026-12-10

- Extended map exports, lock-stack doc, glossary, errata, related work, CI and GitHub Pages
  site. *(Superseded by v0.4.0.)*

## v0.1.0 — 2026-12-10

- Initial public corpus: 3 masked AD102 dies, Chain-1 floorsweep, Chain-2 cross-die
  attribution, read-only collector and verifier. *(Superseded by v0.4.0.)*
