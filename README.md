# AD102 fuse map

Strict clean-room, read-only hardware documentation of the NVIDIA **AD102** (Ada Lovelace)
fuse subsystem: empirical register schema, 100% Chain-1 floorsweep map, multi-die Chain-2
differential attribution, decoded PLM lock registers, KFUSE-masked raw dumps, and read-only
Linux collection tooling.

Nothing in this repository programs fuses, flashes firmware, modifies cards, or redistributes
vendor headers or key material. The only device operations in the collector are documented
BAR0 reads and fuse-controller `CMD_READ` commands (`row < 0x340`).

[![verify](https://github.com/binulahi/ad102-fuse-map/actions/workflows/ci.yml/badge.svg)](https://github.com/binulahi/ad102-fuse-map/actions/workflows/ci.yml)

## Status

See **[STATUS.md](STATUS.md)** for the auto-generated summary. At a glance:

| area | state |
|---|---|
| Empirical register schema (`tools/empirical_schema.py`) | `280` hardware-validated `NV_FUSE` registers (strict clean-room, zero vendor header tables) |
| Fixed-row parity & identity (`0x000..0x143`) | `53/53` even/odd pairs (`rows 0..105`) agree on all 4 dies; 64-bit PDI matches raw rows (`172..174`) & BAR0 (`0x820344/48`) |
| On-die IFF (`0x2E3..0x33F`) | `93/93` rows byte-identical across all 4 repo dies (platform-common boot program) |
| Chain 1 (floorsweep) | **100%** — `14/14` fields match live BAR0 on all 4 dies (`0` unmapped set bits); `12/12` GPCs close via `STATUS == RAW \| RECONFIG` |
| Chain 2 (identity / cal / trim) | `165/417` one-bits on `37c3` uniquely attributed to `53` registers; `15` anchored fields ambiguous; `543` constant / `80` varying unmapped non-zero BAR0 offsets |
| PLM / security state | `17` `NV_FUSE` PLMs measured & accurately decoded (`docs/08-lock-stack-map.md`); verified identical pre-driver vs. post-driver |

## Committed AD102 dies (KFUSE-masked)

| PDI | card | subsystem | SKU | VBIOS | fused defect profile | unmarked TPC / SM |
|---|---|---|---|---|---|---|
| `37c373b35d36e62e` | ASUS PRIME-RTX4070TIS | `0x1043:0x89b9` | `42` | `95.02.6C.00.94` | 10 defective TPCs (`GPC7` whole + 4 singles) | 61–62 TPC / 122–124 SM |
| `df9c093c4205bdb5` | GALAX AD102 RTX 4070 Ti SUPER | `0x1b4c:0x18d4` | `43` | `95.02.6C.00.82` | 1 defective TPC (`GPC6.TPC5`); FBP2/3 cut | 70–71 TPC / 140–142 SM |
| `1f7486178ce1cfbd` | MSI AD102 RTX 4070 Ti SUPER | `0x1462:0x5100` | `44` | `95.02.6C.00.3E` | 0 defective TPCs; `NVENC_DEFECTIVE = 4`; FBP4/5 cut | 71–72 TPC / 142–144 SM |
| `9f65b6b1fb85f446` | GALAX AD102 RTX 4070 Ti SUPER | `0x1b4c:0x18d4` | `43` | `95.02.6C.00.A5` | 7 defective TPCs (`GPC6` whole + `GPC2.TPC0`); FBP2/3 cut | 64–65 TPC / 128–130 SM |

Raw rows are published with **KFUSE rows `0x340..0x3FF` zeroed** (per-device HDCP key region)
and fuse-controller residue (`0x820004`, `0x820008`, `0x82000C`) sanitized. See
[SECURITY.md](SECURITY.md).

## Map artifacts

- [`map/ad102_fuse_map.json`](map/ad102_fuse_map.json) — machine-readable snapshot
- [`map/empirical_registers.csv`](map/empirical_registers.csv) — all 280 hardware-validated `NV_FUSE` registers + live per-die values
- [`map/security_registers.csv`](map/security_registers.csv) — controller/security/PLM registers with decoded PLM permissions
- [`map/fixed_row_parity.csv`](map/fixed_row_parity.csv) — raw fixed rows `0x000..0x143` across all dies (parity & diffs)
- [`map/row0_bits.csv`](map/row0_bits.csv) — raw row-0 bit breakdown across all dies
- [`map/per_die.csv`](map/per_die.csv) & [`map/per_gpc.csv`](map/per_gpc.csv) — per-die and per-GPC floorsweep and defect inventories
- [`map/chain1_floorsweep.csv`](map/chain1_floorsweep.csv) & [`map/chain1_bits.csv`](map/chain1_bits.csv) — validated Chain-1 fields and bit-by-bit stream
- [`map/chain2_attribution.csv`](map/chain2_attribution.csv), [`map/chain2_ambiguous.csv`](map/chain2_ambiguous.csv), [`map/chain2_coverage.csv`](map/chain2_coverage.csv) — Chain-2 differential attribution
- [`map/aux_chains.csv`](map/aux_chains.csv) — die-local Chains 23 and 33
- per-card plain BAR0 windows, empirical non-zero fuses, and FF/IFF records under [`data/cards/`](data/cards/)

## Tools

Pure Python 3 (stdlib only), strictly read-only:

- [`tools/ad102_collect.py`](tools/ad102_collect.py) — read-only collector (`BAR0` captured first, `CMD_READ < 0x340`, controller residue zeroed, BDF-matched `nvidia-smi`)
- [`tools/ad102_rowdump_kmod.c`](tools/ad102_rowdump_kmod.c) — kernel-module fallback when sysfs BAR0 mmap is blocked
- [`tools/empirical_schema.py`](tools/empirical_schema.py) — clean-room hardware-validated register & Chain-1 schema
- [`tools/verify_card.py`](tools/verify_card.py) — independent dataset validator (KFUSE mask, PDI, parity, Chain 1, TPC closure, IFF identity)
- [`tools/analyze_cards.py`](tools/analyze_cards.py) — regenerates `STATUS.md` and core `map/` summaries
- [`tools/export_maps.py`](tools/export_maps.py) — exports clean-room CSVs, per-card files, and SHA-256 checksums
- [`tools/build_site.py`](tools/build_site.py) — builds the GitHub Pages site
- [`tools/repo_guard.py`](tools/repo_guard.py) — CI guard rejecting blobs, secrets, unmasked KFUSE, controller residue, and non-clean-room tables

## Interactive site (GitHub Pages)

[Overview](https://binulahi.github.io/ad102-fuse-map/) ·
[Cards & defect atlas](https://binulahi.github.io/ad102-fuse-map/cards.html) ·
[Fuse map browser](https://binulahi.github.io/ad102-fuse-map/map.html) ·
[Chain 1](https://binulahi.github.io/ad102-fuse-map/chain1.html) ·
[Chain 2](https://binulahi.github.io/ad102-fuse-map/chain2.html) ·
[Open problems](https://binulahi.github.io/ad102-fuse-map/open.html) ·
[Contribute](https://binulahi.github.io/ad102-fuse-map/contribute.html)

## Contribute a dump

If you have an AD102 GPU (**RTX 4090 / 4090 D / RTX 6000 Ada / L40 / L40S** — highest
priority — or an **RTX 4070 Ti SUPER AD102** `10de:2689`), run the read-only kit on Linux:

```bash
tar xzf dump/ad102_rowdump_kit.tar.gz
sudo ./ad102_rowdump_kit/run.sh
```

Then open a PR adding `data/cards/<PDI>/` (see [CONTRIBUTING.md](CONTRIBUTING.md)).

## Documentation

- [00-methodology.md](docs/00-methodology.md) — read-only capture interfaces and evidence rules
- [01-validation.md](docs/01-validation.md) — automated invariants and external anchors
- [02-fuse-architecture.md](docs/02-fuse-architecture.md) — 1,024-row macro layout and BAR0 layers
- [03-chain1-floorsweep.md](docs/03-chain1-floorsweep.md) — 14/14 Chain-1 fields and open ties
- [04-chain2-status.md](docs/04-chain2-status.md) — Chain-2 cross-die differential attribution
- [05-multidie-results.md](docs/05-multidie-results.md) — 4-die silicon defect inventory and coherence laws
- [08-lock-stack-map.md](docs/08-lock-stack-map.md) — measured PLM & security register map
- [09-glossary-and-field-dictionary.md](docs/09-glossary-and-field-dictionary.md) — terminology and CSV index
- [10-iff-and-aux-chains.md](docs/10-iff-and-aux-chains.md) — platform-common on-die IFF and Chains 23/33
- [11-errata-and-provenance.md](docs/11-errata-and-provenance.md) — corrections log through v0.4.0
- [12-related-work.md](docs/12-related-work.md) — prior public map (`nvmmonkey/ad102-fuse-map`) & credits
- [13-external-review-2026-12-12.md](docs/13-external-review-2026-12-12.md) — external 12-die review & fixes

## License & attribution

Code and documentation: MIT ([LICENSE](LICENSE)). Card datasets are contributed with owner
permission; see [NOTICE](NOTICE) and [CONTRIBUTORS.md](CONTRIBUTORS.md). Prior public shadow
map by **Kit / nvmmonkey** (MIT). Not affiliated with NVIDIA Corporation.
