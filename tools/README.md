# Tools

All tools are pure Python 3 (stdlib only) and read-only on hardware.

| tool | purpose |
|---|---|
| `ad102_collect.py` | Collect raw rows + full BAR0 fuse window from an AD102 card. Read-only fuse-controller `CMD_READ`. |
| `ad102_rowdump_kmod.c` / `Makefile.kmod` | Kernel-module fallback for systems where BAR0 resource mmap is blocked. |
| `verify_card.py` | Independently validate a `data/cards/<pdi>/` dataset: rows, PDI, fixed-row decode vs shadow, redundancy copies, masking policy. Used by CI. |
| `analyze_cards.py` | Regenerate `STATUS.md`, `map/*`, `site/` from all datasets. Deterministic; CI fails if committed outputs are stale. |
| `gen_field_table.py` | Regenerate `field_table.json` from a local reference header (not needed for normal use; the derived table is committed). |
| `field_table.json` | Derived field/alias coordinates used by the tools. No vendor source text included. |

## Typical workflow

```bash
python3 tools/verify_card.py data/cards/<PDI>
python3 tools/analyze_cards.py      # update STATUS/map/site, then commit
```
