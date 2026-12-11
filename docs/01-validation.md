# 01 — Validation

## The independence rule

Two checks are independent only if they use different **artifacts, mechanisms, dies or
operators**. Sharing one source twice does not count.

Valid independent sources on AD102 include:

- hardware measurement (E0): raw rows, BAR0 shadow, functional tests;
- raw-row reconstruction (E1);
- a second/third physical die;
- PRI vs RED redundant fuse copies (two physical copies in silicon);
- an independent implementation/operator re-deriving the same result;
- AD102-specific reference coordinates (E2), cross-checked against hardware.

Not independent: two community posts quoting the same GA100 source; two code paths in the same
model; a parser and a copy of it.

## What is validated today

1. **Fixed-row map.** 860 fields; every field that has a readable live shadow decodes exactly
   from the raw rows (`tools/verify_card.py`, per dataset):
   - 806 readable matches, 0 unexplained mismatches, 5 known readback exceptions,
   - 682/682 PRI↔RED redundancy copies agree,
   - PDI reconstructed from rows matches the dataset identity.
   This is four independent artifact classes: derived coordinates + raw silicon + shadow
   registers + redundancy copies.
2. **Chain 1.** All 12 floorsweep mask fields decode from Chain-1 records and match live
   `OPT_*` on three dies; 115/115 one-bits attributed (bit 378 = `TPC_GPC4_RECONFIG`).
3. **Multi-die differentials.** Chain-2 positions accepted only if they match on every die;
   see `map/chain2_attribution.csv`.

## Known caveats

- **5 readback exceptions:** `LANE_MARGINING_CONTROL`,
  `DECODE_TRAP_READ_PROTECTION_DISABLE`, `FPF_{GSP,SEC,PMU}_RISCV_BR_ERROR_INFO_EN` read 0 in
  the shadow while their raw fuse bit is 1. These are field-semantics exceptions, not data
  errors; they are excluded from the match count and listed in `field_table.json`.
- The masked KFUSE rows are outside the fixed-row alias map; masking them does not affect any
  validation above.
- Raw-row reads are logical rows; a hardware row-remapper fuse is enabled, so logical row
  numbering is what all cards are compared on.
- `0xBADF` words in the BAR0 window are normal "blocked/unmapped readback" values.
- Negative claims ("no software path") are only ever "all tested paths fail".

## Case study: validating the GPC/TPC mapping and ceilings

The GPC/TPC model is anchored externally: under `active = 72 − popcount(TPC_DISABLE) −
popcount(RECONFIG)`, both 4090 dumps compute exactly **64 TPC / 128 SM**, which is the known
RTX 4090 configuration, while every 4070 Ti S dump computes exactly **33 TPC / 66 SM**. Across
11 dumps, `DEFECTIVE ⊆ DISABLE` holds without exception, and whenever `GPC_DEFECTIVE` is set the
TPC/PES/ROP defect fields are coherently all-marked. This validates the field→TPC counting
model. The remaining assumptions are about *usability* of marked/unmarked TPCs, not about the
count mapping — see `docs/05-multidie-results.md` for the ranges and caveats.

## Falsification backlog

1. New raw die with different SKU/cal/defect values (resolves ambiguous Chain-2 fields).
2. 4090 / 4090 D / RTX 6000 Ada raw dump (constant-across-current-dies fields and full-die layout).
3. Post-glitch truth table (RTL/behavioural claims).
4. Physical board inspection (board/power claims).
5. Independent re-derivation of map/verifier results by another implementation.
