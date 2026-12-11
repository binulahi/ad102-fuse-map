# 09 — Glossary and field-name dictionary

## Glossary

| term | meaning |
|---|---|
| **AD102** | Ada Lovelace flagship die; 12 GPC × 6 TPC = 72 TPC / 144 SM full die |
| **GPC** | Graphics Processing Cluster (12 on AD102), contains TPCs/PES/ROP partitions |
| **TPC** | Texture Processing Cluster; 6 per GPC; each TPC = 2 SM |
| **SM** | Streaming Multiprocessor; "72 TPC" = 144 SM full die |
| **FBP** | Frame Buffer Partition (6 per die; each with L2 slice and memory channels) |
| **LTC / L2SLICE** | Level-2 cache slice control; per-FBP masks |
| **ROP** | Render output partition; 2 per GPC on AD102 |
| **PES** | Primitive/edge setup; 3 per GPC on AD102 |
| **FBIO** | Frame-buffer I/O; 6 bits (one per FBP) |
| **OPT** | `NV_FUSE_OPT_*` — latched shadow of fuse-derived option values |
| **STATUS** | `NV_FUSE_STATUS_OPT_*` — hardware's effective/derived state (read-only) |
| **CTRL** | `NV_FUSE_CTRL_OPT_*` — control layer (write access gated) |
| **PLM** | Privilege Level Mask — per-register read/write protection for privilege levels |
| **DSOV** | `DISABLE_SW_OVERRIDE` — fuse-latched gate disabling software override of OPT shadow |
| **fuseless chain** | encoded records in rows `0x144..0x2E2`; chain 1 = floorsweep, chain 2 = identity/cal/trim |
| **FF record** | fuseless-fuse record: chain `{31:30,4:0}`, type bit 5, block `18:6`, data 11-bit `29:19` |
| **IFF** | on-die "IFF" program records in rows `0x2E3..0x33F` (bit 5 marker), executed at boot |
| **KFUSE** | rows `0x340..0x3FF`: 4 header words + 188 × 32-bit HDCP key words (masked here) |
| **PDI** | 64-bit physical die identifier, reconstructed from raw rows |
| **DEFECTIVE** | factory defect marker (per TPC/GPC/ROP/PES/engine) |
| **DISABLE_CP** | chip-probe disable bits; related to, but not a strict mirror of, `DEFECTIVE` |
| **RECONFIG** | one reserved TPC per die, usable only through the reconfig path; health is die-specific |
| **SKU / file version** | identity fields in Chain 2 (`SKU_ID`, `FUSE_FILE_VERSION`) |
| **provenance E0–E5** | evidence class for a claim (measured / raw-row / reference / inherited code / lore / inference) |

## Naming conventions (derived field names)

| suffix/prefix | meaning |
|---|---|
| `NV_FUSE_OPT_<X>` | latched option register for `<X>` |
| `NV_FUSE_STATUS_OPT_<X>` | effective/derived status for `<X>` |
| `NV_FUSE_CTRL_OPT_<X>` | control entry for `<X>` |
| `*_PRIV_LEVEL_MASK` | privilege-level mask register (read/write protection per level) |
| `*_DATA` | register data field (`hi:lo` bit range) |
| `*_DEFECTIVE` | factory defect marker |
| `*_DISABLE` / `*_DISABLE_CP` | product-disable / chip-probe-disable masks |
| `*_RECONFIG` | reconfig-reserved TPC marker |
| `*_INIT` / `*_EN` | initialization/enable controls |
| `TPC_GPCn_*` / `PES_GPCn_*` | per-GPC arrays (n = 0..11) |
| `*_GPC0..11_DISABLE` / `*_FBP0..5_DISABLE` | concatenated per-unit disable bitfields |

## Where to look things up

- **Register name ↔ address ↔ width ↔ class** → [`../map/register_map.csv`](../map/register_map.csv)
- **Every register bitfield name/position** → [`../map/register_fields.csv`](../map/register_fields.csv)
- **Fixed-row field alias slices (PRI/RED) + per-card values** → [`../map/fixed_row_map.csv`](../map/fixed_row_map.csv)
- **Cross-card fixed-row differences** → [`../map/fixed_differences.csv`](../map/fixed_differences.csv)
- **Chain-1 bit-by-bit values/fields** → [`../map/chain1_bits.csv`](../map/chain1_bits.csv)
- **Chain-2 bit-by-bit values/attribution** → [`../map/chain2_coverage.csv`](../map/chain2_coverage.csv)
- **Security/PLM registers with per-card values** → [`../map/security_registers.csv`](../map/security_registers.csv)
- **Row 0 security bits** → [`../map/row0_bits.csv`](../map/row0_bits.csv)
- **Per-card named non-zero fuses** → `data/cards/<PDI>/_fuses.csv`

## What the names do and do not tell you

Names/positions are derived and cross-validated against hardware, but **semantic descriptions
(what each field actually controls) are only documented where measured**. For example
`OPT_RECONFIG` values are known to be reconfig TPC markers; the exact reconfig gating is an open
behavioural question. Do not assume a name implies a working software path — DSOV=1 latches most
of them read-only.
