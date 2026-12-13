#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""
ad102_collect.py — READ-ONLY NVIDIA AD102 fuse + metadata collector.

Purpose
    Collect the missing reference data for the AD102 fuse map from an
    RTX 4070 Ti Super (or 4090 / 4090 D / RTX 6000 Ada / L40 / L40S) card:
      * full NV_FUSE shadow window  0x820000..0x825FFC (6144 dwords), sanitized
      * raw eFuse rows 0x000..0x33F (read); 0x340..0x3FF are KFUSE and are NOT read:
        they are written as synthetic zeros, so no HDCP key material is ever captured
      * decoded summary

    Privacy: the shadow window is captured before any fuse-controller read and the
    controller residue registers (0x820004/0x820008/0x82000C) are zeroed; meta.txt
    contains no hostname, kernel command line, lspci or module list; no VBIOS image
    is captured by default.

Safety
    * The ONLY device writes are to the fuse controller's command/address
      registers (FUSECTRL 0x820000, FUSEADDR 0x820004) to issue the documented
      CMD_READ=1 operation. No CMD_WRITE, no SENSE_CTRL, no DEBUGCTRL, no PLM,
      no BAR0 config, no driver changes, no VBIOS flash.
    * Nothing is programmed: OTP/e-fuses cannot be changed by a read.
    * A power cycle restores any transient controller state.
    * Requires root (for BAR0 sysfs mmap). Linux only.

Usage
    sudo python3 ad102_collect.py                 # auto-detect AD102, full run
    sudo python3 ad102_collect.py --probe         # identity + key regs only
    sudo python3 ad102_collect.py --bdf 0000:06:00.0
    sudo python3 ad102_collect.py --out /home/user/ad102-collect
    sudo python3 ad102_collect.py --vbios         # also read VBIOS ROM (off by default)

Output (in --out dir, default ./ad102-collect-<timestamp>)
    ad102_<pdi>_shadow.json   6144-dword BAR0 NV_FUSE dump (map-tool schema)
    ad102_<pdi>_rows.txt      rows 0..1023; 0x340..0x3FF padded with zeros (KFUSE masked)
    meta.txt                  card/driver metadata only (no hostname/cmdline/lspci)
    summary.txt               decoded key fields (safe to paste)
    MANIFEST.sha256           checksums
    ad102_<pdi>_bundle.tar.gz everything above, in one file to share
"""

import argparse
import base64
import glob
import hashlib
import json
import mmap
import os
import platform
import re
import struct
import subprocess
import sys
import tarfile
import time
from pathlib import Path

BAR0_LEN = 0x1000000
FUSECTRL = 0x00820000
FUSEADDR = 0x00820004
FUSERDATA = 0x00820008
CMD_IDLE = 0x0
CMD_READ = 0x1
STATE_MASK = 0x1F << 16
STATE_IDLE = 0x4 << 16
SHADOW_LO, SHADOW_HI = 0x820000, 0x826000

# AD102 die id in PMC_BOOT_0 (upper 16 bits)
AD102_PMC_ID = 0x1920

TAG = "[ad102-collect]"


def log(msg):
    print(f"{TAG} {msg}", flush=True)


def die(msg):
    print(f"{TAG} ERROR: {msg}", file=sys.stderr, flush=True)
    sys.exit(1)


def read_text(path, default=""):
    try:
        return Path(path).read_text(errors="ignore").strip()
    except OSError:
        return default


def read_hex(path):
    txt = read_text(path)
    try:
        return int(txt, 16)
    except ValueError:
        return None


class Bar0:
    """mmap of a PCI BAR0 resource file (read/write mapping; only fuse READ cmds used)."""

    def __init__(self, devdir):
        self.devdir = Path(devdir)
        self.res = self.devdir / "resource0"
        if not self.res.exists():
            die(f"{self.res} missing")
        self.size = self.res.stat().st_size
        if self.size < SHADOW_HI:
            die(f"BAR0 resource too small ({self.size:#x}); expected >= {SHADOW_HI:#x}")
        self.fd = None
        for flags in (os.O_RDWR | getattr(os, "O_SYNC", 0), os.O_RDWR):
            try:
                self.fd = os.open(str(self.res), flags)
                break
            except OSError as e:
                last = e
        if self.fd is None:
            die(f"cannot open {self.res} read/write as uid {os.geteuid()}: {last}\n"
                f"      Run with sudo. If it still fails, use the kernel-module fallback\n"
                f"      (ad102_rowdump_kmod.c) described in README.md.")
        try:
            self.mm = mmap.mmap(self.fd, min(self.size, BAR0_LEN),
                                mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE)
        except (OSError, ValueError) as e:
            os.close(self.fd)
            die(f"cannot mmap {self.res}: {e}")

    def rd32(self, off):
        return struct.unpack_from("<I", self.mm, off)[0]

    def wr32(self, off, val):
        struct.pack_into("<I", self.mm, off, val & 0xFFFFFFFF)

    def fuse_read(self, row, tries=200000):
        self.wr32(FUSECTRL, CMD_IDLE)
        self.wr32(FUSEADDR, row & 0x3FF)
        self.wr32(FUSECTRL, CMD_READ)
        for _ in range(tries):
            if (self.rd32(FUSECTRL) & STATE_MASK) == STATE_IDLE:
                return self.rd32(FUSERDATA)
        raise RuntimeError(f"fuse controller timeout at row {row}")

    def close(self):
        try:
            self.wr32(FUSECTRL, CMD_IDLE)  # leave controller idle
        except Exception:
            pass
        try:
            self.mm.close()
        except Exception:
            pass
        try:
            os.close(self.fd)
        except Exception:
            pass


def probe_pmc(devdir):
    """Read PMC_BOOT_0 (offset 0) read-only to confirm AD102."""
    p = Path(devdir) / "resource0"
    try:
        fd = os.open(str(p), os.O_RDONLY)
        try:
            mm = mmap.mmap(fd, 0x1000, mmap.MAP_SHARED, mmap.PROT_READ)
            try:
                return struct.unpack_from("<I", mm, 0)[0]
            finally:
                mm.close()
        finally:
            os.close(fd)
    except OSError as e:
        die(f"cannot read {p}: {e} (run as root)")
    return None


def sysfs_pci(devdir):
    """Build pci dict from sysfs."""
    d = Path(devdir)
    vendor = read_hex(d / "vendor") or 0
    device = read_hex(d / "device") or 0
    sub_v = read_hex(d / "subsystem_vendor") or 0
    sub_d = read_hex(d / "subsystem_device") or 0
    rev = read_hex(d / "revision") or 0
    return {
        "vendor": f"0x{vendor:04x}",
        "device": f"0x{device:04x}",
        "subsystem_vendor": f"0x{sub_v:04x}",
        "subsystem_device": f"0x{sub_d:04x}",
        "revision": f"0x{rev:02x}",
    }


def nvidia_smi_line(bdf=None):
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,vbios_version,pci.bus_id",
             "--format=csv,noheader"],
            capture_output=True, text=True, timeout=10)
        lines = [ln.strip() for ln in out.stdout.splitlines() if ln.strip()]
        if not lines:
            return ""
        if bdf:
            norm = bdf.lower()
            tail = norm.split(":", 1)[1] if ":" in norm else norm
            for ln in lines:
                parts = [p.strip() for p in ln.split(",")]
                bus = parts[-1].lower() if parts else ""
                if bus.endswith(norm) or bus.endswith(":" + tail):
                    return ln
            return ""
        return lines[0]
    except (OSError, subprocess.SubprocessError):
        return ""


def run_cmd(argv, timeout=10):
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return (r.stdout or "") + (r.stderr or "")
    except (OSError, subprocess.SubprocessError):
        return ""


def decode_summary(shadow, rows, pci, pmc, smi):
    def reg(name, addr):
        v = shadow.get(f"0x{addr:08X}")
        return f"{name}={v}" if v else f"{name}=0x0"

    gpc = reg("OPT_GPC_DISABLE", 0x820350)
    fbp = reg("OPT_FBP_DISABLE", 0x820364)
    sku = reg("OPT_SKU_ID", 0x821060)
    ffv = reg("OPT_FUSE_FILE_VERSION", 0x82105C)
    deva = reg("OPT_PCIE_DEVIDA", 0x8204D8)
    devb = reg("OPT_PCIE_DEVIDB", 0x82056C)
    pdi = ""
    if "0x00820344" in shadow and "0x00820348" in shadow:
        pdi = f"{int(shadow['0x00820348'],16):08x}{int(shadow['0x00820344'],16):08x}"
    row0 = rows.get(0)
    row1 = rows.get(1)
    bits = ""
    if row0 is not None:
        bits = (f"raw_row0=0x{row0:08X} raw_row1=0x{row1:08X} "
                f"DISABLE_SW_OVERRIDE(row0 bit2)={(row0 >> 2) & 1} "
                f"DEBUG_FEATURE_SW_OVR_EN(row0 bit3)={(row0 >> 3) & 1} "
                f"DEBUG_SW_OVR_EN(row0 bit25)={(row0 >> 25) & 1} "
                f"FUSE_RESENSE_DISABLE(row0 bit26)={(row0 >> 26) & 1} "
                f"PRODUCTION_MODE(row0 bit29)={(row0 >> 29) & 1}")
    lines = [
        "AD102 reference dump — decoded summary",
        f"pmc_boot_0=0x{pmc:08X} (AD102 expected 0x1920xxxx)",
        f"pci={json.dumps(pci)}",
        f"pdi={pdi or 'unknown'}",
        f"nvidia_smi={smi or 'unavailable'}",
        f"fuse_shadow_nonzero={sum(1 for v in shadow.values() if v != '0x00000000')}",
        f"raw_rows_captured={len(rows)}",
        gpc, fbp, sku, ffv, deva, devb,
        bits,
        "",
        "This dump is read-only: no fuse was programmed, no firmware/driver changed.",
    ]
    return "\n".join(lines) + "\n"


def dump_vbios(devdir):
    rom = Path(devdir) / "rom"
    if not rom.exists():
        return None, "rom file missing"
    try:
        with open(rom, "wb") as f:
            f.write(b"1")
        time.sleep(0.2)
        with open(rom, "rb") as f:
            blob = f.read()
        return blob, None
    except OSError as e:
        return None, str(e)
    finally:
        try:
            with open(rom, "wb") as f:
                f.write(b"0")
        except OSError:
            pass


def main():
    ap = argparse.ArgumentParser(description="Read-only AD102 fuse + metadata collector")
    ap.add_argument("--bdf", help="PCI BDF, e.g. 0000:06:00.0 (default: auto-detect AD102)")
    ap.add_argument("--out", help="output directory (default: ./ad102-collect-<time>)")
    ap.add_argument("--probe", action="store_true", help="identity/key registers only; no row dump")
    ap.add_argument("--vbios", action="store_true",
                    help="also read VBIOS ROM (off by default; do not share ROM images)")
    ap.add_argument("--no-tar", action="store_true", help="do not create the bundle .tar.gz")
    args = ap.parse_args()

    if os.uname().sysname != "Linux":
        die("Linux only")
    if os.geteuid() != 0:
        die("must run as root (sudo python3 ad102_collect.py)")

    # ---- find the AD102 card -------------------------------------------------
    if args.bdf and not args.bdf.startswith("/"):
        args.bdf = "/sys/bus/pci/devices/" + args.bdf
    candidates = [args.bdf] if args.bdf else sorted(glob.glob("/sys/bus/pci/devices/*"))
    chosen, pmc = None, None
    for dev in candidates:
        devdir = Path(dev)
        if not args.bdf:
            vendor = read_hex(devdir / "vendor")
            cls = read_text(devdir / "class")
            if vendor != 0x10DE or not cls.startswith("0x03"):
                continue
        p = probe_pmc(devdir)
        if p is None:
            continue
        log(f"candidate {devdir.name}: PMC_BOOT_0=0x{p:08X}")
        if (p >> 16) == AD102_PMC_ID:
            chosen, pmc = devdir, p
            break
    if chosen is None:
        die("no AD102 GPU found (PMC_BOOT_0 upper 16 bits must be 0x1920).\n"
            "      If the card is present but reads 0xBADF, the GPU is wedged or the\n"
            "      driver owns it; reboot and retry, or pass --bdf explicitly.")

    log(f"using {chosen} (AD102)")
    pci = sysfs_pci(chosen)
    smi = nvidia_smi_line(chosen.name)

    # ---- probe mode ----------------------------------------------------------
    if args.probe:
        bar = Bar0(chosen)
        try:
            key = {f"0x{a:06X}": f"0x{bar.rd32(a):08X}" for a in (
                0x820040, 0x820084, 0x820078, 0x8200D0, 0x8200D8, 0x8200DC,
                0x8200F4, 0x820350, 0x820364, 0x821060, 0x82105C, 0x820344, 0x820348)}
            print(json.dumps({"bdf": chosen.name, "pmc_boot_0": f"0x{pmc:08X}",
                              "pci": pci, "nvidia_smi": smi, "regs": key}, indent=2))
        finally:
            bar.close()
        log("probe only: no rows read, no bundle written")
        return

    # ---- output dir ----------------------------------------------------------
    out = Path(args.out) if args.out else Path(f"ad102-collect-{time.strftime('%Y%m%d-%H%M%S')}")
    out.mkdir(parents=True, exist_ok=True)
    bar = Bar0(chosen)
    pdi = None
    rows = {}
    try:
        # ---- shadow window 0x820000..0x825FFC --------------------------------
        log("reading NV_FUSE shadow window 0x820000..0x825FFC (6144 dwords)...")
        window = [bar.rd32(off) for off in range(SHADOW_LO, SHADOW_HI, 4)]
        # Sanitize controller residue: FUSEADDR/FUSERDATA/FUSEWDATA may still hold the last
        # row read by firmware (KFUSE key material). They are not fuse values; zero them.
        for _a in (FUSEADDR, FUSERDATA, 0x0082000C):
            window[(_a - SHADOW_LO) // 4] = 0
        badf = zero = 0
        readable = {}
        readable_all = {}
        for i, v in enumerate(window):
            off = SHADOW_LO + i * 4
            if (v >> 16) == 0xBADF:
                badf += 1
                continue
            readable_all[f"0x{off:08X}"] = f"0x{v:08X}"
            if v == 0:
                zero += 1
            else:
                readable[f"0x{off:08X}"] = f"0x{v:08X}"
        window_b64 = base64.b64encode(
            struct.pack("<%dI" % len(window), *window)).decode()
        pdi0 = int(readable.get("0x00820344", "0x0"), 16)
        pdi1 = int(readable.get("0x00820348", "0x0"), 16)
        pdi = f"{pdi1:08x}{pdi0:08x}"
        shadow = {
            "bdf": chosen.name,
            "pci": pci,
            "nvidia_smi": smi,
            "PMC_BOOT_0": f"0x{pmc:08X}",
            "pdi": pdi,
            "topology": {
                "GPC": bar.rd32(0x022430),
                "TPC_PER_GPC": bar.rd32(0x022434),
                "FBP": bar.rd32(0x022438),
                "FBPA": bar.rd32(0x02243C),
                "LTC": bar.rd32(0x022454),
            },
            "counts": {"readable_nonzero": len(readable), "zero": zero, "badf": badf},
            # compatible schema: nonzero-only shadow (same as the ad102-fuse-map tools)
            "readable": readable,
            # every non-BADF word incl. zeros (enables exact zero cross-checks)
            "readable_all": readable_all,
            # full window including 0xBADF words: removes zero-vs-blocked ambiguity
            "window_b64": window_b64,
            "window_encoding": "le32, 6144 dwords, offsets 0x820000..0x825FFC",
        }
        shadow_path = out / f"ad102_{pdi}_shadow.json"
        shadow_path.write_text(json.dumps(shadow, indent=1) + "\n")
        log(f"wrote {shadow_path.name} ({len(readable)} nonzero, {zero} zero, {badf} BADF)")

        # ---- raw 1024 rows ---------------------------------------------------
        log("reading raw fuse rows 0..1023 via fuse controller CMD_READ (read-only)...")
        lines = ["BEGIN rows=1024"]
        # Never issue CMD_READ for KFUSE rows 0x340..0x3FF: those are per-device
        # HDCP key words. Read only 0x000..0x33F and pad the rest with zeros.
        for row in range(0x340):
            val = bar.fuse_read(row)
            rows[row] = val
            lines.append(f"R {row} {val:08X}")
            if row % 256 == 0:
                log(f"  row {row:4d}: 0x{val:08X}")
        for row in range(0x340, 1024):
            rows[row] = 0
            lines.append(f"R {row} 00000000")
        lines.append("# KFUSE rows 0x340..0x3FF are synthetic zeros (not read, not captured)")
        nonzero = sum(1 for v in rows.values() if v)
        lines.append(f"END nonzero={nonzero}")
        rows_path = out / f"ad102_{pdi}_rows.txt"
        rows_path.write_text("\n".join(lines) + "\n")
        log(f"wrote {rows_path.name} (nonzero rows: {nonzero})")

        # ---- re-read spot check ---------------------------------------------
        check_rows = (0, 1, 2, 3, 7, 63, 127, 255, 511, 512, 700, 800, 0x33E, 0x33F)
        log(f"stability check: re-reading {len(check_rows)} rows...")
        bad = []
        for row in check_rows:
            v = bar.fuse_read(row)
            if v != rows.get(row):
                bad.append((row, rows.get(row), v))
        if bad:
            log(f"WARNING: re-read mismatch: {bad}")
        else:
            log(f"stability check OK ({len(check_rows)}/{len(check_rows)} identical)")
        if rows.get(0) != rows.get(1):
            log("WARNING: row0 != row1 (redundant pair) — dump may be unstable")
    finally:
        bar.close()

    # ---- VBIOS ---------------------------------------------------------------
    rom_note = "skipped (default)"
    if args.vbios:
        blob, err = dump_vbios(chosen)
        if blob and len(blob) > 0x100:
            (out / f"ad102_{pdi}_vbios.rom").write_bytes(blob)
            rom_note = f"captured {len(blob)} bytes"
        else:
            rom_note = f"not captured ({err or 'empty'})"
        log(f"VBIOS: {rom_note}")

    # ---- meta ----------------------------------------------------------------
    meta = [
        f"date_utc={time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
        f"uname={platform.platform()}",
        f"bdf={chosen.name}",
        f"pci={json.dumps(pci)}",
        f"pmc_boot_0=0x{pmc:08X}",
        f"pdi={pdi}",
        f"nvidia_smi={smi or 'unavailable'}",
        f"nvidia_version={read_text('/proc/driver/nvidia/version')}",
        f"nvidia_module_version={read_text('/sys/module/nvidia/version')}",
        f"vbios_read={rom_note}",
        "kfuse=rows 0x340..0x3FF never read; padded with zeros",
        "privacy=no hostname, /proc/cmdline, lspci or VBIOS image",
        "",
        "NOTE: read-only collection. No fuse write, no flash, no driver change.",
    ]
    (out / "meta.txt").write_text("\n".join(meta) + "\n")
    (out / "summary.txt").write_text(decode_summary(readable, rows, pci, pmc, smi))

    # ---- manifest + bundle ---------------------------------------------------
    manifest = []
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name != "MANIFEST.sha256" and not p.name.endswith(".tar.gz"):
            manifest.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}")
    (out / "MANIFEST.sha256").write_text("\n".join(manifest) + "\n")

    bundle = out / f"ad102_{pdi or 'unknown'}_bundle.tar.gz"
    if not args.no_tar:
        with tarfile.open(bundle, "w:gz") as tf:
            for p in sorted(out.iterdir()):
                if p.is_file() and p.name != bundle.name:
                    tf.add(p, arcname=p.name)
        log(f"bundle written: {bundle} ({bundle.stat().st_size} bytes)")
    else:
        bundle = None

    print()
    print(open(out / "summary.txt").read())
    print(f"{TAG} DONE. Send the {bundle.name if bundle else out} file to the requester.")
    log("no fuse-write command was issued; controller left idle; card unchanged")


if __name__ == "__main__":
    main()
