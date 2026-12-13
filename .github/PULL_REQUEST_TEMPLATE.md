## Summary

## Checklist

- [ ] `python3 tools/verify_card.py` passes
- [ ] `python3 tools/analyze_cards.py`, `python3 tools/export_maps.py`, and `python3 tools/build_site.py` run and generated files committed
- [ ] `python3 tools/repo_guard.py` passes
- [ ] no unmasked KFUSE rows (`0x340..0x3FF`), controller residue (`0x820004/0x820008/0x82000C`), VBIOS blobs, or vendor headers
- [ ] new/changed claims include evidence provenance
- [ ] data contributor consent and board/VBIOS metadata verified in `card.json`
