#!/usr/bin/env python3
"""repo_guard.py — CI hygiene checks for public data.

Fails if the repo contains:
  * VBIOS/ROM/firmware binaries or other non-source blobs
  * private keys / GitHub tokens / obvious credentials
  * row files with non-zero KFUSE rows (0x340..0x3FF)
  * card datasets missing required files
  * oversized files (>8 MiB)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "__pycache__"}
BAD_EXT = {".rom", ".bin", ".img", ".fw", ".exe", ".dll", ".so", ".ko", ".zip", ".7z"}
BAD_PATTERNS = [
    re.compile(rb"BEGIN (RSA |OPENSSH |EC |PGP )?PRIVATE KEY"),
    re.compile(rb"\bghp_[A-Za-z0-9]{20,}"),
    re.compile(rb"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(rb"\bgho_[A-Za-z0-9]{20,}"),
    re.compile(rb"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(rb"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
]
ROW_RE = re.compile(r"^R (\d+) ([0-9A-Fa-f]{8})$")


def fail(errors, msg):
    errors.append(msg)


def check_rows(path, errors):
    rows = {}
    for ln in path.read_text(errors="ignore").splitlines():
        m = ROW_RE.match(ln.strip())
        if m:
            rows[int(m.group(1))] = int(m.group(2), 16)
    if len(rows) != 1024:
        fail(errors, f"{path}: {len(rows)}/1024 rows")
        return
    nz = sum(1 for r in range(0x340, 0x400) if rows.get(r))
    if nz:
        fail(errors, f"{path}: {nz} non-zero KFUSE rows (must be masked)")
    if "BEGIN rows=1024" not in path.read_text(errors="ignore"):
        fail(errors, f"{path}: missing BEGIN header")


def main():
    errors = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or any(part in SKIP_DIRS for part in p.parts):
            continue
        rel = p.relative_to(ROOT)
        if p.suffix.lower() in BAD_EXT:
            fail(errors, f"{rel}: forbidden binary/blob extension")
            continue
        if p.stat().st_size > 8 * 1024 * 1024:
            fail(errors, f"{rel}: file larger than 8 MiB")
        head = p.read_bytes()[:262144]
        for pat in BAD_PATTERNS:
            if pat.search(head):
                fail(errors, f"{rel}: looks like key/token material")
        if p.name.endswith("_rows.txt"):
            check_rows(p, errors)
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
