# Security & data policy

## KFUSE keys are never published

Rows `0x340–0x3FF` of the raw fuse macro are the **KFUSE** block — on AD102 this is the
per-device **HDCP key set** (4 header words + 188 × 32-bit key words, matching NVIDIA's
`GetKFuseStatus` reader). These are licensed, irrevocable content-protection secrets; they are
not needed for the fuse map. All published row files zero those 192 rows. The BAR0 window
contains only KFUSE *controller status* registers, no key words.

If you believe key material has been exposed in this repo, open a private security advisory or
contact the maintainer immediately.

## Scope of the project

- Read-only research: documented fuse-controller `CMD_READ` and BAR0 reads.
- No fuse programming, no glitching step-by-step, no flashing recipes, no bypass tooling.
- Hardware campaign docs describe methodology, prerequisites, oracles and risks only.

## Repo hygiene

- No tokens, keys, credentials, serial numbers or personal data in commits.
- Do not commit VBIOS ROM images, firmware blobs or leaked vendor source.
- CI never has write access to data; the scheduled rebuild job only regenerates derived files.

## Reporting

Open a private GitHub security advisory for sensitive reports; ordinary map corrections can be
normal issues/PRs.
