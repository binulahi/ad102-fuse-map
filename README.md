# AD102 fuse map

NVIDIA **AD102** (Ada Lovelace) fuse-map research: validated field map, multi-die
differential results, masked raw dumps, read-only tooling, and a live open-problems list.

This is a clean-room, read-only project: nothing here programs fuses, flashes firmware, or
modifies a card. The only device operations are documented fuse-controller **read** commands
and BAR0 reads.

[![verify](https://github.com/binulahi/ad102-fuse-map/actions/workflows/ci.yml/badge.svg)](https://github.com/binulahi/ad102-fuse-map/actions/workflows/ci.yml)

## Status

See **[STATUS.md](STATUS.md)** for the generated summary. At a glance:

| area | state |
|---|---|
| Fixed-row fuse map (860 fields) | validated on 3 AD102 dies; every readable field matches raw rows; redundancy copies agree |
| Chain 1 (floorsweep) | **100%** — 12/12 mask fields cross-checked against live shadows; 115/115 one-bits attributed |
| Chain 2 (identity/cal/trim) | 158/417 one-bits attributed; 46 fields uniquely located; 128 ambiguous (112 constant across current dies) |
| Per-die defect atlas / ceilings | computed per card (see STATUS) |
| RTL/behavioural gating | open — requires a post-glitch truth table |
| Unlock/glitch campaign | methodology + status only (no step-by-step destructive procedures) |

## Cards in this repo (masked)

| PDI | card | note |
|---|---|---|
| `37c373b35d36e62e` | ASUS PRIME-RTX4070TIS | harvested die, 10 defective TPCs → 61 usable TPC (122 SM); 62 only if its dead RECONFIG TPC worked |
| `df9c093c4205bdb5` | Jack card #1 | one defective TPC → 70 usable TPC, 71 if its RECONFIG TPC is usable |
| `1f7486178ce1cfbd` | Jack card #2 (MSI) | clean die, 0 defective TPCs → 71 usable TPC, 72 if its RECONFIG TPC is usable |

Raw rows are published with **KFUSE rows `0x340–0x3FF` masked** — that block is the card's
per-device HDCP key set and never belongs in a public repo. See [SECURITY.md](SECURITY.md).

## Map artifacts

- [`map/ad102_fuse_map.json`](map/ad102_fuse_map.json) — machine-readable snapshot
- [`map/per_die.csv`](map/per_die.csv) — per-card masks, defects, ceilings
- [`map/chain1_floorsweep.csv`](map/chain1_floorsweep.csv) — validated floorsweep field table
- [`map/chain2_attribution.csv`](map/chain2_attribution.csv) — uniquely located Chain-2 fields
- [`map/chain2_ambiguous.csv`](map/chain2_ambiguous.csv) — remaining ambiguity and why
- [`map/register_map.csv`](map/register_map.csv) — every NV_FUSE register: address, width, class
- [`map/register_fields.csv`](map/register_fields.csv) — every register bitfield name/position
- [`map/fixed_row_map.csv`](map/fixed_row_map.csv) — fixed-row alias slices + per-card values
- [`map/chain1_bits.csv`](map/chain1_bits.csv) / [`map/chain2_coverage.csv`](map/chain2_coverage.csv) — bit-by-bit chains
- [`map/security_registers.csv`](map/security_registers.csv) — PLM/DSOV/debug registers per card
- [`tools/field_table.json`](tools/field_table.json) — derived field/alias coordinates used by the tools
- per-card named fuses, FF/IFF records and plain windows under [`data/cards/`](data/cards/)

## Tools

Everything is pure Python 3 (stdlib only), read-only:

- [`tools/ad102_collect.py`](tools/ad102_collect.py) — collect raw rows + full BAR0 fuse window
  from any AD102 card (the same tool used for the dumps here)
- [`tools/verify_card.py`](tools/verify_card.py) — independently validates a card dataset
- [`tools/analyze_cards.py`](tools/analyze_cards.py) — regenerates STATUS/map/site from data
- [`tools/field_table.json`](tools/field_table.json) — derived field coordinates
- [`tools/ad102_rowdump_kmod.c`](tools/ad102_rowdump_kmod.c) — kernel-module fallback for
  systems that block BAR0 resource mmap

Validation in CI: every dataset is re-verified and the generated files must match the commit.

## Pages

The GitHub Pages site is generated from these artifacts:
[overview](https://binulahi.github.io/ad102-fuse-map/) · [cards & defect atlas](https://binulahi.github.io/ad102-fuse-map/cards.html) ·
[searchable fuse map](https://binulahi.github.io/ad102-fuse-map/map.html) · [Chain 1](https://binulahi.github.io/ad102-fuse-map/chain1.html) ·
[Chain 2](https://binulahi.github.io/ad102-fuse-map/chain2.html) · [open problems](https://binulahi.github.io/ad102-fuse-map/open.html) ·
[contribute](https://binulahi.github.io/ad102-fuse-map/contribute.html).

## Contribute a dump

If you own an AD102 card (RTX 4070 Ti SUPER *AD102* `10de:2689`, RTX 4090 / 4090 D,
RTX 6000 Ada, L40/L40S), please run the read-only collector:

```bash
tar xzf dump/ad102_rowdump_kit.tar.gz
sudo ./ad102_rowdump_kit/run.sh
```

Then open a PR adding your bundle under `data/cards/<PDI>/` (see [CONTRIBUTING.md](CONTRIBUTING.md)).
The highest-value missing reference is a **4090 / 4090 D / RTX 6000 Ada raw dump** (resolves
Chain-2 fields that are constant across our current dies).

## Docs

Start with [docs/00-methodology.md](docs/00-methodology.md), then
[02-fuse-architecture.md](docs/02-fuse-architecture.md), [03-chain1-floorsweep.md](docs/03-chain1-floorsweep.md),
[04-chain2-status.md](docs/04-chain2-status.md) and [05-multidie-results.md](docs/05-multidie-results.md).
Open behavioural questions: [06-rtl-gating-open.md](docs/06-rtl-gating-open.md);
hardware campaign methodology: [07-hardware-campaign.md](docs/07-hardware-campaign.md).
Also: [08-lock-stack-map.md](docs/08-lock-stack-map.md) (measured PLM/DSOV state),
[09-glossary-and-field-dictionary.md](docs/09-glossary-and-field-dictionary.md),
[10-iff-and-aux-chains.md](docs/10-iff-and-aux-chains.md),
[11-errata-and-provenance.md](docs/11-errata-and-provenance.md) (corrected GA100/Ampere claims),
[12-related-work.md](docs/12-related-work.md) (prior public map by Kit/nvmmonkey).

## What is not in this repo (yet)

This is a validated map and corpus, not a complete reverse-engineered database:

- **Chain-2 is incomplete:** 158/417 bits attributed; 128 fields still ambiguous (112 of them
  constant across the current three dies). More raw dies are needed.
- **No functional/behavioural truth table:** the RTL gating and post-glitch behaviour are not
  measured. Ceilings are fuse-derived, not tested.
- **No board/power docs:** board taps, VRM and memory-pad details are not published yet (they
  need verification and depend on the physical card).
- **No field descriptions for all 1,554 registers:** names/positions/classes are exported, but
  semantic descriptions exist only where measured.
- **No KFUSE key material, VBIOS images, vendor source text, or destructive procedures** — by
  policy (see [`SECURITY.md`](SECURITY.md)).

## License & attribution

Code and documentation: MIT (see [LICENSE](LICENSE)). Data contributed by card owners;
see [NOTICE](NOTICE) and [CONTRIBUTORS.md](CONTRIBUTORS.md). Prior public shadow map by
**Kit/nvmmonkey** (MIT): see [docs/12-related-work.md](docs/12-related-work.md). Field names/offsets are derived coordinates cross-validated against
independent hardware reads; no proprietary source text is included. Not affiliated with NVIDIA.

