# 04 — Chain 2: identity / calibration / trim

Chain 2 is the large fuseless chain (**2,508 bits**, max block 227). It carries per-die
identity, PCIe configuration, ADC and temperature-sensor calibration, pad trims, and
chip-probe (`*_DISABLE_CP`) mirrors.

## Method (clean-room cross-die differential solver)

1. Decode Chain 2 from raw fuseless rows (`0x144..0x2E2`) as a linear 11-bit block stream for
   each die.
2. For every empirically anchored Chain-2 register in `tools/empirical_schema.py` whose live
   BAR0 value is non-zero on at least one die, scan all bit offsets in the Chain-2 bitstream
   for exact matches across **every** die simultaneously.
3. Accept a position only when **exactly one** bit offset matches across all four dies; report
   multi-candidate registers as ambiguous.

## Current result (4 raw dies)

- **165 / 417** Chain-2 one-bits on reference die `37c3` are uniquely attributed (up from 109
  with one die).
- **53 registers** uniquely located in Chain 2 (`map/chain2_attribution.csv`), including:
  - `NV_FUSE_OPT_ADC_CAL_GPC0..11`, `ADC_CAL_SHARED`, `ADC_CAL_SENSE`, `ISINK_ADC_CAL`
  - `NV_FUSE_OPT_FBA..FBF_PADS_TRIM`
  - `NV_FUSE_OPT_TS_CALIBRATE`, `TS_CAL_AVG`, `TS_CAL_OFFSET_0..4,6..10`
  - `NV_FUSE_OPT_CP1_TDIODE_OFFSET`, `CP2_TDIODE_OFFSET`, `SCI_BG_VOLTAGE`, `SPEEDO_REV`
  - `NV_FUSE_OPT_CP_REV`, `FT_REV`, `SKU_ID` (pos `2320`)
  - `NV_FUSE_OPT_PCIE_DEVIDA` (`1267`), `PCIE_DEVIDB` (`1283`), `PCIE_MAGIC_BITS_C` (`1380`),
    `PCIE_MAGIC_BITS_D` (`1412`)
  - `NV_FUSE_OPT_FBP_DISABLE_CP`, `LTC_DISABLE_CP`, `ROP_DISABLE_CP`,
    `L2SLICE_FBP2/4_DISABLE_CP`, `TPC_GPC2/6/7_DISABLE_CP`
  - `NV_FUSE_OPT_UPHY_PLL_BANDGAP_TRIM_NVHS_1`
- **15 anchored registers** remain ambiguous across the 4 dies (`map/chain2_ambiguous.csv`),
  such as `FUSE_FILE_VERSION` (`86` on all 4 dies), `INT_TS_A/B`, `SCI_TEMP_COEFF_ADJ_A/B`,
  `TS_CAL_OFFSET_5`, and several `*_DISABLE_CP` registers that are only non-zero on one die.
- **Unmapped BAR0 survey:** Across the full 6,144-dword `NV_FUSE` BAR0 window outside the 280
  empirically validated registers, **543** non-zero offsets are constant across all 4 dies and
  **80** vary across dies.

## Machine-readable outputs

- [`../map/chain2_attribution.csv`](../map/chain2_attribution.csv) — all 53 uniquely located
  fields, bit positions, widths, and per-die values.
- [`../map/chain2_ambiguous.csv`](../map/chain2_ambiguous.csv) — remaining ambiguous anchored
  fields and candidate counts.
- [`../map/chain2_coverage.csv`](../map/chain2_coverage.csv) — bit-by-bit Chain-2 coverage
  across all four dies.

## What closes the remaining gap

Because all four current raw dies are `10de:2689` (RTX 4070 Ti SUPER AD102), fields that are
SKU-constant across `2689` cards cannot be separated by more `2689` dumps alone. A single raw
dump from a different AD102 SKU — **RTX 4090 / 4090 D / RTX 6000 Ada / L40 / L40S** (Issue #1)
— is the highest-leverage dataset to resolve the remaining Chain-2 constant block. Additional
`2689` raw dumps (Issue #2) resolve the remaining differing-but-ambiguous per-die calibration
and CP fields.
