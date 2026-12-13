# 00 — Methodology

## Goal

Build a clean-room, hardware-validated map of the NVIDIA AD102 fuse system from **read-only**
hardware access, using multiple independent dies to resolve bit positions and validate
cross-die invariants. No fuse programming, firmware flashing, hardware bypasses, or vendor
header redistribution are part of this project.

## Hardware access (read-only)

Two documented read-only interfaces are used:

1. **BAR0 `NV_FUSE` shadow window** (`0x820000..0x825FFC`, 6,144 dwords): captured **first**,
   before any fuse-controller command, with controller residue (`0x820004`, `0x820008`,
   `0x82000C`) zeroed.
2. **Fuse controller row read** (`0x820000` block):
   - `FUSECTRL = IDLE`, `FUSEADDR = row (10-bit)`, `FUSECTRL = CMD_READ`, poll `STATE` until
     `IDLE`, read `FUSERDATA[31:0]`.
   - Only rows `0x000..0x33F` are read. Rows `0x340..0x3FF` are KFUSE (per-device HDCP key
     material) and are **never read**; they are emitted as synthetic zeros.
   - No `CMD_WRITE`, `SENSE_CTRL`, or `DEBUGCTRL` write is ever issued.

## Layers

```
L0  raw OTP                rows 0..1023, 32-bit words (0x340..0x3FF masked)
L1  shadow registers       NV_FUSE_OPT_* latched/decoded at power-on reset
L2  effective status       NV_FUSE_STATUS_OPT_* (read-only effective masks)
L3  runtime topology       active GPC/TPC/SM/FBP counts reported by hardware/driver
```

A mapping claim is considered validated when it is corroborated across multiple independent
layers or physical dies.

## Provenance classes

| tag | meaning |
|---|---|
| **E0** | directly measured on AD102 hardware (BAR0 shadow, PLM state, runtime topology) |
| **E1** | reconstructed from a raw 1024-row dump (`0x000..0x33F`) |
| **E2** | cross-die differential correlation across multiple independent AD102 dies |
| **E3** | external AD102 shadow/runtime anchor (e.g. public RTX 4090 / 4070 Ti SUPER dumps) |
| **E4** | prior-generation (GA100/Ampere) lore — treated as hypothesis only, never proof on AD102 |

A claim is validated only with **≥2 independent AD102-only sources**. E4 alone is never
evidence; several GA100 facts differ on Ada (for example, `DISABLE_SW_OVERRIDE` is **row 0
bit 2** on AD102, not bit 5 as on GA100).

## Why multiple dies

A single raw dump cannot separate fields that happen to share the same small value or appear
in multiple factory test stages. Multiple physical dies with distinct SKU IDs, defect masks,
and calibration trims break those collisions: only a field's true bitstream position tracks
its live BAR0 register value on every die. See `docs/04-chain2-status.md`.

## Data formats

- `data/cards/<PDI>/ad102_<PDI>_rows.txt`: `R <decimal row> <8 hex>`, 1,024 rows (`0x340..0x3FF`
  zeroed).
- `data/cards/<PDI>/ad102_<PDI>_shadow.json`: `readable` (non-zero), `readable_all`
  (non-`0xBADF` including zeros), `window_b64` (all 6,144 little-endian dwords including
  `0xBADF`), counts, and card identity.
- `tools/empirical_schema.py`: clean-room schema of hardware-validated register offsets,
  widths, Chain-1 layout, and PLM decoding.

## Reproducing a dump

Use `tools/ad102_collect.py` (see `dump/REQUEST.md`). It auto-detects AD102 via `PMC_BOOT_0`
(`0x1920xxxx`), captures the sanitized BAR0 window first, reads rows `0x000..0x33F`, and runs
a 14-row re-read stability check.
