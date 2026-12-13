# 10 — On-die IFF stream and auxiliary chains

## On-die IFF stream (rows `0x2E3..0x33F`)

Rows `0x2E3..0x33F` (93 rows, bounded by `NV_FUSE_IFF_RECORD = 0x033F02E3`) contain 45 on-die
IFF program records (`bit 5 = 1` marker). They execute boot-time PRI writes/modifies to JTAG
access control, ROM/GPIO/XP privilege masks, XTAL trims, PSEC UID-enable, and secure scratch.

Across all four raw dies in this repository (and all five raw dies in the 2026-12-12 external
review), all **93 IFF rows are 100% byte-identical**: the on-die IFF stream is a
platform-common boot program, not per-die calibration. `tools/verify_card.py` enforces this
cross-die check automatically.

Decoded records (identical on all 4 dies; raw CSV in
[`../data/cards/37c373b35d36e62e/ad102_37c373b35d36e62e_iff_rows.csv`](../data/cards/37c373b35d36e62e/ad102_37c373b35d36e62e_iff_rows.csv)):

| rows | op | target | value | register |
|---|---|---|---|---|
| `0x2E3–2E4` | WRITE_DW | `0x00E224` | `0xFFFFFF8F` | `NV_PMGR_ROM_1_PRIV_LEVEL_MASK` |
| `0x2E5–2E6` | WRITE_DW | `0x1373A0` | `0x00000008` | `NV_PTRIM_SYS_JTAGINTFC` |
| `0x2E7–2E9` | MODIFY_DW | `0x00C844` | `(val & 0xFFFFFFBF) \| 0x40` | `NV_PJTAG_ACCESS_SEC` |
| `0x2EA–2EB` | WRITE_DW | `0x00C808` | `0x0C000000` | `NV_PJTAG_ACCESS_CONFIG` |
| `0x2EC–2ED` | WRITE_DW | `0x00C800` | `0xCE1BA64D` | `NV_PJTAG_ACCESS_CTRL` |
| `0x2EE–324` | WRITE_DW ×26 | `0x00C804` | JTAG data words | `NV_PJTAG_ACCESS_DATA` |
| `0x324–325` | WRITE_DW | `0x00C800` | `0xCE08984E` | `NV_PJTAG_ACCESS_CTRL` |
| `0x326–32D` | WRITE_DW ×4 | `0x00C804` | `0x04100000`, `0x41041041`, `0x10410410`, `0x00004104` | `NV_PJTAG_ACCESS_DATA` |
| `0x32E–32F` | WRITE_DW | `0x00C800` | `0` | `NV_PJTAG_ACCESS_CTRL` |
| `0x330–332` | MODIFY_DW | `0x00C844` | `(val & 0xFFFFFFDF) \| 0x20` | `NV_PJTAG_ACCESS_SEC` |
| `0x333–334` | WRITE_DW | `0x1370BC` | `0x00140000` | `NV_PTRIM_SYS_XTAL4X_SECURE` |
| `0x335–336` | WRITE_DW | `0x8416A4` | `0x00000800` | `NV_PSEC_RISCV_BCR_UIDENABLEMASK` |
| `0x337–338` | WRITE_DW | `0x11839C` | `0` | `NV_PGC6_AON_SECURE_SCRATCH_GROUP_40` |
| `0x339–33A` | WRITE_DW | `0x1183A0` | `0` | `NV_PGC6_AON_SECURE_SCRATCH_GROUP_41` |
| `0x33B–33C` | WRITE_DW | `0x021068` | `0x0000EF8F` | `NV_GPIO_OUT_PRIV_LEVEL_MASK_26` |
| `0x33D–33F` | MODIFY_DW | `0x08C2C0` | `(val & 0xFF7FDFFB) \| 0x00802004` | `NV_XP_PL_CYA_0` |

## Auxiliary fuseless chains 23 and 33

Unlike Chains 1 and 2, auxiliary Chains 23 and 33 are sparse and **die-specific** — present on
two dies and completely absent on the other two (likely die-local repair/rework metadata):

| PDI | Chain 23 | Chain 33 |
|---|---|---|
| `37c373b35d36e62e` | block `214` = `0x0C0` (`192`) | block `617` = `0x700` (`1792`) |
| `df9c093c4205bdb5` | block `456` = `0x6C0` (`1728`), block `457` = `0x003` (`3`) | — |
| `1f7486178ce1cfbd` | — | — |
| `9f65b6b1fb85f446` | — | — |

Machine-readable export: [`../map/aux_chains.csv`](../map/aux_chains.csv). Classification of
Chains 23 and 33 is tracked in Issue #4.
