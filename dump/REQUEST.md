# Request: AD102 raw fuse dumps (read-only, KFUSE-omitted)

We're finishing the AD102 fuse map and need raw 1024-row dumps from more AD102 dies.

The collector is read-only and **never reads KFUSE rows 0x340–0x3FF** (per-device HDCP key
material). It captures the BAR0 window first (controller residue zeroed), reads only rows
0x000–0x33F, and writes the rest as zeros. It omits hostname, `/proc/cmdline`, `lspci`, module
lists and VBIOS images.

```bash
tar xzf ad102_rowdump_kit.tar.gz
sudo ./ad102_rowdump_kit/run.sh
```

Send the printed `ad102_<pdi>_bundle.tar.gz` and/or open a PR adding
`data/cards/<PDI>/` to <https://github.com/binulahi/ad102-fuse-map> (see `CONTRIBUTING.md`).

Highest value: any RTX 4090 / 4090 D / RTX 6000 Ada / L40 / L40S raw dump.
Second: any additional RTX 4070 Ti Super AD102 die (especially one with `GPC7_RECONFIG` or
`FBP_DISABLE != FBIO_DISABLE`).
