# 05 — Multi-die results and silicon inventory

## Committed raw datasets (4 AD102 dies)

| PDI | card | subsystem | SKU | VBIOS | contributor | fused defect profile |
|---|---|---|---|---|---|---|
| `37c373b35d36e62e` | ASUS PRIME-RTX4070TIS | `0x1043:0x89b9` | `42` (`0x2A`) | `95.02.6C.00.94` | binulahi | 10 defective TPCs (`GPC7` whole + `GPC3.TPC4`, `GPC6.TPC4`, `GPC8.TPC5`, `GPC9.TPC3`) |
| `df9c093c4205bdb5` | GALAX AD102 RTX 4070 Ti SUPER | `0x1b4c:0x18d4` | `43` (`0x2B`) | `95.02.6C.00.82` | Jack | 1 defective TPC (`GPC6.TPC5`); FBP2/3 cut |
| `1f7486178ce1cfbd` | MSI AD102 RTX 4070 Ti SUPER | `0x1462:0x5100` | `44` (`0x2C`) | `95.02.6C.00.3E` | Jack | 0 defective TPCs; `OPT_NVENC_DEFECTIVE = 0x4`; FBP4/5 cut |
| `9f65b6b1fb85f446` | GALAX AD102 RTX 4070 Ti SUPER | `0x1b4c:0x18d4` | `43` (`0x2B`) | `95.02.6C.00.A5` | Jack / dogethdev (PR #11) | 7 defective TPCs (`GPC6` whole + `GPC2.TPC0`); `OPT_NVENC_DEFECTIVE = 0x4`; FBP2/3 cut |

All four dies ship 33 active TPC / 66 SM, 4 of 6 active FBPs, row 0 = `0x24D55E87` (`DSOV = 1`,
`PRODUCTION_MODE = 1`), and byte-identical on-die IFF rows (`0x2E3..0x33F`).

## Read-only silicon defect inventory

The table below summarizes each die's active floorsweep mask versus its factory
`OPT_TPC_GPC*_DEFECTIVE` and `OPT_TPC_GPC*_RECONFIG` fuses. The rightmost columns count TPCs
and SMs **not marked in `OPT_TPC_GPC*_DEFECTIVE`** — purely a read-only fuse inventory, not
a tested runtime configuration.

| PDI | active TPC | `TPC_DEFECTIVE` | `RECONFIG` TPC | unmarked TPC (excl. / incl. `RECONFIG`) | unmarked SM (excl. / incl. `RECONFIG`) |
|---|---|---|---|---|---|
| `37c3` | 33 | 10 | `GPC4.TPC0` (1) | **61–62** | **122–124** |
| `df9c` | 33 | 1 | `GPC8.TPC0` (1) | **70–71** | **140–142** |
| `1f74` | 33 | 0 | `GPC8.TPC0` (1) | **71–72** | **142–144** |
| `9f65` | 33 | 7 | `GPC8.TPC0` (1) | **64–65** | **128–130** |

Generated CSV: [`../map/per_die.csv`](../map/per_die.csv) and
[`../map/per_gpc.csv`](../map/per_gpc.csv).

## External anchors and coherence laws

To verify the TPC/GPC accounting model independently of our four dies, we cross-check against
public AD102 shadow dumps (including the two RTX 4090 dumps in `nvmmonkey/ad102-fuse-map` and
the 12-die / 144-GPC corpus checked in the 2026-12-12 external review):

| card / class | `TPC_DISABLE` popcount | `RECONFIG` popcount | computed active TPC (`72 − pop(RAW \| REC)`) | published spec |
|---|---|---|---|---|
| RTX 4090 `11f4` | 6 | 2 | **64** | 128 SM = 64 TPC ✔ |
| RTX 4090 `81ca` | 7 | 1 | **64** | 128 SM = 64 TPC ✔ |
| all RTX 4070 Ti SUPER AD102 dumps | 38 | 1 | **33** | 66 SM = 33 TPC ✔ |

Coherence invariants observed across the corpus:

- `STATUS_OPT_TPC_GPCg == (OPT_TPC_GPCg_DISABLE | OPT_TPC_GPCg_RECONFIG)` closes `12/12` GPCs
  on every die (`144/144` GPCs across all 12 dies in the external review).
- `DEFECTIVE ⊆ DISABLE` per GPC on every die.
- Whenever `OPT_GPC_DEFECTIVE` is set, all six `TPC_DEFECTIVE` bits (`0x3F`), all three
  `PES_DEFECTIVE` bits (`0x7`), and both `ROP_DEFECTIVE` bits (`0b11`) for that GPC are also
  set.
- `*_DEFECTIVE` and `*_DISABLE_CP` are **not strict mirrors** in general: on external RTX 4090
  `81ca`, `GPC10` has `TPC_DEFECTIVE = 0x3F` while `TPC_DISABLE_CP = 0x0C`. Inventory counts
  here use `*_DEFECTIVE` directly.
- On `9f65`, FBP2/3 L2 slice disables appear in Burst 1 despite zero memory `CP`/`DEFECTIVE`
  bits (`OPT_FBP_DEFECTIVE = 0` on all 12 dies examined to date).

## Caveats and interpretation limits

- **Unmarked ≠ proven working:** A zero in `OPT_TPC_GPC*_DEFECTIVE` means no defect fuse was
  blown for that TPC, not that the silicon was tested or certified at higher clocks or wider
  configurations (consistent with `nvmmonkey/ad102-fuse-map` finding #3).
- **`RECONFIG` TPC health is unknown:** Every 4070 Ti SUPER die carries 1 `RECONFIG` bit
  (`GPC4.TPC0` on `37c3`, `GPC8.TPC0` on `df9c`/`1f74`/`9f65`). Its underlying physical health
  is not established by read-only fuse inspection; hence every die is reported as an
  excl./incl. `RECONFIG` range.
- **Metadata notes:**
  - `df9c`'s original `shadow.json` run had blank sysfs PCI strings; its board vendor/subsystem
    (`GALAX`, `0x1b4c:0x18d4`) was confirmed from Jack's accompanying card dump metadata.
  - `1f74`'s `shadow.json` recorded `nvidia_smi` from sibling GPU `05:00.0` (`95.02.6C.00.82`)
    due to a pre-v0.4.0 collector bug on dual-GPU hosts; its actual VBIOS is `95.02.6C.00.3E`
    (fixed in `card.json` and `tools/ad102_collect.py`).
