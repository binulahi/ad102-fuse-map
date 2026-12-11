# Request: AD102 raw fuse dumps

We're finishing the AD102 fuse map. We already have complete BAR0 fuse-window dumps for many
cards, but **raw 1024-row eFuse dumps for only three dies** — that's the remaining blocker for
Chain-2 attribution and defect/ceiling comparisons.

If you have any AD102 card (RTX 4070 Ti SUPER `10de:2689`, RTX 4090 / 4090 D, RTX 6000 Ada,
L40 / L40S), please run the read-only collector (Linux + root for BAR0; Python 3 only):

```bash
tar xzf ad102_rowdump_kit.tar.gz
sudo ./ad102_rowdump_kit/run.sh
```

It issues only documented fuse-controller read commands and BAR0 reads: no fuse writes, no
`SENSE_CTRL`, no PLM/BAR changes, no driver changes, no flash. It auto-detects AD102 and refuses
other dies. When it prints `ad102_<pdi>_bundle.tar.gz`, open a PR adding it under
`data/cards/<PDI>/` (or send it to the maintainer). **KFUSE rows must stay masked** — the kit's
README and `CONTRIBUTING.md` explain.

Highest-value missing reference: a **4090 / 4090 D / RTX 6000 Ada** raw dump.
