# 02 — AD102 fuse architecture (as measured)

## The 1024-row macro

The fuse row-address field is 10 bits, so the macro exposes 1024 × 32-bit words. Regions observed
on AD102 cards:

| rows | region | encoding | notes |
|---|---|---|---|
| `0x000–0x143` | fixed/direct fuses | flags/trims/IDs; fields are `(row, bit-slice)` ranges | some fields are multi-row (multiple alias slices); many have a redundant `RED` copy |
| `0x144–0x2E2` | fuseless-fuse records | each 32-bit row: chain id `{31:30,4:0}`, type bit 5, block `18:6`, 11-bit data `29:19`; last record wins | decoded into `NV_FUSE_OPT_*` shadow values (Chain 1 floorsweep, Chain 2 identity/cal/trim) |
| `0x2E3–0x33F` | on-die IFF | bit 5 = IFF marker; program records | decoded into the on-die IFF stream |
| `0x340–0x3FF` | KFUSE | 4 header words `0xFFFFFFFF` + 188 × 32-bit key words | per-device HDCP key set; **masked in all public data** |

## Fixed rows

Field coordinates are encoded as `__PRI_ALIAS_<n>` row/slice lists; field width = sum of slice
widths; alias 0 is the least-significant slice. `__RED_ALIAS_<n>` is a second physical copy.
Validation: all readable fields decode and match the shadow; 682/682 redundancy copies agree.

## Fuseless chains

The fuseless-fuse encoder packs 11-bit data words into a chain indexed by (chain id, block).
Hardware walks each chain and reconstructs the associated option values.

- **Chain 1** = floorsweep masks (see `docs/03-chain1-floorsweep.md`).
- **Chain 2** = identity/calibration/trim data (DEVIDs, PCIe magic bits, ADC calibration,
  temperature trim, SKU/file version, pad trims, CP/defect mirrors, …). See
  `docs/04-chain2-status.md`.
- Chains 23/33 are **die-specific** factory metadata, not common fields.
- Chain numbering is the encoder's logical id, recovered from the record bitfields.

## BAR0 derived layers

`NV_FUSE_OPT_*` are the latched shadow of the fuse values. `STATUS_OPT_*` is the hardware's
effective/derived state; `CTRL_OPT_*` and `RECONFIG_OVERRIDE_*` are control/override layers.
The effective-mask composition and write-privilege gating are behavioural questions — see
`docs/06-rtl-gating-open.md`.

## Lock stack (measured, not inferred)

- `DISABLE_SW_OVERRIDE` (DSOV) = 1 on all cards observed; it is a fuse-latched read-only gate.
- Floorsweep/fuse-block PLMs read `0xFFFFFF8F` (firmware-only writes) from UEFI POST.
- No RIR (redundancy record) interface on AD102.
- Host and firmware writes to the OPT shadow block were observed to be dropped while DSOV=1;
  `RECONFIG_OVERRIDE_*` is the only OPT-class register observed to accept writes under DSOV=1.
- Recorded here as measured behaviour; the internal precedence is the open RTL question.
