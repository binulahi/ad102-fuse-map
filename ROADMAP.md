# Roadmap

This repository maintains a **strict clean-room, read-only hardware map** of the NVIDIA AD102
fuse subsystem. Open mapping and data-collection tasks are tracked as GitHub Issues.

## Completed milestones

### v0.1 – v0.2 — Initial corpus & exports (superseded)
- Read-only Linux collector (`ad102_collect.py`), verifier, and multi-die differential solver.
- Initial 3 masked RTX 4070 Ti SUPER AD102 datasets (`37c3`, `df9c`, `1f74`).
- GitHub Actions CI + GitHub Pages static site.

### v0.3.0 — Privacy & Chain-1/IFF corrections
- Capped `CMD_READ` at `row < 0x340`, captured BAR0 before row reads, zeroed controller
  residue (`0x820004/0x820008/0x82000C`), stripped host metadata, and rewrote history.
- Fixed Chain-1 cutoff (`TPC_GPC0..11_RECONFIG` at bits `354..425`, `GPC8 = 402`,
  `FS_DUMMY_DISABLE = 426`; `14/14` fields matching live).
- Corrected on-die IFF (`0x2E3..0x33F`) to platform-common boot program.
- Merged 4th raw die: GALAX `9f65b6b1fb85f446` (PR #11).

### v0.4.0 — Strict clean-room & read-only refactor (current)
- Replaced bulk vendor-derived coordinate tables with `tools/empirical_schema.py` (`280`
  hardware-validated registers) and enforced clean-room checks in `tools/repo_guard.py`.
- Fixed inverted PLM bit decoding in `docs/08-lock-stack-map.md` and added decoded PLM output
  to `map/security_registers.csv`.
- Fixed dual-GPU `nvidia_smi_line(bdf)` bug in `ad102_collect.py`, rebuilt
  `dump/ad102_rowdump_kit.tar.gz`, corrected `1f74` VBIOS (`95.02.6C.00.3E`) and `df9c` board
  metadata (`GALAX 0x1b4c:0x18d4`).
- Fixed `chain1.html` reference-die rendering bug and removed speculative unlock/glitch docs
  and out-of-scope unlock issues.

## Next milestones (pure read-only fuse map)

### v0.5 — Non-`2689` AD102 reference & Chain-1 ties
- [ ] **Issue #1:** Collect at least one raw dump from a non-`2689` AD102 SKU (**RTX 4090 /
      4090 D / RTX 6000 Ada / L40 / L40S**) to separate the `543` constant unmapped non-zero
      BAR0 offsets and resolve the remaining SKU-constant Chain-2 block.
- [ ] **Issue #7:** Collect a raw dump of a `GPC11`-cut die (`0x821218 = 1`) to empirically
      pin `OPT_TPC_GPC7_RECONFIG` at Chain-1 bit `396`.
- [ ] **Issue #8:** Collect a die where `OPT_FBP_DISABLE != OPT_FBIO_DISABLE` to break the
      Chain-1 `74..79` vs `275..280` label tie.

### v0.6 — Chain-2 completeness & auxiliary chains
- [ ] **Issue #2:** Additional RTX 4070 Ti SUPER AD102 raw dumps to resolve the remaining
      differing-but-ambiguous Chain-2 registers (`15` anchored fields + `80` varying unmapped
      BAR0 offsets).
- [ ] **Issue #3:** Classify the remaining unattributed Chain-2 one-bits (`252/417` on `37c3`).
- [ ] **Issue #4:** Identify auxiliary Chains 23 and 33 across a larger multi-die corpus.
- [ ] **Issue #6:** Document Burst-1 vs Burst-2 memory floorsweep chronology across more dies.
- [ ] **Issue #5:** Maintain clean board/SKU/VBIOS reference metadata alongside raw dumps.

## Explicit non-goals (out of scope)

- Fuse burning, voltage glitching, hardware bypass procedures, or firmware/VBIOS modification.
- Redistributing vendor headers, bulk leaked coordinate tables, VBIOS binaries, or KFUSE/HDCP
  key material.
