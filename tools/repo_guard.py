#!/usr/bin/env python3
"""repo_guard.py — CI hygiene and clean-room checks for public data.

Fails if the repo contains:
  * VBIOS/ROM/firmware binaries or other non-source blobs
  * private keys / GitHub tokens / obvious credentials
  * legacy vendor-header-derived bulk tables or provenance markers
  * row files with non-zero KFUSE rows (0x340..0x3FF)
  * non-zero fuse-controller residue (0x820004/0x820008/0x82000C)
  * card datasets missing required files
  * oversized files (>8 MiB)
"""
import base64
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "__pycache__"}
BAD_EXT = {".rom", ".bin", ".img", ".fw", ".exe", ".dll", ".so", ".ko", ".zip", ".7z"}
FORBIDDEN_FILES = {
    "tools/field_table.json",
    "tools/gen_field_table.py",
    "map/register_map.csv",
    "map/register_fields.csv",
    "map/fixed_row_map.csv",
    "map/fixed_differences.csv",
    "site/data/register_map.json",
    "site/data/register_fields.json",
    "site/data/fixed_row_map.json",
}
BAD_PATTERNS = [
    re.compile(rb"BEGIN (RSA |OPENSSH |EC |PGP )?PRIVATE KEY"),
    re.compile(rb"\bghp_[A-Za-z0-9]{20,}"),
    re.compile(rb"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(rb"\bgho_[A-Za-z0-9]{20,}"),
    re.compile(rb"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(rb"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
]
CLEANROOM_FORBIDDEN = [
    re.compile(rb"nv_2022", re.IGNORECASE),
    re.compile(rb"nvidia_2022", re.IGNORECASE),
    re.compile(rb"__PRI_ALIAS"),
    re.compile(rb"__RED_ALIAS"),
]
ROW_RE = re.compile(r"^R (\d+) ([0-9A-Fa-f]{8})$")


def fail(errors, msg):
    errors.append(msg)


def check_controller_regs(path, errors):
    txt = path.read_text(errors="ignore")
    if path.name.endswith("_window_6144.txt"):
        vals = {}
        for ln in txt.splitlines():
            m = re.match(r"^(0x[0-9A-Fa-f]{6})\s+(0x[0-9A-Fa-f]{8})$", ln.strip())
            if m:
                vals[int(m.group(1), 16)] = int(m.group(2), 16)
        for a in (0x820004, 0x820008, 0x82000C):
            if vals.get(a):
                fail(errors, f"{path}: controller register 0x{a:06X} is non-zero")
    elif path.name.endswith("_fuses.csv"):
        for ln in txt.splitlines():
            if ln.startswith(("NV_FUSE_FUSEADDR,", "NV_FUSE_FUSERDATA,", "NV_FUSE_FUSEWDATA,")):
                parts = ln.split(",")
                if len(parts) > 2 and parts[2].lower() not in ("0x00000000", "0", ""):
                    fail(errors, f"{path}: leaked controller residue in fuses.csv")


def check_shadow(path, errors):
    doc = json.loads(path.read_text())
    for bad in ("hostname", "kernel_cmdline", "cmdline", "lspci"):
        if bad in doc:
            fail(errors, f"{path}: forbidden metadata key {bad!r}")
    if "window_b64" in doc:
        w = struct.unpack("<6144I", base64.b64decode(doc["window_b64"]))
        for a in (0x820004, 0x820008, 0x82000C):
            if w[(a - 0x820000) // 4]:
                fail(errors, f"{path}: controller residue 0x{a:06X} non-zero in window")


def check_rows(path, errors):
    txt = path.read_text(errors="ignore")
    rows = {}
    for ln in txt.splitlines():
        m = ROW_RE.match(ln.strip())
        if m:
            rows[int(m.group(1))] = int(m.group(2), 16)
    if len(rows) != 1024:
        fail(errors, f"{path}: {len(rows)}/1024 rows")
        return
    nz = sum(1 for r in range(0x340, 0x400) if rows.get(r))
    if nz:
        fail(errors, f"{path}: {nz} non-zero KFUSE rows (must be masked)")
    if "BEGIN rows=1024" not in txt:
        fail(errors, f"{path}: missing BEGIN header")


def main():
    errors = []
    self_rel = Path(__file__).resolve().relative_to(ROOT).as_posix()
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or any(part in SKIP_DIRS for part in p.parts):
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel in FORBIDDEN_FILES:
            fail(errors, f"{rel}: forbidden non-clean-room file")
        if p.suffix.lower() in BAD_EXT:
            fail(errors, f"{rel}: forbidden binary/blob extension")
            continue
        if p.stat().st_size > 8 * 1024 * 1024:
            fail(errors, f"{rel}: file larger than 8 MiB")
        head = p.read_bytes()[:262144]
        for pat in BAD_PATTERNS:
            if pat.search(head):
                fail(errors, f"{rel}: looks like key/token material")
        if rel != self_rel and not p.name.endswith(".tar.gz"):
            for pat in CLEANROOM_FORBIDDEN:
                if pat.search(head):
                    fail(errors, f"{rel}: forbidden clean-room provenance marker ({pat.pattern.decode()})")
        if p.name.endswith("_rows.txt"):
            check_rows(p, errors)
        if p.name.endswith("_window_6144.txt") or p.name.endswith("_fuses.csv"):
            check_controller_regs(p, errors)
        if p.name.endswith("_shadow.json"):
            check_shadow(p, errors)
    cards = ROOT / "data" / "cards"
    for d in sorted(x for x in cards.iterdir() if x.is_dir()):
        pdi = d.name
        for f in (f"ad102_{pdi}_rows.txt", f"ad102_{pdi}_shadow.json", "card.json", "README.md"):
            if not (d / f).is_file():
                fail(errors, f"{d}: missing {f}")
    if errors:
        print(f"repo_guard: FAIL ({len(errors)})")
        for e in errors:
            print("  !!", e)
        return 1
    print(f"repo_guard: OK ({len(list(ROOT.rglob('*')))} paths checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
