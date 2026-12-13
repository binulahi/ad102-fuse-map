# Status — AD102 fuse map

Generated from `data/cards/` by `tools/analyze_cards.py`. Do not edit by hand.

## Cards (4)

| pdi | card | sku_id | vbios | active_tpc | tpc_defective | tpc_reconfig | unmarked_tpc_min | unmarked_tpc_max | unmarked_sm_min | unmarked_sm_max |
|---|---|---|---|---|---|---|---|---|---|---|
| 1f7486178ce1cfbd | MSI AD102 RTX 4070 Ti SUPER | 44 | 95.02.6C.00.3E | 33 | 0 | 1 | 71 | 72 | 142 | 144 |
| 37c373b35d36e62e | ASUS PRIME-RTX4070TIS | 42 | 95.02.6C.00.94 | 33 | 10 | 1 | 61 | 62 | 122 | 124 |
| 9f65b6b1fb85f446 | GALAX AD102 RTX 4070 Ti SUPER | 43 | 95.02.6C.00.A5 | 33 | 7 | 1 | 64 | 65 | 128 | 130 |
| df9c093c4205bdb5 | GALAX AD102 RTX 4070 Ti SUPER | 43 | 95.02.6C.00.82 | 33 | 1 | 1 | 70 | 71 | 140 | 142 |

*`unmarked_tpc_min` / `unmarked_tpc_max` count TPCs not marked in `OPT_TPC_GPC*_DEFECTIVE` (excluding/including the `RECONFIG` TPC). These are read-only silicon inventory figures from fuses, not tested runtime configurations.*

## What is solved

- **Clean-room empirical schema:** `280` hardware-validated `NV_FUSE` registers in `tools/empirical_schema.py` (no vendor header tables).
- **Fixed-row parity & identity:** rows `0..105` agree on `53/53` even/odd redundant pairs on every card; 64-bit PDI reconstructs identically from raw rows (`172..174`) and live BAR0 (`0x820344`/`0x820348`); on-die IFF rows (`0x2E3..0x33F`) are byte-identical across all 4 dies.
- **Chain 1 (floorsweep):** 100% — `14/14` fields match live BAR0 shadows on every die; `0` unmapped set bits; `12/12` GPCs close via `STATUS_OPT_TPC == RAW | RECONFIG`. `TPC_GPC0..11_RECONFIG` spans bits `354..425` (`GPC4=378`, `GPC8=402`) and `FS_DUMMY_DISABLE` is bit `426`.
- **Chain 2 (identity / cal / trim):** `165/417` one-bits on reference die `37c3` uniquely attributed to `53` registers via cross-die differential matching (`15` anchored registers remain ambiguous; `80` varying and `543` constant unmapped non-zero BAR0 offsets remain to be classified).

## What remains

See [`ROADMAP.md`](ROADMAP.md) and the open GitHub issues. Main data and mapping gaps:
- Non-`2689` raw AD102 dumps (RTX 4090 / 4090 D / RTX 6000 Ada / L40 / L40S) to separate the `543` constant unmapped BAR0 offsets and remaining Chain-2 bits.
- Additional RTX 4070 Ti SUPER AD102 raw dumps — especially a `GPC11`-cut die (`0x821218 = 1`) to empirically pin `GPC7_RECONFIG` at Chain-1 bit `396` (Issue #7).
- A die with `OPT_FBP_DISABLE != OPT_FBIO_DISABLE` to break the `74..79` vs `275..280` Chain-1 label tie (Issue #8).
- Classification of auxiliary Chains 23 and 33 (Issue #4) and unmapped Chain-2 trim/internal bits (Issue #3).

## Scope & data policy

This repository is a **strictly read-only, clean-room hardware map** of AD102 fuses. Raw rows are shared with **KFUSE rows `0x340..0x3FF` masked to zero** (per-device HDCP key area) and controller residue (`0x820004`/`0x820008`) zeroed. No VBIOS binaries, vendor headers, fuse-programming instructions, or hardware-bypass procedures are included. See [`SECURITY.md`](SECURITY.md).
