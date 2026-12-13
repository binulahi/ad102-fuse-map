# Tools

All tools are pure Python 3 (stdlib only), strict clean-room, and strictly read-only on
hardware.

| tool | purpose |
|---|---|
| `ad102_collect.py` | Collect sanitized BAR0 `NV_FUSE` window (captured first; `0x820004/0x820008/0x82000C` zeroed) and raw rows `0x000..0x33F` via `CMD_READ` (KFUSE `0x340..0x3FF` never read; BDF-matched `nvidia-smi`; no hostname/cmdline/VBIOS by default). |
| `ad102_rowdump_kmod.c` / `Makefile.kmod` | Kernel-module fallback when sysfs BAR0 resource mmap is blocked (`CMD_READ` capped at `< 0x340`). |
| `empirical_schema.py` | Clean-room schema of `280` hardware-validated `NV_FUSE` registers, Chain-1 layout (`14` fields), empirical PDI/fuseless decoders, and `decode_plm()`. |
| `verify_card.py` | Independently validate `data/cards/<pdi>/`: `1024` rows, KFUSE mask, controller residue, PDI (`rows 172..174` + BAR0), `53/53` fixed-row parity (`rows 0..105`), `14/14` Chain 1, `12/12` `STATUS_OPT_TPC == RAW \| RECONFIG`, and cross-die IFF identity. |
| `analyze_cards.py` | Regenerate `STATUS.md`, `map/per_die.csv`, `map/chain1_floorsweep.csv`, `map/chain2_attribution.csv`, `map/chain2_ambiguous.csv`, and `map/ad102_fuse_map.json`. |
| `export_maps.py` | Export `map/empirical_registers.csv`, `map/security_registers.csv` (with decoded PLMs), `map/fixed_row_parity.csv`, `map/row0_bits.csv`, `map/chain1_bits.csv`, `map/chain2_coverage.csv`, `map/aux_chains.csv`, `map/per_gpc.csv`, per-card files, and SHA-256 checksums. |
| `build_site.py` | Build the static GitHub Pages site (`site/`). |
| `repo_guard.py` | CI guard rejecting binary/ROM blobs, key/token material, unmasked KFUSE rows, controller residue, forbidden host metadata, and non-clean-room bulk tables or provenance markers. |
| `sanitize_cards.py` | Utility to zero controller residue (`0x820004/8/C`) and verify no host metadata in card datasets. |

## Standard regeneration pipeline

```bash
python3 tools/verify_card.py
python3 tools/analyze_cards.py
python3 tools/export_maps.py
python3 tools/build_site.py
python3 tools/repo_guard.py
```
