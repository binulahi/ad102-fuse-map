# Contributing

Thanks for helping. This project is a **strict clean-room, read-only** hardware map of the
NVIDIA AD102 fuse subsystem. Contributions are read-only hardware captures, mapping analysis,
and verification tooling.

## Contributing a card dump (most valuable)

1. Confirm the card is an **AD102** (`PMC_BOOT_0 >> 16 == 0x1920`); AD103 4070 Ti SUPERs are
   out of scope. The collector refuses non-AD102 automatically.
2. On Linux (root needed only for BAR0 access):
   ```bash
   tar xzf dump/ad102_rowdump_kit.tar.gz
   sudo ./ad102_rowdump_kit/run.sh
   ```
   It captures the sanitized BAR0 window first (zeroing `0x820004/0x820008/0x82000C`), reads
   only rows `0x000..0x33F` via `CMD_READ`, emits synthetic zeros for KFUSE `0x340..0x3FF`,
   and makes no fuse writes, flashes, or driver modifications.
3. Extract the printed `ad102_<pdi>_bundle.tar.gz` and create `data/cards/<pdi>/` containing:
   - `ad102_<pdi>_rows.txt` — **KFUSE rows `0x340..0x3FF` must be zeroed**
   - `ad102_<pdi>_shadow.json` — sanitized BAR0 fuse window
   - `card.json` — `pdi`, `card_model`, `vendor`, `device_id`, `subsystem`, `vbios`, `sku_id`,
     `contributed_by`, `consent`, `capture`, `kfuse`, `defect_profile`
   - `README.md` — provenance and attribution note
4. Regenerate and verify locally:
   ```bash
   python3 tools/verify_card.py
   python3 tools/analyze_cards.py
   python3 tools/export_maps.py
   python3 tools/build_site.py
   python3 tools/repo_guard.py
   ```
5. Open a PR. CI runs the same five commands and rejects stale generated files.

## Rules

- **Never publish unmasked KFUSE rows** (`0x340..0x3FF`) or non-zero controller residue
  (`0x820004/0x820008/0x82000C`).
- **Strict clean-room policy:** No VBIOS/ROM binaries, firmware blobs, vendor headers, or bulk
  vendor-derived coordinate tables in PRs.
- **Read-only scope:** Fuse-burning, glitching, or bypass procedures are out of scope.
- Each dataset requires explicit owner consent for public release (recorded in `card.json`).
- Keep files deterministic and free of hostnames, `/proc/cmdline`, serial numbers, or tokens.

## PR checklist

- [ ] `python3 tools/verify_card.py` passes
- [ ] `analyze_cards.py`, `export_maps.py`, and `build_site.py` run and committed
- [ ] `python3 tools/repo_guard.py` passes
- [ ] `card.json` consent and board/VBIOS metadata verified
