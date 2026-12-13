# Security & data policy

## KFUSE keys are never published

Rows `0x340..0x3FF` of the AD102 fuse macro are the **KFUSE** block (per-device HDCP key
material). These are per-device secrets and are not needed for the fuse map.

- `tools/ad102_collect.py` and `tools/ad102_rowdump_kmod.c` cap `CMD_READ` at `row < 0x340`
  and emit synthetic zeros for `0x340..0x3FF`.
- The BAR0 `NV_FUSE` shadow window is captured **before** any fuse-controller command, and
  controller residue registers (`0x820004`, `0x820008`, `0x82000C`) are zeroed.
- `tools/repo_guard.py` and `tools/verify_card.py` enforce both rules in CI on every commit
  and PR.

## 2026-12-12 privacy correction

An external review (`champion0369`) caught that the pre-`v0.3.0` collector kit read KFUSE rows
`0x340..0x3FF` and recorded host metadata (`hostname`, `/proc/cmdline`, `lspci`), and that
`37c3`'s committed BAR0 window retained one KFUSE word in `NV_FUSE_FUSERDATA` (`0x820008`).

Fixes implemented:

- **v0.3.0:** Collector capped at `row < 0x340`, BAR0 captured first with controller residue
  zeroed, host metadata and default VBIOS capture removed, committed datasets sanitized,
  `repo_guard.py` updated, and git history rewritten to purge the affected files.
- **v0.4.0:** Fixed `ad102_collect.py`'s `nvidia_smi_line(bdf)` matching bug on multi-GPU
  hosts, zeroed `0x82000C` alongside `0x820004/0x820008`, rebuilt
  `dump/ad102_rowdump_kit.tar.gz`, and enforced strict clean-room guards in `repo_guard.py`.
- **Disposition:** One 32-bit KFUSE word of `37c3` was publicly exposed prior to `v0.3.0`
  (the remaining 187 key words were never published). Treat that card's KFUSE material as
  potentially compromised; normal GPU operation is unaffected.

## Scope & clean-room policy

- **Strictly read-only hardware mapping:** Only documented BAR0 reads and fuse-controller
  `CMD_READ` (`row < 0x340`) are used.
- **No offensive or destructive procedures:** No fuse programming, glitching recipes, firmware
  flashing, or bypass tooling.
- **Strict clean-room repository:** No vendor headers, no bulk vendor-derived coordinate
  tables, no VBIOS ROM binaries, no firmware blobs, and no personal/host metadata or tokens.

## Reporting

Open a private GitHub security advisory for sensitive reports (such as suspected key material
or privacy leaks). Ordinary map or metadata corrections can be normal issues or pull requests.
