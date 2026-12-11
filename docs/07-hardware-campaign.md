# 07 — Hardware campaign (methodology and status only)

This page deliberately contains **no step-by-step destructive procedure**. It records goals,
prerequisites, risk and success criteria so the community can compare notes safely.

## Goal

Determine whether the fuse-latched software-override gate on AD102 can be faulted at
power-on into a stable state where the OPT/floorsweep override path is usable — and, only if
that is reversible-validated, whether a permanent unlock is possible.

## Prerequisites (none complete yet)

- Board/power ground truth for the target card: DRAM pad population, VRM/monitor ICs, NVVDD,
  PEX_RST, I²C/SMBus and fuse-rail access points, thermal/power margins.
- A sacrificial card (not a daily driver). A harvested die is a poor target; a clean die is
  preferred for maximum SM count.
- Instrumentation that can log the fuse/lock state every attempt (DSOV, fuse CRC, EFP,
  FUSECTRL, PLMs, GFW boot progress, PCIe link state) and recover the host reliably.
- An explicit abort/recovery plan (power-cycle, PCI rescan, PERST).

## Oracles

- **Goldilocks criterion:** DSOV=0, fuse CRC good, fuse-programming armed, controller idle.
- **Reversible validation:** in the hold, write/read the OPT/CTRL/OVERRIDE classes, perform a
  GPU-only FLR, and verify the resulting status/SM count, with zero fuses burned. Failure must
  restore the stock state on the next cold boot.
- **Permanent step (last):** only after reversible validation, on a card that can be lost,
  with an auditable pre/post fuse dump and a burn plan that preserves calibration/repair data.

## Known risks

Irreversible fuse changes, boot/wedge states, board damage from fault injection, host downtime.
Any real attempt should be logged publicly so negative results are useful.

## Status

Not started publicly. No AD102 glitch parameters are validated; GA100 numbers do not transfer.
