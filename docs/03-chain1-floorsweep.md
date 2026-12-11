# 03 — Chain 1: floorsweep (100% resolved)

Chain 1 is the floorsweep chain. It is decoded from the fuseless-fuse records as a linear
11-bit block stream; the following field layout reproduces the live `OPT_*` floorsweep masks
exactly on all three AD102 dies in this repo:

| field | bits | width |
|---|---|---|
| `FBP_DISABLE` | 74–79 | 6 |
| `GPC_DISABLE` | 80–91 | 12 |
| `NVDEC_DISABLE` | 92–95 | 4 |
| `NVENC_DISABLE` | 96–98 | 3 |
| `NVJPG_DISABLE` | 99–102 | 4 |
| `SPARE_FS` | 107–138 | 32 |
| `TPC_GPC0..11_DISABLE` | 143–214 | 72 (12 × 6) |
| `PES_GPC0..11_DISABLE` | 215–250 | 36 (12 × 3) |
| `ROP_DISABLE` | 251–274 | 24 |
| `FBIO_DISABLE` | 275–280 | 6 |
| `LTC_DISABLE` | 281–292 | 12 |
| `L2SLICE_FBP0..5_DISABLE` | 293–340 | 48 (6 × 8) |

## Resolution of the last unknown

Chain 1 has **115 one-bits** on every card. All were attributed except bit 378. Across three
dies, only our harvested card has a `TPC_GPC4_RECONFIG` bit set, and it is also the only card
with Chain-1 bit 378 set → **bit 378 = `TPC_GPC4_RECONFIG`**. **Chain 1 is now 115/115.**

The `GPC8_RECONFIG` observed on the other two cards is not in Chain 1; it is
`OPT_TPC_GPC8_RECONFIG` in Chain 2 (position 1717 in the 11-bit linearisation).

## Per-die masks

Generated in [`../map/per_die.csv`](../map/per_die.csv) and
[`../map/chain1_floorsweep.csv`](../map/chain1_floorsweep.csv). All three cards ship the same
33 active TPC / 66 SM and 4 of 6 FBPs, but with different disabled GPC/FBP sets and different
fused defect profiles.
