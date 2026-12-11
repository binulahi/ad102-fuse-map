# 05 — Multi-die results and unlock ceilings

## Dataset

| PDI | card | SKU | VBIOS | contributor | defect profile |
|---|---|---|---|---|---|
| `37c373b35d36e62e` | ASUS PRIME-RTX4070TIS | 0x2A | 95.02.6C.00.94 | binulahi | 10 defective TPCs (GPC7 whole + GPC3/6 TPC4 + GPC8 TPC5 + GPC9 TPC3) |
| `df9c093c4205bdb5` | Jack card #1 | 0x2B | 95.02.6C.00.82 | Jack | 1 defective TPC (GPC6 TPC5); FBP2/3 cut |
| `1f7486178ce1cfbd` | Jack card #2 (MSI) | 0x2C | 95.02.6C.00.82 | Jack | 0 defective TPCs; NVENC defect marker only; FBP4/5 cut |

All three ship 33 active TPC / 66 SM, 4/6 FBPs active, DSOV=1, and the same KFUSE block structure
(4 header words + 188 key words; values never published).

## Per-die ceilings

These are *silicon* ceilings if every valid TPC could be enabled (i.e. after a hypothetical
successful DSOV/override unlock); they are not achievable today.

| PDI | current | TPC defective | RECONFIG TPC | healthy-but-masked TPC | ceiling |
|---|---|---|---|---|---|
| 37c3 | 33 | 10 | GPC4 (proven dead) | 61 | **61 TPC / 122 SM** |
| df9c | 33 | 1 | GPC8 | 70–71 | **≈140–142 SM** |
| 1f74 | 33 | 0 | GPC8 | 71–72 | **≈142–144 SM** |

The RECONFIG TPC is a single reserve TPC per die. On 37c3 it was proven non-functional
(pre-FLR override fences the card; live write wedges with Xid). On the Jack dies it is untested —
if usable, 1f74 could reach the full 72 TPC / 144 SM.

Generated tables: [`../map/per_die.csv`](../map/per_die.csv).

## Strategic implication

If a glitch/burn campaign is attempted, **a clean die is worth far more than a harvested one**.
The ASUS card is the wrong risk target for maximum SM count. The highest-value next dumps are
the owner's other two AD102 cards and any additional clean 4070 Ti S AD102 dies.

## How certain are the TPC counts? (external anchors + coherence laws)

This is the most load-bearing part of the ceiling table, so it is cross-checked against every
dump available (3 repo cards + the 8-card shadow corpus), including the two 4090s whose shipped
SM count is externally known.

**External anchor — 4090:** with `active TPC = 72 − popcount(TPC_DISABLE) − popcount(RECONFIG)`:

| card | TPC_DISABLE pop | RECONFIG pop | computed active TPC | known spec |
|---|---|---|---|---|
| 4090 `11f4` | 6 | 2 | **64** | 128 SM = 64 TPC ✔ |
| 4090 `81ca` | 7 | 1 | **64** | 128 SM = 64 TPC ✔ |
| all 4070 Ti S dumps | 38 | 1 | **33** | 66 SM = 33 TPC ✔ |

This anchors three things at once: (a) there are **72 TPC sites** per AD102 (12 GPC × 6),
(b) each set bit in a 6-bit `TPC_GPCn_DISABLE` field is exactly one TPC, and (c) the arithmetic
`72 − disabled − reconfig` is the right model for the currently-active count.

**Coherence laws across all 11 dumps (0 violations unless noted):**

- `DEFECTIVE ⊆ DISABLE` per GPC — every defect-marked TPC is also disabled (as required for a
  shippable card).
- Whenever `GPC_DEFECTIVE` is set: `TPC_GPCn_DEFECTIVE = 0x3F`, `PES_GPCn_DEFECTIVE = 0x7`,
  and that GPC's 2 ROP-defect bits = `0b11`. (The whole-GPC marker is internally coherent;
  note this may be a binning convention for a killed GPC rather than six independent failures —
  either way the GPC is unusable.)
- 4070 Ti S / 4090 products each show exactly the expected `active TPC` (33 / 64).
- One exception found: on `81ca`, GPC10 has `TPC_DEFECTIVE=0x3F` but `TPC_DISABLE_CP=0xC`.
  So `*_DEFECTIVE` and `*_DISABLE_CP` are **not strict mirrors** in general; counts in this repo
  use `*_DEFECTIVE` (+ `GPC_DEFECTIVE` for whole-GPC) as the defect indicator. On our three
  cards the two agree exactly, so their numbers are unaffected.

**What is still an assumption (not measured):**

1. A fused "defective" mark means the TPC cannot function — factory classification, high
   confidence, but not hardware-tested here (CMP/GA100 precedent shows some marked-defective
   TPCs can run at reduced clocks).
2. An unmarked TPC is usable after unlock — product-disabled-but-unmarked TPCs are assumed
   healthy. This is the main assumption behind the 71/72 figures for the Jack dies.
3. The single RECONFIG TPC's health is unknown on `df9c`/`1f74` (it is proven dead on `37c3`).
   Ranges below account for it.
4. Bit *order* within a 6-bit GPC mask is unverified (irrelevant to counts; matters only for
   enabling a specific TPC).
5. TPC = 2 SM is an architectural fact; enabling a TPC requires its GPC/PES/ROP plumbing to be
   enabled too, which a valid unlock must handle.

**Therefore the honest numbers are ranges:**

| card | TPC sites | fused defective | RECONFIG | usable if markers correct | optimistic (+reconfig TPC alive) |
|---|---|---|---|---|---|
| `37c3` (ours) | 72 | 10 | 1 (proven dead) | **61 / 122 SM** | 62 / 124 SM (not reachable) |
| `df9c` (Jack 1) | 72 | 1 | 1 | **70 / 140 SM** | 71 / 142 SM |
| `1f74` (Jack 2) | 72 | 0 | 1 | **71 / 142 SM** | 72 / 144 SM |

"The Jack cards have 72 and 71" and "mine has 62" are the optimistic, pre-RECONFIG-accounting
figures; the defensible budgets are 71–72, 70–71, and 61–62 respectively.

## Caveats

## Caveats

- `df9c`'s original collector run had blank sysfs PCI metadata (collection quirk); identity is
  established by PDI + fuse reconstruction, and `lspci` in the same capture shows `10de:2689`.
- `1f74`'s VBIOS capture was partial (61,952 bytes); fuse analysis is unaffected.
- "Defective" is a fused marker; a clean fused profile is strong evidence of silicon health but
  not a guarantee under unlocked clocks/power.
