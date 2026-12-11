# Status — AD102 fuse map

Generated from `data/cards/` by `tools/analyze_cards.py`. Do not edit by hand.

## Cards (4)

| pdi | card | sku_id | vbios | active_tpc | tpc_defective | healthy_tpc_min | healthy_tpc_max | ceiling_sm_min | ceiling_sm_max |
|---|---|---|---|---|---|---|---|---|---|
| 1f7486178ce1cfbd | MSI AD102 RTX 4070 Ti SUPER | 44 | 95.02.6C.00.82 | 33 | 0 | 71 | 72 | 142 | 144 |
| 37c373b35d36e62e | ASUS PRIME-RTX4070TIS | 42 | 95.02.6C.00.94 | 33 | 10 | 61 | 62 | 122 | 124 |
| 9f65b6b1fb85f446 | GALAX AD102 RTX 4070 Ti SUPER | 43 | 95.02.6C.00.A5 | 33 | 7 | 64 | 65 | 128 | 130 |
| df9c093c4205bdb5 | AD102 RTX 4070 Ti SUPER (board partner unconfirmed) | 43 | 95.02.6C.00.82 | 33 | 1 | 70 | 71 | 140 | 142 |

## What is solved

- **Fixed-row map:** 860 fields, all decode from raw rows and match
  the live BAR0 shadows on every card (unexplained mismatches: 0). Redundancy copies agree.
- **Chain 1 (floorsweep):** 100% — 12/12 mask fields match live values on every die; all 115
  one-bits attributed (bit 378 = `TPC_GPC4_RECONFIG`).
- **Chain 2:** 165/417 one-bits attributed across 4 dies;
  54 fields uniquely located; 121 still ambiguous
  (112 have identical values on all dies).
- **Identity:** each card self-identifies by PDI reconstructed from its raw rows.

## What remains

See [`ROADMAP.md`](ROADMAP.md) and the GitHub issues. Main gaps:
- Chain-2 fields that are constant across the current dies (need a 4090/4090D/6000-Ada raw dump).
- Chain-2 fields differing but still ambiguous (need more 4070 Ti S raw dumps).
- RTL/behavioural gating (needs a post-glitch truth table).
- Ada DSOV glitch feasibility/timing/taps, burn safety, board/power ground truth.
- 4090 VBIOS/DEVID and 24 GB second-stage questions.

## Data policy

Raw rows are shared with **KFUSE rows `0x340–0x3FF` masked** (that block is the card's
per-device HDCP key set). The BAR0 window contains no key material. See [`SECURITY.md`](SECURITY.md).
