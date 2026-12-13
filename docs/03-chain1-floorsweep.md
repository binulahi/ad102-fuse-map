# 03 — Chain 1: floorsweep (100% resolved)

Chain 1 is the floorsweep chain (**14 fields, bits `74..426`**). Decoded from the fuseless-fuse
records (`0x144..0x2E2`) as a linear 11-bit block stream, the layout below reproduces every
live `NV_FUSE_OPT_*` floorsweep and reconfig register on all four AD102 dies in this
repository with **zero unmapped set bits**:

| field | bits | width | notes |
|---|---|---|---|
| `FBIO_DISABLE` | `74–79` | 6 | **value-tied with `FBP_DISABLE` (`275–280`)** — see Issue #8 |
| `GPC_DISABLE` | `80–91` | 12 | |
| `NVDEC_DISABLE` | `92–95` | 4 | |
| `NVENC_DISABLE` | `96–98` | 3 | |
| `NVJPG_DISABLE` | `99–102` | 4 | |
| `SPARE_FS` | `107–138` | 32 | |
| `TPC_GPC0..11_DISABLE` | `143–214` | 72 (12 × 6) | |
| `PES_GPC0..11_DISABLE` | `215–250` | 36 (12 × 3) | |
| `ROP_DISABLE` | `251–274` | 24 | |
| `FBP_DISABLE` | `275–280` | 6 | **value-tied with `FBIO_DISABLE` (`74–79`)** — see Issue #8 |
| `LTC_DISABLE` | `281–292` | 12 | |
| `L2SLICE_FBP0..5_DISABLE` | `293–340` | 48 (6 × 8) | |
| `TPC_GPC0..11_RECONFIG` | `354–425` | 72 (12 × 6) | `GPC4 = 378` (`37c3`), `GPC8 = 402` (`1f74/df9c/9f65`); `GPC7 = 396` unconfirmed in raw rows (Issue #7) |
| `FS_DUMMY_DISABLE` | `426` | 1 | observed set on external die `MSI #8`, `0` on the 4 repo dies |

## `TPC_GPC0..11_RECONFIG` and `FS_DUMMY_DISABLE`

On all four repo dies, Chain 1 contains **115 set bits**, all 100% attributed:

- `37c3` sets bit **378** → `OPT_TPC_GPC4_RECONFIG = 0x01` (`0x820798`).
- `1f74`, `df9c`, and `9f65` set bit **402** → `OPT_TPC_GPC8_RECONFIG = 0x01` (`0x82121C`).
- External review (`MSI #8`, `champion0369`) additionally observed bit **426** set, matching
  `OPT_FS_DUMMY_DISABLE` (`0x8230F8`) and capping the 72-bit `TPC_GPC0..11_RECONFIG` array at
  bits `354..425`.

This corrects an earlier v0.1/v0.2 bug where Chain 1 was truncated at bit 399, causing
`OPT_TPC_GPC8_RECONFIG` to collide falsely with Chain-2 position `1717` (inside
`OPT_ADC_CAL_GPC11`).

## Open Chain-1 ties

1. **`74–79` vs `275–280` (`FBIO_DISABLE` vs `FBP_DISABLE`, Issue #8):** On every observed
   AD102 die, `OPT_FBIO_DISABLE == OPT_FBP_DISABLE`, so both bit ranges carry identical values.
   The table above uses `74–79 = FBIO_DISABLE` / `275–280 = FBP_DISABLE` (consistent with
   Chain-2/Burst-1 ordering), but breaking the tie empirically requires a die where the two
   masks differ.
2. **`GPC7_RECONFIG` (bit `396`, Issue #7):** Expected at `354 + 7×6 = 396` by array stride,
   but not yet observed set in a raw dump (requires a `GPC11`-cut die with `0x821218 = 1`).
3. **`GPC8`/`GPC9` BAR0 offset order (`0x820780`/`0x820784`):** Still value-tied on dies where
   GPC8 and GPC9 have identical `OPT_TPC_DISABLE` values.

## Per-die tables

Generated in [`../map/per_die.csv`](../map/per_die.csv),
[`../map/chain1_floorsweep.csv`](../map/chain1_floorsweep.csv), and
[`../map/chain1_bits.csv`](../map/chain1_bits.csv). All four committed cards ship 33 active
TPC / 66 SM and 4 of 6 active FBPs, with different disabled GPC/FBP masks and factory defect
profiles.
