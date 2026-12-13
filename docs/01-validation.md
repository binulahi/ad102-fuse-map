# 01 — Validation

## The independence rule

Two checks are independent only if they rely on different **artifacts, mechanisms, physical
dies, or operators**. Repeating the same source twice does not count.

Valid independent sources on AD102 include:

- live hardware BAR0 measurement (E0),
- raw eFuse row reconstruction (E1),
- independent physical AD102 dies (E2),
- physical even/odd redundant fuse copies in silicon (rows `0..105`),
- external public AD102 shadow/runtime anchors (E3, e.g. RTX 4090 dumps),
- independent re-derivation by an external reviewer or tool.

## What is validated today (automated in `tools/verify_card.py`)

Every dataset in `data/cards/` is verified in CI against six independent checks:

1. **Completeness & privacy policy:** 1,024 rows present; KFUSE rows `0x340..0x3FF` are all
   zero; BAR0 controller residue (`0x820004`, `0x820008`, `0x82000C`) is zero; `PMC_BOOT_0`
   matches AD102 (`0x1920xxxx`); `0xBADF` count equals `4348`.
2. **PDI self-identification:** 64-bit PDI reconstructed empirically from raw rows `172..174`
   matches live BAR0 (`0x820344`/`0x820348`), `shadow.json`, `card.json`, and the directory
   name.
3. **Fixed-row redundancy parity:** `53/53` even/odd pairs across rows `0..105` agree
   (`row[2k] == row[2k+1]`) on every die.
4. **Chain-1 floorsweep closure:** all `14/14` Chain-1 fields decode from raw rows
   `0x144..0x2E2` and match live BAR0 `NV_FUSE_OPT_*` shadows on every die, with `0` unmapped
   set bits.
5. **GPC/TPC effective-mask closure:** `NV_FUSE_STATUS_OPT_TPC_GPCg == (OPT_TPC_GPCg_DISABLE
   | OPT_TPC_GPCg_RECONFIG)` holds for `12/12` GPCs on every die (and across all 12 dies in
   the 2026-12-12 external cross-check).
6. **Cross-die on-die IFF identity:** all 93 rows of the on-die IFF region (`0x2E3..0x33F`)
   are byte-identical across all 4 repo dies (and across all 5 raw dies in the 2026-12-12
   external review).

## External GPC/TPC anchor

Under `active TPC = 72 − popcount(TPC_DISABLE | RECONFIG)`:

- Public RTX 4090 shadow dumps (`11f4`, `81ca` from `nvmmonkey/ad102-fuse-map`) compute
  exactly **64 TPC / 128 SM**, matching the published RTX 4090 specification.
- Every RTX 4070 Ti SUPER AD102 dump computes exactly **33 TPC / 66 SM**, matching the
  published RTX 4070 Ti SUPER specification and live CUDA/RM SM counts.
- Across all observed dies, `DEFECTIVE ⊆ DISABLE` holds without exception, and whenever
  `OPT_GPC_DEFECTIVE` is set, the corresponding per-GPC `TPC`, `PES`, and `ROP` defect fields
  are coherently populated.

## Known caveats

- **Logical rows:** Raw-row reads return logical rows behind the hardware row remapper; all
  datasets are compared in logical-row coordinates.
- **`0xBADF` readback:** `0xBADFxxxx` words in the BAR0 window are normal unmapped or
  PLM-blocked readbacks (for example, `0xBADF510C` under `R:L2+L3` PLMs `0xFFFFFFFC`).
- **Tied labels:** `OPT_FBP_DISABLE` and `OPT_FBIO_DISABLE` are identical on all observed
  dies, so Chain-1 bits `74..79` vs `275..280` remain value-tied (Issue #8).
- **`GPC7_RECONFIG` (bit 396):** Inferred from the contiguous `354..425` array and confirmed
  at `GPC4=378` and `GPC8=402`, but not yet observed set in a raw dump (Issue #7).

## Falsification backlog

1. Non-`2689` AD102 raw dump (RTX 4090 / 4090 D / RTX 6000 Ada / L40 / L40S) to separate the
   543 constant unmapped non-zero BAR0 offsets and remaining Chain-2 bits (Issue #1).
2. Raw dump of a `GPC11`-cut die (`0x821218 = 1`) to empirically pin `GPC7_RECONFIG` at
   Chain-1 bit `396` (Issue #7).
3. Raw dump where `OPT_FBP_DISABLE != OPT_FBIO_DISABLE` to break the `74..79` vs `275..280`
   label tie (Issue #8).
4. Independent re-derivation of every table from raw dumps by third-party tools.
