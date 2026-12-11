# 11 — Errata, provenance and corrected claims

This project started from GA100/Ampere-era documentation and community lore; several of those
facts are wrong for AD102 and were corrected by measurement. This page records the corrections
so downstream users do not repeat them.

## Corrected claims

| # | earlier claim (source class) | AD102 reality | evidence |
|---|---|---|---|
| 1 | DSOV is fuse row 0 bit 5 (GA100 lore) | **row 0 bit 2** (redundant row 1 bit 2) | E0/E1 on three dies; row0=0x24D55E87 |
| 2 | IFF/FF record fields are 9-bit (GA100) | **10-bit on-die IFF START/LAST fields**; FF blocks are 11-bit | raw rows 0x2E3–0x33F |
| 3 | `RECONFIG_OVERRIDE` is a "safe" write path (code intent) | write to a dead GPC4 RECONFIG TPC wedges the GPU; RECONFIG TPC health is die-specific | E0, 37c3 |
| 4 | Chain-1 floorsweep has 114/115 bits (unknown bit) | **115/115**; bit 378 = `TPC_GPC4_RECONFIG` | three-die correlation |
| 5 | `*_DEFECTIVE` and `*_DISABLE_CP` are mirrors | not strict mirrors: `81ca` GPC10 shows `DEF=0x3F`, `CP=0xC` | E1 shadow corpus |
| 6 | whole-GPC `0x3F` TPC defect = six independent failures | likely a whole-GPC kill convention; coherence (GPC/PES/ROP) holds, count unaffected | E1 |
| 7 | a zero in `*_DEFECTIVE` proves a defect-free die | **no** — zero is common for segmentation-cut dies; not a certificate | own data + prior public map finding 3 |
| 8 | our card's optimistic ceiling is 62 TPC | **61 usable** (the single RECONFIG TPC is proven dead); 62 only if it worked | E0/E1 |

The same caution applies to inherited code: `AD10xFs`/`AD10xFuseAccessor` inherit Ampere methods,
and `NUM_KEYS=188`/HDCP readers are inherited model intent (E3), not measured proof of a path.

## Known readback exceptions (5 fields)

These fixed-row fields read 0 in the live shadow although their raw fuse bit is 1 — field-semantics
exceptions, not data errors:

`LANE_MARGINING_CONTROL`, `DECODE_TRAP_READ_PROTECTION_DISABLE`,
`FPF_GSP_RISCV_BR_ERROR_INFO_EN`, `FPF_SEC_RISCV_BR_ERROR_INFO_EN`,
`FPF_PMU_RISCV_BR_ERROR_INFO_EN`.

They are excluded from the fixed-row match count (806/806) and listed in
`tools/field_table.json`.

## Provenance classes

| class | meaning |
|---|---|
| E0 | measured on AD102 hardware |
| E1 | reconstructed from a raw 1024-row dump |
| E2 | derived from AD102-specific reference coordinates (names/offsets only) |
| E3 | model intent in inherited (non-AD102-specific) code |
| E4 | Ampere/GA100/community lore — hypothesis only |
| E5 | inference/plan |

A claim is "validated" only with ≥2 independent **AD102** sources. E4 alone is never evidence.
See `01-validation.md` for the independence rules and the falsification backlog.

## Current validation status (summary)

- Fixed-row map: validated across 3 raw dies (806/806 readable matches each, 682/682 redundancy).
- Chain 1: 100% (115/115) on 3 dies.
- Chain 2: 158/417 one-bits attributed; 128 ambiguous (112 constant across current dies).
- GPC/TPC counting model: anchored externally (both 4090 dumps compute 64 TPC; every 4070 Ti S
  computes 33) and coherent across 11 shadow dumps.
- Usability of marked/unmarked TPCs after an unlock: **not measured** (open).
