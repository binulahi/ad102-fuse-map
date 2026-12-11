# 04 — Chain 2: identity / calibration / trim

Chain 2 is a large fuseless chain (149 blocks, max block 227 → 2508 bits). It carries per-die
identity and calibration data (PCIe DEVID/magic, ADC calibration, temperature trim, SKU/file
version, pad trims, defect/CP mirrors, …).

## Method

1. Decode Chain 2 as a linear 11-bit block stream from the raw rows.
2. For every live nonzero `NV_FUSE_OPT_*` fuseless register, find every bit position whose
   slice equals that die's value.
3. Keep only positions that also match **every other die's** live value in its own Chain-2
   stream.
4. Positions that become unique are accepted; the rest are reported as ambiguous.

Chain-1-derived fields are excluded because they are not encoded in Chain 2.

## Current result (3 dies)

- **158 / 417** Chain-2 one-bits attributed on the reference die (was 109 with one die).
- **46 fields** uniquely located (was 19), **27** resolved from ambiguity by the extra dies.
- Residual: **128 ambiguous fields**
  - **112** have identical values on all three dies (cannot be separated without a die with a
    different value — a 4090/4090 D/RTX 6000 Ada raw dump is the best reference),
  - **16** differ across dies but still have >1 candidate (more 4070 Ti S dumps will resolve).
- 44 ambiguous fields are width ≤4 bits; value-matching cannot localise them without field order
  data.
- Of the remaining unattributed one-bits, most fall inside width≥5 ambiguous windows; only a
  small residue lies outside any candidate window (likely small trim/internal data).

Machine-readable results:

- [`../map/chain2_attribution.csv`](../map/chain2_attribution.csv) — resolved fields, positions,
  per-die values.
- [`../map/chain2_ambiguous.csv`](../map/chain2_ambiguous.csv) — ambiguous fields and why.

## Notable resolved fields

`SKU_ID` (pos 2320), `TS_CALIBRATE`, `CP_REV`/`FT_REV`, `ADC_CAL_GPC8/9`, FBA–FBF pad trims,
`FBP_DISABLE_CP`, `LTC_DISABLE_CP`, `TPC_GPC6/7/8/9_DISABLE_CP`, `TPC_GPC8_RECONFIG`,
`TS_CAL_OFFSET_0/3/4/6/8`, `CP1_TDIODE_OFFSET`, `SPEEDO_REV`.

## Why it matters — and why it doesn't block unlocking

Chain 2 is calibration/identity data, **not** floorsweep. Floorsweep (Chain 1) is fully resolved
and is the only chain an SM-unlock plan needs to touch. Chain 2 completeness is a
publication/portability goal (e.g. decoding a raw dump with no shadow reads) and a prerequisite
for confidently porting per-die calibration across cards. It is not on the critical path of the
glitch/unlock campaign.
