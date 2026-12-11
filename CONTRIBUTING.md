# Contributing

Thanks for helping. The project is read-only and clean-room; contributions are data and
analysis, not exploits.

## Contributing a card dump (most valuable)

1. Confirm the card is an **AD102** (`PMC_BOOT_0 >> 16 == 0x1920`); AD103 4070 Ti SUPERs are
   out of scope. The collector refuses non-AD102 automatically.
2. On Linux (root needed only for BAR0 access), from the repo:
   ```bash
   tar xzf dump/ad102_rowdump_kit.tar.gz
   sudo ./ad102_rowdump_kit/run.sh
   ```
   It performs read-only BAR0 reads and fuse-controller `CMD_READ` only; no writes/flash.
3. The tool prints one `ad102_<pdi>_bundle.tar.gz`. Extract it and create
   `data/cards/<pdi>/` containing:
   - `ad102_<pdi>_rows.txt` — **KFUSE rows `0x340–0x3FF` must be zeroed**
   - `ad102_<pdi>_shadow.json` — full BAR0 fuse window (no key material)
   - `card.json` — pdi, card model, vendor, subsystem, VBIOS, SKU id, contributor, consent
   - `README.md` — provenance/attribution note
4. Run `python3 tools/verify_card.py` and `python3 tools/analyze_cards.py`; both must pass.
5. Open a PR. CI re-verifies and regenerates STATUS/map; stale generated files fail CI.

## Rules

- **Never publish unmasked KFUSE rows** (per-device HDCP keys) or any key material.
- No VBIOS ROM images, no firmware blobs, no leaked vendor source text in PRs.
- Destructive procedures (fuse burning, glitching step-by-step) are out of scope for this
  repo; methodology/status discussion only.
- Each dataset needs explicit owner consent for public release (recorded in `card.json`).
- Keep files small and deterministic; no hostnames/serials.

## Analysis contributions

- New claims need an evidence tag and citations (see `docs/01-validation.md`).
- A claim is "validated" only with ≥2 independent AD102 sources.
- If you correct a claim, update the docs and the claim ledger; generated files update via
  `tools/analyze_cards.py`.

## PR checklist

- [ ] `python3 tools/verify_card.py` passes
- [ ] `python3 tools/analyze_cards.py` run and generated files committed
- [ ] no secrets/keys/VBIOS/unmasked KFUSE
- [ ] `card.json` consent/attribution complete
