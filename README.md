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
- [`tools/field_table.json`](tools/field_table.json) — derived field/alias coordinates used by the verifier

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

## License & attribution

Code and documentation: MIT (see [LICENSE](LICENSE)). Data contributed by card owners;
see [NOTICE](NOTICE). Field names/offsets are derived coordinates cross-validated against
independent hardware reads; no proprietary source text is included. Not affiliated with NVIDIA.

