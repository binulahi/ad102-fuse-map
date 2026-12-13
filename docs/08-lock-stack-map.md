# 08 — Lock stack: measured register map

This document records the **measured** read-only fuse security and privilege-level mask (PLM)
registers across all four AD102 dies in this repository. It documents observed hardware state
only.

## Fuse row 0 — fuse-latched security flags

All four dies read raw row `0` = `0x24D55E87` (and redundant row `1` = `0x24D55E87`). Key
observed flags:

| bit | flag | measured value | notes |
|---|---|---|---|
| `2` | `DISABLE_SW_OVERRIDE` (DSOV) | `1` | reflected live in `NV_FUSE_DISABLE_SW_OVERRIDE_STATUS` (`0x820084 = 1`) |
| `3` | `DEBUG_FEATURE_SW_OVR_EN` | `0` | debug-feature override disabled |
| `25` | `DEBUG_SW_OVR_EN` | `0` | debug software override disabled |
| `26` | `FUSE_RESENSE_DISABLE` | `1` | fuse re-sense disabled |
| `29` | `PRODUCTION_MODE` | `1` | reflected live in `NV_FUSE_OPT_PRODUCTION_MODE` (`0x8218FC = 1`) |

> **Ada vs. Ampere erratum:** On GA100 (Ampere), `DISABLE_SW_OVERRIDE` is row 0 **bit 5**. On
> AD102 (Ada Lovelace), it is row 0 **bit 2** (with redundant copy at row 1 bit 2).

## Privilege-Level Masks (PLMs) — accurate bit decode

NVIDIA PRI Privilege-Level Mask (PLM) 32-bit registers encode permissions in three bitfields:

- **Bits `3:0` (`READ_PROTECTION`):** 4-bit mask for privilege levels `L0..L3` (`1` = read
  enabled, `0` = read blocked).
- **Bits `7:4` (`WRITE_PROTECTION`):** 4-bit mask for privilege levels `L0..L3` (`1` = write
  enabled, `0` = write blocked).
- **Bits `27:8` (`SOURCE_ENABLE`):** 20-bit PRI initiator source mask (`0xFFFFF` = all
  sources enabled).

Observed PLM values across all four AD102 dies (identical on every card, E0 live BAR0 reads):

| pattern | bits `3:0` (Read) | bits `7:4` (Write) | bits `27:8` (Sources) | meaning |
|---|---|---|---|---|
| `0xFFFFFFFF` | `0xF` (L0–L3) | `0xF` (L0–L3) | `0xFFFFF` (all) | **open R/W** at all privilege levels (subject to register/fuse logic) |
| `0xFFFFFF8F` | `0xF` (L0–L3) | `0x8` (**L3 only**) | `0xFFFFF` (all) | **readable at L0–L3; writable only by L3 firmware** |
| `0xFFFFFFFC` | `0xC` (**L2+L3 only**) | `0xF` (L0–L3) | `0xFFFFF` (all) | **PL0/PL1 reads blocked** (returns `0xBADF510C` from host CPU) |
| `0x00004B8F` | `0xF` (L0–L3) | `0x8` (**L3 only**) | `0x0004B` (restricted) | readable at L0–L3; writable only by L3 from specific PRI sources |
| `0xFFFFFF0F` | `0xF` (L0–L3) | `0x0` (**none**) | `0xFFFFF` (all) | readable at L0–L3; **write-locked for all levels (including L3)** |

## Measured `NV_FUSE` PLM table

| address | register | value (all 4 dies) | decoded permissions |
|---|---|---|---|
| `0x8200D0` | `NV_FUSE_TPC_FLOORSWEEP_PRIV_LEVEL_MASK` | `0xFFFFFF8F` | `R:L0-L3 / W:L3 / all-sources` |
| `0x8200D4` | `NV_FUSE_KAPPAINFO_PRIV_LEVEL_MASK` | `0xFFFFFFFC` | `R:L2+L3 / W:L0-L3 / all-sources` |
| `0x8200D8` | `NV_FUSE_RECONFIG_PRIV_LEVEL_MASK` | `0xFFFFFF8F` | `R:L0-L3 / W:L3 / all-sources` |
| `0x8200DC` | `NV_FUSE_FLOORSWEEP_PRIV_LEVEL_MASK` | `0xFFFFFF8F` | `R:L0-L3 / W:L3 / all-sources` |
| `0x8200E0` | `NV_FUSE_DEBUGCTRL_PRIV_LEVEL_MASK` | `0xFFFFFF8F` | `R:L0-L3 / W:L3 / all-sources` |
| `0x8200E4` | `NV_FUSE_FUSETIME_PRIV_LEVEL_MASK` | `0xFFFFFF8F` | `R:L0-L3 / W:L3 / all-sources` |
| `0x8200E8` | `NV_FUSE_SRAM_VMIN_PRIV_LEVEL_MASK` | `0xFFFFFFFC` | `R:L2+L3 / W:L0-L3 / all-sources` |
| `0x8200EC` | `NV_FUSE_SPEEDOINFO_PRIV_LEVEL_MASK` | `0xFFFFFFFC` | `R:L2+L3 / W:L0-L3 / all-sources` |
| `0x8200F0` | `NV_FUSE_IDDQINFO_PRIV_LEVEL_MASK` | `0xFFFFFFFC` | `R:L2+L3 / W:L0-L3 / all-sources` |
| `0x8200F4` | `NV_FUSE_WDATA_PRIV_LEVEL_MASK` | `0xFFFFFF8F` | `R:L0-L3 / W:L3 / all-sources` |
| `0x8200F8` | `NV_FUSE_FUSECTRL_PRIV_LEVEL_MASK` | `0xFFFFFFFF` | `R:L0-L3 / W:L0-L3 / all-sources` |
| `0x8200FC` | `NV_FUSE_OPT_PRIV_LEVEL_MASK` | `0xFFFFFFFF` | `R:L0-L3 / W:L0-L3 / all-sources` |
| `0x823800` | `NV_FUSE_FEATURE_OVERRIDE_ECC_PRIV_LEVEL_MASK` | `0xFFFFFF8F` | `R:L0-L3 / W:L3 / all-sources` |
| `0x823B00` | `NV_FUSE_FEATURE_OVERRIDE_REMAPPER_PRIV_LEVEL_MASK` | `0x00004B8F` | `R:L0-L3 / W:L3 / src=0x0004B` |
| `0x823B08` | `NV_FUSE_KFUSE_PRIV_LEVEL_MASK` | `0xFFFFFF8F` | `R:L0-L3 / W:L3 / all-sources` |
| `0x823B20` | `NV_FUSE_FEATURE_OVERRIDE_RAM_ASSIST_PRIV_LEVEL_MASK` | `0xFFFFFF8F` | `R:L0-L3 / W:L3 / all-sources` |
| `0x823B24` | `NV_FUSE_RAM_SVOP_SYS_PRIV_LEVEL_MASK` | `0xFFFFFF0F` | `R:L0-L3 / W:none / all-sources` |

Machine-readable CSV with decoded columns:
[`../map/security_registers.csv`](../map/security_registers.csv).

## Boot-stage verification (pre-driver vs. post-driver on `37c3`)

On `37c3`, a full 6,144-dword BAR0 `NV_FUSE` capture taken **before any NVIDIA kernel module
loaded** (`pci_driver = None`) compared identically (**0 diffs across all 6,144 dwords**)
against a capture taken after loading `nvidia-open`. This proves that every `0xFFFFFF8F` and
`0xFFFFFFFC` PLM in `NV_FUSE` is already configured during UEFI POST / `FWSEC` initialization
before the OS GPU driver starts.

Additional measured control/status registers identical across all four dies:

- `NV_FUSE_DEBUGCTRL` (`0x820060`) = `0x00400000`
- `NV_FUSE_IFF_RECORD` (`0x820050`) = `0x033F02E3` (start row `0x2E3`, end row `0x33F`)
- `NV_FUSE_OPT_PRIV_SEC_EN` (`0x820434`) = `1`
- `NV_FUSE_OPT_SECURE_FUSE_WDATA_WR_SECURE` (`0x82048C`) = `1`
- `NV_FUSE_OPT_DEVID_SW_OVERRIDE_DIS` (`0x820584`) = `1`

> **v0.4.0 correction:** Earlier revisions of this document mis-decoded `0xFFFFFF8F` and
> `0xFFFFFFFF` (inverting the bit polarity and calling `0xFFFFFFFF` "deny all levels"). Those
> statements were incorrect and have been replaced with the verified bit decoding above; note
> that `0xFFFFFFFC` (`R:L2+L3`) directly explains why PL0 host reads of `SPEEDOINFO`,
> `KAPPAINFO`, `SRAM_VMIN`, and `IDDQINFO` return `0xBADF510C`.
