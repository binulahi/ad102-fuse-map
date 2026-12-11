# 00 — Methodology

## Goal

Build a validated, publishable map of the NVIDIA AD102 fuse system from **read-only**
hardware access, and use multiple independent dies to resolve ambiguities. No fuse
programming, no firmware flashing, no destructive operations are part of the data collection.

## Hardware access (read-only)

Two documented interfaces are used:

1. **Fuse controller row read** (`0x820000` block):
   - `FUSECTRL = IDLE`, `FUSEADDR = row (10-bit)`, `FUSECTRL = CMD_READ`, poll `STATE` until
     `IDLE`, read `FUSERDATA[31:0]`.
   - Rows are 0..1023 (the address field is 10 bits). No `CMD_WRITE` / `SENSE_CTRL` is issued.
2. **BAR0 `NV_FUSE` shadow window** `0x820000..0x825FFC` (6144 dwords): the hardware's
   latched/derived register view of the fuses.

Nothing is written to a fuse. The only writes to the device are the fuse-controller command
and row-address registers needed to perform a read.

## Layers

```
L0  raw OTP                rows 0..1023, 32-bit words
L1  shadow registers       NV_FUSE_OPT_* (OPT), latched/decoded at POR
L2  derived/effective      STATUS_OPT_* (read-only), CTRL_OPT_* (control), RECONFIG_OVERRIDE_*
L3  behaviour              what engines/driver actually see
```

The map is "validated" when a claim about a field has evidence at multiple layers from
independent artifacts.

## Provenance classes

Every claim should carry one of these tags:

| tag | meaning |
|---|---|
| **E0** | measured on AD102 hardware (this card or another AD102 dump) |
| **E1** | reconstructed from a raw 1024-row dump |
| **E2** | derived from AD102-specific reference material (field names/offsets only; no vendor source text) |
| **E3** | model intent implemented by inherited (non-AD102-specific) code |
| **E4** | Ampere/GA100/community lore — hypothesis only for AD102 |
| **E5** | inference / plan |

A claim is validated only with **≥2 independent AD102-only sources**. E4 alone is never evidence.
This rule exists because several GA100 facts do not hold on Ada (e.g. the DSOV fuse bit is
**row 0 bit 2** on AD102, not bit 5 as on GA100).

## Why multiple dies

A raw dump contains an encoded, redundant copy of many fields. One die cannot distinguish
"the same value stored in several CP/FT/rework stages" (ambiguous position). A second/third die
with different calibration/SKU/defect values breaks the ambiguity: only the true position tracks
the live register value on every die. See `docs/04-chain2-status.md`.

## Data formats

- `data/cards/<PDI>/ad102_<PDI>_rows.txt`: `R <decimal row> <8 hex>`, 1024 rows, KFUSE rows masked.
- `data/cards/<PDI>/ad102_<PDI>_shadow.json`: `readable` (nonzero), `readable_all`
  (non-`0xBADF` incl. zeros), `window_b64` (all 6144 dwords little-endian, including `0xBADF`),
  counts and identity.
- `tools/field_table.json`: derived field coordinates (row/bit slices), no vendor text.

## Reproducing a dump

Use `tools/ad102_collect.py` (see `dump/REQUEST.md`). It auto-detects AD102 by `PMC_BOOT_0`
and performs the read-only sequence above, with a 16-row stability re-read.
