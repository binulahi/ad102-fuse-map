# 11 — Errata, provenance and corrected claims

Early iterations of AD102 fuse research inherited Ampere/GA100 assumptions and included
unverified claims. This page documents every correction made through `v0.4.0` so downstream
readers do not repeat earlier mistakes.

## Corrected claims

| # | earlier claim | AD102 reality | evidence / version |
|---|---|---|---|
| 1 | `DISABLE_SW_OVERRIDE` (DSOV) is fuse row 0 bit 5 (GA100 lore) | **row 0 bit 2** (redundant copy row 1 bit 2); row 0 = `0x24D55E87` on all 4 dies | E0/E1 across 4 dies (`v0.1.0`) |
| 2 | IFF/FF record fields are 9-bit (GA100) | **10-bit** `IFF_RECORD` row bounds (`0x033F02E3`); FF data blocks are **11-bit** | raw rows `0x144..0x33F` (`v0.1.0`) |
| 3 | `*_DEFECTIVE` and `*_DISABLE_CP` are strict mirrors | **not strict mirrors:** external RTX 4090 `81ca` GPC10 shows `DEF = 0x3F`, `CP = 0x0C` | E3 shadow corpus (`v0.1.0`) |
| 4 | A zero in `*_DEFECTIVE` proves a defect-free die | **no** — zero is common on segmentation-cut dies and is not a functional guarantee | own data + `nvmmonkey/ad102-fuse-map` finding #3 |
| 5 | Chain 1 ends at bit 399; `GPC8_RECONFIG` is Chain-2 pos `1717` | Chain 1 extends to **bit 426**: `TPC_GPC0..11_RECONFIG` spans bits `354..425` (`GPC4 = 378`, `GPC8 = 402`), `FS_DUMMY_DISABLE = 426`; pos `1717` was a false collision inside `ADC_CAL_GPC11` | external review + 4 raw dies (`v0.3.0`) |
| 6 | On-die IFF rows (`0x2E3..0x33F`) are per-die | All **93 IFF rows are byte-identical** across all raw AD102 dies examined (platform-common boot program) | external review + 4 repo dies (`v0.3.0`) |
| 7 | Collector kit / BAR0 window privacy | Pre-`v0.3.0` kit read KFUSE rows and recorded host metadata; `37c3`'s BAR0 window retained one KFUSE word in `FUSERDATA`. Fixed in `v0.3.0` (`CMD_READ < 0x340`, residue zeroed, history rewritten) | external review + audit (`v0.3.0`) |
| 8 | `docs/08` PLM decoding (`0xFFFFFF8F` = "L0–L3 R/W protected, source bits clear"; `0xFFFFFFFF` = "deny all levels") | **Backwards/incorrect in v0.2/v0.3:** bits `3:0` = read enable, `7:4` = write enable, `27:8` = source enable. `0xFFFFFF8F` = `R:L0-L3 / W:L3 / all-sources`; `0xFFFFFFFC` = `R:L2+L3 / W:L0-L3 / all-sources` (causing PL0 `0xBADF510C`); `0xFFFFFFFF` = open `R:L0-L3 / W:L0-L3 / all-sources` | E0 hardware readback + `decode_plm()` (`v0.4.0`) |
| 9 | `1f74` VBIOS listed as `95.02.6C.00.82`; `df9c` vendor listed as `unknown` | `1f74` actual VBIOS is **`95.02.6C.00.3E`** (collector `nvidia_smi_line()` returned `lines[0]` from sibling GPU `05:00.0` on a dual-GPU host); `df9c` is **GALAX (`0x1b4c:0x18d4`)** | external review + Jack's dump metadata (`v0.4.0`) |
| 10 | `37c3`'s `GPC4.TPC0` `RECONFIG` TPC labeled "proven dead" | Overstated in `v0.1–v0.3`: `GPC4.TPC0` has `DEFECTIVE = 0` and `DISABLE_CP = 0`; its health is unknown from read-only fuses and is now reported honestly as a `61–62` TPC range | `v0.4.0` audit |
| 11 | Bulk vendor-derived coordinate tables (`field_table.json` / `register_map.csv` / `fixed_row_map.csv`) & unlock-campaign docs (`docs/06`, `docs/07`) | **Removed in `v0.4.0`:** repository refactored to strict clean-room (`tools/empirical_schema.py`, 280 hardware-validated registers) and pure read-only fuse-map scope | `v0.4.0` clean-room refactor |

## Current validation summary (`v0.4.0`)

- **Empirical schema:** `280` hardware-validated `NV_FUSE` registers (`tools/empirical_schema.py`).
- **Fixed-row parity & identity:** `53/53` even/odd pairs (`rows 0..105`) agree on all 4 dies;
  64-bit PDI matches raw rows (`172..174`) and BAR0 (`0x820344/48`); `93/93` on-die IFF rows
  (`0x2E3..0x33F`) are byte-identical across all 4 dies.
- **Chain 1:** `14/14` fields match live BAR0 shadows on all 4 dies (`0` unmapped set bits);
  `12/12` GPCs close via `STATUS_OPT_TPC == RAW | RECONFIG`.
- **Chain 2:** `165/417` one-bits on `37c3` uniquely attributed to `53` registers; `15`
  anchored registers remain ambiguous; `543` constant and `80` varying unmapped non-zero BAR0
  offsets remain to be classified with additional SKUs.
