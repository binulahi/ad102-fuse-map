# 05 — Multi-die results and unlock ceilings

## Dataset

| PDI | card | SKU | VBIOS | contributor | defect profile |
|---|---|---|---|---|---|
| `37c373b35d36e62e` | ASUS PRIME-RTX4070TIS | 0x2A | 95.02.6C.00.94 | binulahi | 10 defective TPCs (GPC7 whole + GPC3/6 TPC4 + GPC8 TPC5 + GPC9 TPC3) |
| `df9c093c4205bdb5` | Jack card #1 | 0x2B | 95.02.6C.00.82 | Jack | 1 defective TPC (GPC6 TPC5); FBP2/3 cut |
| `1f7486178ce1cfbd` | Jack card #2 (MSI) | 0x2C | 95.02.6C.00.82 | Jack | 0 defective TPCs; NVENC defect marker only; FBP4/5 cut |

All three ship 33 active TPC / 66 SM, 4/6 FBPs active, DSOV=1, and the same KFUSE block structure
(4 header words + 188 key words; values never published).

## Per-die ceilings

These are *silicon* ceilings if every valid TPC could be enabled (i.e. after a hypothetical
successful DSOV/override unlock); they are not achievable today.

| PDI | current | TPC defective | RECONFIG TPC | healthy-but-masked TPC | ceiling |
|---|---|---|---|---|---|
| 37c3 | 33 | 10 | GPC4 (proven dead) | 61 | **61 TPC / 122 SM** |
| df9c | 33 | 1 | GPC8 | 70–71 | **≈140–142 SM** |
| 1f74 | 33 | 0 | GPC8 | 71–72 | **≈142–144 SM** |

The RECONFIG TPC is a single reserve TPC per die. On 37c3 it was proven non-functional
(pre-FLR override fences the card; live write wedges with Xid). On the Jack dies it is untested —
if usable, 1f74 could reach the full 72 TPC / 144 SM.

Generated tables: [`../map/per_die.csv`](../map/per_die.csv).

## Strategic implication

If a glitch/burn campaign is attempted, **a clean die is worth far more than a harvested one**.
The ASUS card is the wrong risk target for maximum SM count. The highest-value next dumps are
the owner's other two AD102 cards and any additional clean 4070 Ti S AD102 dies.

## Caveats

- `df9c`'s original collector run had blank sysfs PCI metadata (collection quirk); identity is
  established by PDI + fuse reconstruction, and `lspci` in the same capture shows `10de:2689`.
- `1f74`'s VBIOS capture was partial (61,952 bytes); fuse analysis is unaffected.
- "Defective" is a fused marker; a clean fused profile is strong evidence of silicon health but
  not a guarantee under unlocked clocks/power.
