# 13 — External review response (2026-12-12)

An independent review of the repository by **champion0369** (Discord, 12 dies / 5 raw
captures including `MSI #8`, 2026-12-12) caught three real defects and a VBIOS metadata
discrepancy. All critical privacy/Chain-1/IFF issues were fixed in `v0.3.0`, and all remaining
metadata, collector, site, and clean-room issues were resolved in `v0.4.0`.

## Fixed in `v0.3.0`

1. **Chain-1 cutoff / false Chain-2 attribution:** `analyze_cards.py` previously truncated
   Chain 1 at bit 399 and falsely matched `OPT_TPC_GPC8_RECONFIG` (`0x82121C`) to Chain-2
   position `1717` (inside `ADC_CAL_GPC11`). Chain 1 extends to bit `426`:
   `TPC_GPC0..11_RECONFIG` occupies bits `354..425` (`GPC4 = 378`, `GPC8 = 402`), and
   `FS_DUMMY_DISABLE` (`0x8230F8`) occupies bit `426`. Fixed: all `14/14` Chain-1 fields match
   live BAR0 across all 4 dies and the false Chain-2 match is removed.
2. **On-die IFF erratum:** `docs/10` previously described the 93 on-die IFF rows
   (`0x2E3..0x33F`) as per-die; all 93 rows are byte-identical across all 5 raw dies in the
   review (and all 4 dies here). Corrected to platform-common boot program and enforced in
   `tools/verify_card.py`.
3. **KFUSE / privacy leak:** The pre-`v0.3.0` collector read KFUSE rows (`0x340..0x3FF`) and
   recorded host metadata, and `37c3`'s BAR0 window retained one KFUSE word in `FUSERDATA`
   (`0x820008`). Fixed in `v0.3.0`: `CMD_READ` capped at `< 0x340`, BAR0 captured first with
   controller residue zeroed, host metadata stripped, committed files sanitized, and git
   history rewritten.

## Follow-up fixes landed in `v0.4.0`

4. **Dual-GPU VBIOS bug (`1f74`) & board metadata (`df9c`):** `tools/ad102_collect.py`'s
   `nvidia_smi_line()` ignored `--bdf` and always returned `lines[0]` (which on Jack's
   dual-GPU host recorded `df9c`'s `95.02.6C.00.82` for `1f74`). Fixed `nvidia_smi_line(bdf)`
   to match the selected PCI BDF, rebuilt `dump/ad102_rowdump_kit.tar.gz`, corrected `1f74`'s
   `card.json` to **`95.02.6C.00.3E`**, and updated `df9c`'s `card.json` to **GALAX
   (`0x1b4c:0x18d4`)**.
5. **PLM bit decoding (`docs/08`):** Fixed inverted PLM bit descriptions (`0xFFFFFF8F`,
   `0xFFFFFFFC`, `0xFFFFFFFF`) and added automated `decode_plm()` output to
   `map/security_registers.csv`.
6. **Strict clean-room & read-only scope (`v0.4.0`):** Replaced bulk vendor-derived coordinate
   tables (`field_table.json` / `register_map.csv` / `fixed_row_map.csv`) with
   `tools/empirical_schema.py` (280 hardware-validated registers), fixed the `chain1.html`
   4-die stacking bug, and removed speculative unlock/glitch docs (`docs/06`, `docs/07`) and
   overstated `"proven dead"` claims.

## Merged & credited

- **PR #11 (`dogethdev` / Jack):** GALAX RTX 4070 Ti SUPER `9f65b6b1fb85f446` merged as the
  fourth committed raw die (`7` defective TPCs: `GPC6` whole + `GPC2.TPC0`; `FBP2/3` cut;
  `64–65` unmarked TPC / `128–130` SM).
- **`champion0369`** (Discord): independent 12-die / 5-raw-capture cross-check (`MSI #8`),
  confirming `144/144` GPC closure (`STATUS == RAW | RECONFIG`), `0x822200` = `PES`,
  `0x820414/45C/5DC/D68` = `NVENC` quad, `0x821258` = `TS_CAL_OFFSET_11`, and `FS_DUMMY_DISABLE`
  at Chain-1 bit `426`.

## Remaining open items (tracked as GitHub Issues)

- **Issue #1:** `0` non-`2689` raw AD102 dumps (RTX 4090 / 4090 D / RTX 6000 Ada / L40 / L40S).
- **Issue #6:** Burst-1 memory floorsweep chronology (`9f65` had `FBP2/3` L2 slice disables in
  Burst 1 despite zero memory `CP`/`DEFECTIVE` bits).
- **Issue #7:** `GPC7_RECONFIG` (Chain-1 bit `396`) not yet observed set in raw rows (need a
  `0x821218 = 1` die).
- **Issue #8:** Chain-1 `74..79` vs `275..280` (`FBIO` vs `FBP`) labels remain value-tied.
- Open cross-die ties: `RAW | RECONFIG` vs XOR, `0x820780/84` (`GPC8`/`GPC9`) order, and
  duplicate FF record semantics (last-wins vs bitwise OR).
