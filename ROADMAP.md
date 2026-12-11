# Roadmap

Open problems are tracked as GitHub Issues. Milestones below are the intended path from
"map complete" to "unlock answer".

## v0.1 — initial map corpus (done)

- [x] Read-only collector, verifier, differential solver
- [x] Three masked AD102 datasets with PDI provenance
- [x] Fixed-row map validated across dies
- [x] Chain-1 floorsweep 100% (115/115, bit 378 = `TPC_GPC4_RECONFIG`)
- [x] Chain-2 cross-die attribution baseline (158/417 one-bits, 46 fields)
- [x] Per-die defect atlas and unlock ceilings

## v0.1.x — map exports (done in v0.2.0)

- [x] Register/bitfield name export, fixed-row map, per-card named fuses, FF/IFF records
- [x] Bit-level Chain-1/Chain-2 maps, Chain-23/33 table, lock-stack measured map
- [x] Glossary/field dictionary, errata page, prior-work attribution, contributors/citation

## v0.2 — finish the map

- [ ] One reference raw dump from a **4090 / 4090 D / RTX 6000 Ada / L40/L40S** (resolves the
      112 Chain-2 fields constant across current dies; anchors full-die floorsweep layout).
- [ ] 1–2 more 4070 Ti S AD102 raw dumps (resolves the 16 differing-but-ambiguous families).
- [ ] Classify the small-trim/internal residue (width ≤4 fields and bits outside width≥5 windows).
- [ ] Confirm whether Chains 23/33 are repair metadata; document as die-local.

## v0.3 — behavioural layer (needs hardware)

- [ ] Board/power ground truth for the ASUS PG139 SKU 0352 card: DRAM pad count, VRM/monitor,
      NVVDD/PEX_RST/I²C tap points.
- [ ] Ada DSOV glitch campaign: first success criterion is a stable `DSOV=0` + CRC-good hold.
- [ ] Post-glitch truth table: write OPT/CTRL/OVERRIDE/EXTEND classes, GPU-only FLR, read
      status; document the behavioural spec empirically.
- [ ] Reversible SW-IFF/FLR validation of a target mask set (zero fuses burned).
- [ ] Only then: burn-safety assessment for permanent override bits / FF-append rows, on a card
      that can be lost.

## v0.4+ — second stage (independent of SM unlock)

- [ ] 4090-class VBIOS/DEVID persistence feasibility.
- [ ] GDDR6X repopulation to 24 GB (board pads/straps/VBIOS memory config); evaluate 48 GB.
- [ ] Power/thermal limits for an unlocked-SM configuration.

## Non-goals / documented impossibilities

- 144 SM on `37c3` (10 defective TPCs) — impossible; ceiling 61–62 TPC.
- RTX 4090-equivalent (64 TPC) on `37c3` without enabling 2 of its defective TPCs.
- Public distribution of KFUSE/HDCP key material, or destructive step-by-step burn recipes.
