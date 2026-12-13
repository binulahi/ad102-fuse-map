# Map artifacts

Generated clean-room files only; regenerate with `tools/analyze_cards.py` and
`tools/export_maps.py`. Do not hand-edit.

| file | contents |
|---|---|
| `ad102_fuse_map.json` | machine-readable snapshot: cards, fixed-row parity summary, Chain-1 layout, Chain-2 attribution, unmapped BAR0 survey |
| `per_die.csv` | per-card floorsweep masks, defect counts, `RECONFIG`, and unmarked TPC/SM inventory |
| `per_gpc.csv` | per-die, per-GPC floorsweep and defect matrix (`12` GPCs × `4` dies) |
| `empirical_registers.csv` | all `280` hardware-validated `NV_FUSE` registers with live per-die BAR0 values |
| `security_registers.csv` | measured controller, security, and PLM registers with accurate `plm_decoded` permissions |
| `fixed_row_parity.csv` | raw fixed rows `0x000..0x143` across all dies (even/odd parity in `0..105` and cross-die diffs) |
| `row0_bits.csv` | raw row-0 bit breakdown per card (`0x24D55E87` on all observed dies) |
| `chain1_floorsweep.csv` | `14` Chain-1 fields across all dies with Chain-1 value, live BAR0 value, match flag, and tie notes |
| `chain1_bits.csv` | bit-by-bit Chain-1 stream (`427` bits, `0..426`) per card |
| `chain2_attribution.csv` | `53` uniquely located Chain-2 registers: bit position, width, per-card values |
| `chain2_ambiguous.csv` | remaining ambiguous empirically anchored Chain-2 registers with candidate counts |
| `chain2_coverage.csv` | bit-by-bit Chain-2 stream (`2,508` bits) with attributed/unattributed status |
| `aux_chains.csv` | die-local Chain-23 and Chain-33 records |
| `sha256sums.txt` | SHA-256 checksums of this directory |

Per-card text/CSV exports live in `data/cards/<PDI>/`:
`_window_6144.txt`, `_fuses.csv`, `_ff_records.csv`, and `_iff_rows.csv`.
