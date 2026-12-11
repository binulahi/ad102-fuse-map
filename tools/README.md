# Tools

All tools are pure Python 3 (stdlib only) and read-only on hardware.

| tool | purpose |
|---|---|
| `ad102_collect.py` | Collect raw rows + full BAR0 fuse window from an AD102 card. Read-only fuse-controller `CMD_READ`. |
| `ad102_rowdump_kmod.c` / `Makefile.kmod` | Kernel-module fallback for systems where BAR0 resource mmap is blocked. |
| `verify_card.py` | Independently validate a `data/cards/<pdi>/` dataset: rows, PDI, fixed-row decode vs shadow, redundancy copies, masking policy. Used by CI. |
| `analyze_cards.py` | Regenerate `STATUS.md`, `map/*`, `site/` from all datasets. Deterministic; CI fails if committed outputs are stale. |
| `export_maps.py` | Export `map/register_map.csv`, `map/register_fields.csv`, `map/fixed_row_map.csv`, `map/chain1_bits.csv`, `map/chain2_coverage.csv`, `map/security_registers.csv`, row0 bits, checksums and per-card text/CSV files. |
| `repo_guard.py` | CI hygiene: refuses binary/ROM blobs, key/token material, unmasked KFUSE rows, missing card files. |
| `build_site.py` | Build the GitHub Pages site: dashboard, per-die defect atlas, searchable fuse-map browser, Chain-1/2 visualisations, open problems, contribute page. |
| `gen_field_table.py` | Regenerate `field_table.json` from a local reference header (not needed for normal use; the derived table is committed). |
| `field_table.json` | Derived field/alias coordinates used by the tools. No vendor source text included. |

## Typical workflow

```bash
python3 tools/verify_card.py data/cards/<PDI>
python3 tools/analyze_cards.py      # update STATUS/map/site
python3 tools/export_maps.py        # update extended maps + per-card exports
python3 tools/repo_guard.py         # hygiene check
```
