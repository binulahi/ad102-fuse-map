# 06 — Open behavioural questions (RTL gating)

These cannot be answered by more dumps; they need measurement on hardware. The project's
"RTL gating" question is really two questions:

## A. Write-path gating

Given a write to a fuse/control register, is it honoured? Inputs include:

- block privilege-level masks (PLMs),
- `EN_SW_OVERRIDE`, `DISABLE_SW_OVERRIDE` (DSOV), secure-burn bits,
- `ENABLE_FUSE_PROGRAM`, production mode, privilege decode traps.

Measured on AD102: DSOV=1, PLMs firmware-only from UEFI POST, no RIR; host and firmware writes
to the OPT shadow were dropped; `RECONFIG_OVERRIDE` accepted writes under DSOV=1. **The exact
precedence when several gates are simultaneously satisfied is unknown.**

## B. Data-path composition

How latched fuse values, `CTRL_OPT_*`, `RECONFIG_OVERRIDE_*`, `DISABLE_EXTEND_*`, and
`*_DEFECTIVE`/`_DISABLE_CP` mirrors combine into `STATUS_OPT_*`. A formula
`DISABLE | DISABLE_CP | CTRL | (RECONFIG & ~OVERRIDE)` is community/GA100-derived and only
partially corroborated on AD102 (the RECONFIG term was observed).

## What would settle it

A **post-glitch truth table** on a sacrificial card:

1. Achieve a stable hold with DSOV=0 and good fuse CRC/EFP state.
2. In that hold, write one probe value per register class (OPT mask, CTRL, OVERRIDE, EXTEND),
   read back PLMs/status, then GPU-only FLR.
3. Record effective SM/L2/ROP counts and driver-visible state.
4. Document as an empirical behavioural specification (E0/E1 evidence), with success/failure
   oracles defined in advance.

Until then, RTL claims stay tagged E3/E4 and are not used for unlock decisions.
