# 08 — Lock stack: measured register map

This page records the **measured** fuse/security state for the three cards in this repo, at the
level of register addresses and bit positions. It is documentation of what reads back, not a
procedure for changing anything.

## Fuse row 0 — fuse-latched security flags

All three cards read row 0 = `0x24D55E87`. Relevant bits (bit numbers are row-0 low bits):

| bit | name (derived) | value | meaning |
|---|---|---|---|
| 2 | `DISABLE_SW_OVERRIDE` (DSOV) | **1** | software override of floorsweep/OPT shadow is disabled |
| 3 | `DEBUG_FEATURE_SW_OVERRIDE_ENABLE` | 0 | debug-feature override not enabled at fuse level |
| 25 | `DEBUG_SW_OVERRIDE_ENABLE` | 0 | debug software override not enabled at fuse level |
| 26 | `FUSE_RESENSE_DISABLE` | **1** | fuse re-sense disabled |
| 29 | `PRODUCTION_MODE` | **1** | production part |

> **Errata:** GA100 uses row-0 **bit 5** for DSOV. On AD102 it is **bit 2** (redundant copy
> row 1 bit 2). Several earlier community write-ups copied the GA100 bit; don't.

## Privilege-level masks (PLMs)

All values below read identically on every card in the repo (E0, live BAR0 reads at boot).
`0xFFFFFF8F` means levels 0–3 read/write-protected, with source-enable bits clear;
`0xFFFFFFFC` and `0xFFFFFFFF` are the other observed patterns.

| address | register | value |
|---|---|---|
| `0x8200D0` | `NV_FUSE_TPC_FLOORSWEEP_PRIV_LEVEL_MASK` | `0xFFFFFF8F` |
| `0x8200D4` | `NV_FUSE_KAPPAINFO_PRIV_LEVEL_MASK` | `0xFFFFFFFC` |
| `0x8200D8` | `NV_FUSE_RECONFIG_PRIV_LEVEL_MASK` | `0xFFFFFF8F` |
| `0x8200DC` | `NV_FUSE_FLOORSWEEP_PRIV_LEVEL_MASK` | `0xFFFFFF8F` |
| `0x8200E0` | `NV_FUSE_DEBUGCTRL_PRIV_LEVEL_MASK` | `0xFFFFFF8F` |
| `0x8200E4` | `NV_FUSE_FUSETIME_PRIV_LEVEL_MASK` | `0xFFFFFF8F` |
| `0x8200E8` | `NV_FUSE_SRAM_VMIN_PRIV_LEVEL_MASK` | `0xFFFFFFFC` |
| `0x8200EC` | `NV_FUSE_SPEEDOINFO_PRIV_LEVEL_MASK` | `0xFFFFFFFC` |
| `0x8200F0` | `NV_FUSE_IDDQINFO_PRIV_LEVEL_MASK` | `0xFFFFFFFC` |
| `0x8200F4` | `NV_FUSE_WDATA_PRIV_LEVEL_MASK` | `0xFFFFFF8F` |
| `0x8200F8` | `NV_FUSE_FUSECTRL_PRIV_LEVEL_MASK` | `0xFFFFFFFF` |
| `0x8200FC` | `NV_FUSE_OPT_PRIV_LEVEL_MASK` | `0xFFFFFFFF` |

Machine-readable per-card values: [`../map/security_registers.csv`](../map/security_registers.csv).

## Related derived registers

- `NV_FUSE_OPT_PRIV_LEVEL_MASK = 0xFFFFFFFF` is the OPT block's PLM; it matches inverted
  Chain-1 windows, i.e. it is a "deny all levels" pattern.
- `NV_FUSE_DEBUGCTRL = 0x00400000` on all three cards.
- `NV_FUSE_RECONFIG_PRIV_LEVEL_MASK` protects the reconfig path; the only REGISTER observed to
  accept host writes with DSOV=1 was `RECONFIG_OVERRIDE` for a **dead** TPC (write wedges).
- No RIR (redundancy record) interface is present on AD102.
- The on-die IFF stream programs JTAG/GPIO/PLM/scratch state at boot (see `10-iff-and-aux-chains.md`).

## Measured behaviour (not an RTL spec)

These observations are E0 but only cover the tested paths:

- Host and firmware writes to the OPT shadow are dropped while DSOV=1.
- PLMs read `0xFFFFFF8F` from UEFI POST onward; they are firmware-write-only.
- `SEC2` booter is single-shot; the SW-IFF trigger is inert after boot.
- The effective floorsweep state seen by `STATUS_OPT_*` combines product masks, defect marks
  and CP/probe masks; the exact precedence is the open RTL question
  (`docs/06-rtl-gating-open.md`).

## What is deliberately not here

No write sequences, no "how to clear DSOV", no glitch recipes. The register coordinates are
published for verification and interpretation only.
