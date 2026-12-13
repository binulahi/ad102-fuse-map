# 12 — Related work and attribution

## Prior public fuse map: `nvmmonkey/ad102-fuse-map`

Kit (`nvmmonkey`) published a **read-only AD102 fuse-shadow register map** from seven physical
cards: <https://github.com/nvmmonkey/ad102-fuse-map> (MIT).

Key findings established there and cross-checked here:

- `10de:2689` (RTX 4070 Ti SUPER AD102) and `10de:2684` (RTX 4090) share the same AD102
  silicon and fuse-shadow layout (12 GPC × 6 TPC, 6 FBP).
- Floorsweep accounting closes to exact published SM counts: RTX 4090 = 64 TPC / 128 SM,
  RTX 4070 Ti SUPER AD102 = 33 TPC / 66 SM.
- A zero in `*_DEFECTIVE` is **not** a defect-free guarantee (their finding #3).

## What this repository adds

- **Raw 1,024-row** eFuse captures (KFUSE `0x340..0x3FF` never read / zeroed) paired with full
  6,144-dword BAR0 `NV_FUSE` windows for four AD102 dies, plus the read-only Linux collector.
- **100% Chain-1 floorsweep** decoding (`14/14` fields, bits `74..426`) and cross-die
  **Chain-2** differential attribution (`53` uniquely located registers, `165/417` one-bits).
- **Decoded PLM lock map** verified pre-driver vs. post-driver (`docs/08-lock-stack-map.md`).
- **Automated CI verification** (`verify_card.py`, `repo_guard.py`) enforcing KFUSE masking,
  controller residue sanitization, empirical parity, Chain-1 closure, and strict clean-room
  hygiene.
- **Strictly read-only scope** — like `nvmmonkey/ad102-fuse-map`, this repository documents
  hardware state and stops at mapping and verification.

## Community attribution

- **Kit (`nvmmonkey`)** — prior public AD102 shadow map and 4090/4070 Ti SUPER anchors (MIT).
- **Jack** (Discord) — raw dumps for `df9c`, `1f74`, and `9f65`, shared with explicit
  publication permission.
- **dogethdev** — PR #11 contributing GALAX `9f65b6b1fb85f446`.
- **champion0369** — independent 2026-12-12 12-die / 5-raw-capture review catching the
  Chain-1/GPC8 cutoff bug, IFF erratum, KFUSE privacy leak, and `1f74` VBIOS discrepancy.
