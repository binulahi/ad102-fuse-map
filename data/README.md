# Data format

Each card lives in `data/cards/<PDI>/`:

| file | contents |
|---|---|
| `ad102_<PDI>_rows.txt` | 1024 raw eFuse rows (32-bit words). Header declares KFUSE masking; rows `0x340–0x3FF` are zeroed. |
| `ad102_<PDI>_shadow.json` | BAR0 `NV_FUSE` window `0x820000..0x825FFC`: `readable`, `readable_all`, `window_b64` (le64, 6144 dwords incl. `0xBADF`), counts, PDI/PMC metadata. Contains no KFUSE key words. |
| `card.json` | card model/vendor/subsystem/VBIOS/SKU, contributor, consent, capture note, KFUSE policy, defect profile. |
| `README.md` | attribution/provenance note. |

Rules:

- **Never** publish unmasked KFUSE rows (`0x340–0x3FF`).
- No VBIOS/firmware blobs, no hostnames/serials, no keys.
- Each dataset must pass `python3 tools/verify_card.py`.
- `data/sha256sums.txt` is regenerated on updates.

`tools/field_table.json` holds the derived field coordinates (row/bit slices) used by the
verifier; it contains coordinates only, not vendor source text.
