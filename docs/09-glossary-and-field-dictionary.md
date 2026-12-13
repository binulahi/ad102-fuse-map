# 09 — Glossary and field dictionary

## Glossary

| term | meaning |
|---|---|
| **AD102** | Ada Lovelace flagship die (`PMC_BOOT_0 = 0x1920xxxx`); 12 GPC × 6 TPC = 72 TPC / 144 SM full die |
| **GPC** | Graphics Processing Cluster (12 per AD102); contains TPC, PES, and ROP partitions |
| **TPC** | Texture Processing Cluster (6 per GPC; 2 SMs per TPC) |
| **SM** | Streaming Multiprocessor (72 TPC = 144 SM full die) |
| **FBP** | Frame Buffer Partition (6 per AD102; each with LTC/L2 slices and memory channel interface) |
| **FBIO** | Frame-buffer I/O partition (6 bits, one per FBP) |
| **LTC / L2SLICE** | Level-2 cache partition and slice masks (2 LTCs / 8 L2 slices per FBP) |
| **ROP** | Render Output Partition (2 per GPC = 24 total on AD102) |
| **PES** | Primitive Engine Setup unit (3 per GPC = 36 total on AD102) |
| **OPT** | `NV_FUSE_OPT_*` — latched BAR0 shadow of fuse values decoded at reset |
| **STATUS** | `NV_FUSE_STATUS_OPT_*` — read-only effective floorsweep mask seen by hardware |
| **PLM** | Privilege-Level Mask — 32-bit PRI read/write/source permission register (`3:0` read, `7:4` write, `27:8` source mask) |
| **DSOV** | `DISABLE_SW_OVERRIDE` — row 0 bit 2 on AD102 (read-only status at `0x820084`) |
| **FF record** | Fuseless-fuse record in rows `0x144..0x2E2`: chain `{31:30, 4:0}`, type bit `5 = 0`, block `18:6`, 11-bit data `29:19` |
| **IFF** | On-die Initial-From-Fuse boot records in rows `0x2E3..0x33F` (`bit 5 = 1`), identical across all observed AD102 dies |
| **KFUSE** | Rows `0x340..0x3FF`: per-device HDCP key region (**never read; zeroed in all public datasets**) |
| **PDI** | 64-bit Physical Die Identifier (`0x820344`/`0x820348` and raw rows `172..174`) |
| **DEFECTIVE** | Factory defect fuse mask (`OPT_*_DEFECTIVE`) |
| **DISABLE_CP** | Chip-probe disable mask in Chain 2 (`OPT_*_DISABLE_CP`; related to but not identical to `DEFECTIVE`) |
| **RECONFIG** | Per-GPC reconfig TPC disable mask (`OPT_TPC_GPC0..11_RECONFIG`, Chain-1 bits `354..425`) |

## Naming conventions

| prefix / suffix | meaning |
|---|---|
| `NV_FUSE_OPT_<X>` | latched fuse option shadow register |
| `NV_FUSE_STATUS_OPT_<X>` | effective read-only floorsweep status register |
| `*_PRIV_LEVEL_MASK` | PRI privilege-level mask register |
| `*_DEFECTIVE` | factory defect flag |
| `*_DISABLE` | product/floorsweep disable mask (Chain 1) |
| `*_DISABLE_CP` | chip-probe disable mask (Chain 2) |
| `*_RECONFIG` | reconfig TPC mask (Chain 1) |
| `TPC_GPCn_*` / `PES_GPCn_*` | per-GPC arrays (`n = 0..11`) |
| `L2SLICE_FBPn_*` | per-FBP L2 slice arrays (`n = 0..5`) |

## Where to look things up

- **Hardware-validated registers & live per-die values** → [`../map/empirical_registers.csv`](../map/empirical_registers.csv)
- **Security & PLM registers (with decoded permissions)** → [`../map/security_registers.csv`](../map/security_registers.csv)
- **Raw fixed rows `0x000..0x143` (parity & cross-die diffs)** → [`../map/fixed_row_parity.csv`](../map/fixed_row_parity.csv)
- **Row 0 bits per card** → [`../map/row0_bits.csv`](../map/row0_bits.csv)
- **Chain-1 floorsweep fields & bit-by-bit stream** → [`../map/chain1_floorsweep.csv`](../map/chain1_floorsweep.csv), [`../map/chain1_bits.csv`](../map/chain1_bits.csv)
- **Chain-2 attribution & bit-by-bit coverage** → [`../map/chain2_attribution.csv`](../map/chain2_attribution.csv), [`../map/chain2_coverage.csv`](../map/chain2_coverage.csv)
- **Per-die & per-GPC defect inventory** → [`../map/per_die.csv`](../map/per_die.csv), [`../map/per_gpc.csv`](../map/per_gpc.csv)
- **Per-card exports** → `data/cards/<PDI>/ad102_<PDI>_{fuses,ff_records,iff_rows}.csv` and `_window_6144.txt`
