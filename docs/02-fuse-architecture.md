# 02 — AD102 fuse architecture (as measured)

## The 1024-row macro

The fuse controller exposes a 10-bit row address (`0x000..0x3FF`, 1,024 × 32-bit words).
Four distinct regions are observed on AD102 hardware:

| rows | region | observed structure | notes |
|---|---|---|---|
| `0x000–0x143` | fixed / direct rows | rows `0..105` (53 pairs) satisfy `row[2k] == row[2k+1]` on all 4 dies; rows `106..323` hold single-copy/unpaired words (including 64-bit PDI across rows `172..174`) | raw row comparison table in `map/fixed_row_parity.csv` |
| `0x144–0x2E2` | fuseless-fuse records | 32-bit records: chain id `{31:30, 4:0}`, type bit `5 = 0`, block `18:6` (13-bit), data `29:19` (11-bit) | decoded into Chain 1 (floorsweep), Chain 2 (identity/cal/trim), and die-local Chains 23/33 |
| `0x2E3–0x33F` | on-die IFF | 93 rows (`bit 5 = 1` IFF records); **byte-identical across all observed AD102 dies** | platform-common boot-time register writes/modifies (see `docs/10-iff-and-aux-chains.md`) |
| `0x340–0x3FF` | KFUSE | 192 rows reserved for per-device HDCP key material | **never read by the collector; zeroed in all public datasets** |

## Fixed-row redundancy (`0x000..0x143`)

Across all four raw AD102 dies in this repository, the first 106 rows (`0x000..0x069`, 53
even/odd pairs) are exact redundant copies (`row[2k] == row[2k+1]`). Notably, row 0 and row 1
both read `0x24D55E87` on all four production dies.

Beyond row 105, rows include single-copy identity and defect data. Purely by cross-die
correlation against live BAR0 `0x820344`/`0x820348`, the 64-bit PDI sits at `r172[31:1] |
r173[0]` (`PDI_0`) and `r173[31:1] | r174[0]` (`PDI_1`) on every die.

## Fuseless chains (`0x144..0x2E2`)

Each fuseless-fuse (FF) record packs an 11-bit data slice addressed by `(chain_id, block)`:

- **Chain 1** — floorsweep masks and `TPC_GPC0..11_RECONFIG` (100% decoded; see
  `docs/03-chain1-floorsweep.md`).
- **Chain 2** — per-die identity, calibration, pad trims, and chip-probe mirrors (53 fields
  uniquely attributed across 4 dies; see `docs/04-chain2-status.md`).
- **Chains 23 & 33** — sparse, die-specific records absent on some cards (see
  `docs/10-iff-and-aux-chains.md`).

Note: Whether duplicate `(chain_id, block)` records in hardware combine via last-record-wins
or bitwise OR is currently underdetermined on our four dies (no conflicting non-nested
duplicates observed in the active chains).

## BAR0 register layers (`0x820000..0x825FFC`)

The 6,144-dword BAR0 window exposes:

- **Controller & status (`0x820000..0x820088`):** `FUSECTRL`, `FUSEADDR`, `FUSERDATA`,
  `EN_SW_OVERRIDE`, `IFF_RECORD` (`0x033F02E3`), `DEBUGCTRL` (`0x00400000`), and
  `DISABLE_SW_OVERRIDE_STATUS` (`1`).
- **Privilege-Level Masks (`0x8200D0..0x8200FC`, `0x823800..0x823B24`):** per-group read/write
  privilege masks; see `docs/08-lock-stack-map.md` for exact measured values and bit-level
  decoding.
- **Latched option shadows (`NV_FUSE_OPT_*`):** hardware's decoded view of fixed-row and
  fuseless-chain fields, including floorsweep masks (`*_DISABLE`, `*_RECONFIG`), defect flags
  (`*_DEFECTIVE`), chip-probe flags (`*_DISABLE_CP`), and calibration/identity fields.
- **Effective status (`NV_FUSE_STATUS_OPT_*`):** read-only effective masks reflecting the
  active floorsweep state (verified `12/12` GPCs: `STATUS_OPT_TPC_GPCg == OPT_TPC_GPCg_DISABLE
  | OPT_TPC_GPCg_RECONFIG`).
