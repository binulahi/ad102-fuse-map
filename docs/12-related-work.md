# 12 — Related work and attribution

## Prior public fuse map: `nvmmonkey/ad102-fuse-map`

Kit (`nvmmonkey`) published a **read-only AD102 fuse-shadow register map** from seven physical
cards: <https://github.com/nvmmonkey/ad102-fuse-map> (MIT).

What that project established (and this project relies on):

- `10de:2689` (RTX 4070 Ti SUPER AD102) and `10de:2684` (RTX 4090) are the same AD102 silicon
  with the same fuse layout, 12 GPC × 6 TPC, 6 FBP.
- The floorsweep accounting closes exactly: 4090 = 64 TPC / 128 SM, 4070 Ti S AD102 = 33 TPC / 66 SM.
- A zero in `*_DEFECTIVE` is **not** a defect-free certificate (their finding 3) — their 4070 Ti S
  sample with a defect shows `OPT_GPC_DEFECTIVE`/`OPT_ROP_DEFECTIVE` populated on the defect-driven
  cut, while segmentation-cut dies read zero.

We reproduce their 4090 anchor independently (both 4090 shadow dumps compute 64 TPC under our
mapping) and use the same coordinate conventions; see `01-validation.md` and
`05-multidie-results.md`.

## What this repo adds

- Raw **1024-row** dumps (not just shadow registers) for three dies, plus the read-only collector.
- Full **Chain-1** decode (100%) and cross-die **Chain-2** attribution.
- Per-die **defect atlas** and honest unlock ceilings/ranges.
- Masked-data policy for KFUSE rows, CI verification, and generated map artifacts.
- **No destructive procedures** — the scope deliberately stops at mapping/verification, like the
  upstream project.

## Community

Thanks to Kit for the public shadow map and the MIT license; to **Jack** for contributing the
`df9c`/`1f74` raw dumps with permission; and to the Discord/community researchers whose public
measurements are cited by evidence class where used.

## Hardware references

- NVIDIA AD102/Ada public specifications (SM counts, memory bus, L2).
- The raw `dev_fuse.h` coordinate names/offsets were used as a reference; no vendor source text is
  redistributed in this repo (see `NOTICE`).
