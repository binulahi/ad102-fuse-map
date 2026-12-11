# Data format

Each card lives in `data/cards/<PDI>/`:

| file | contents |
|---|---|
| `ad102_<PDI>_rows.txt` | 1024 raw eFuse rows (32-bit words). Header declares KFUSE masking; rows `0x340–0x3FF` are zeroed. |
| `ad102_<PDI>_shadow.json` | BAR0 `NV_FUSE` window `0x820000..0x825FFC`: `readable`, `readable_all`, `window_b64` (le64, 6144 dwords incl. `0xBADF`), counts, PDI/PMC metadata. Contains no KFUSE key words. |
| `card.json` | card model/vendor/subsystem/VBIOS/SKU, contributor, consent, capture note, KFUSE policy, defect profile. |
| `README.md` | attribution/provenance note. |
| `ad102_<PDI>_window_6144.txt` | plain-text BAR0 window: `0x<offset> 0x<value>` for all 6144 dwords (zeros and `0xBADF` included). |
| `ad102_<PDI>_fuses.csv` | every non-zero named `NV_FUSE` register with value/width/class (KFUSE key registers excluded). |
| `ad102_<PDI>_ff_records.csv` | decoded rows `0x144–0x33F`: fuseless/FF and on-die-IFF records (row, chain, block, 11-bit data, raw). |
| `ad102_<PDI>_iff_rows.csv` | raw non-zero on-die IFF rows `0x2E3–0x33F`. |

Rules:

- **Never** publish unmasked KFUSE rows (`0x340–0x3FF`).
- No VBIOS/firmware blobs, no hostnames/serials, no keys.
- Each dataset must pass `python3 tools/verify_card.py`.
- `data/sha256sums.txt` is regenerated on updates.

`tools/field_table.json` holds the derived field coordinates (row/bit slices) used by the
verifier; it contains coordinates only, not vendor source text.
