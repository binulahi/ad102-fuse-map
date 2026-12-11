#!/usr/bin/env python3
"""Regenerate field_table.json from a local AD102 reference header.

The repository ships a committed derived `field_table.json`; this script exists for
transparency/reproducibility only. It requires a local reference `dev_fuse.h` and does not
redistribute any vendor source text.

Usage: python3 tools/gen_field_table.py /path/to/ada/ad102/dev_fuse.h
"""
import json
import re
import sys
from pathlib import Path

HEADER = Path(sys.argv[1])
OUT = Path(__file__).resolve().parent / "field_table.json"


def main():
    text = HEADER.read_text(errors="ignore")
    regs = {}
    for m in re.finditer(r"^#define\s+(NV_FUSE_\w+)\s+(0x[0-9a-fA-F]+)\s*/\*\s*([R-][W-][^\s*]{2,3})\s*\*/", text, re.M):
        nm, addr = m.group(1), int(m.group(2), 16)
        if "__" not in nm and addr >= 0x820000:
            regs.setdefault(nm, {"addr": addr})
    field_w = {}
    for m in re.finditer(r"^#define\s+(NV_FUSE_\w+)_DATA\s+(\d+):(\d+)", text, re.M):
        field_w[m.group(1)] = int(m.group(2)) - int(m.group(3)) + 1
    for nm in list(regs):
        if nm in field_w:
            regs[nm]["width"] = field_w[nm]

    def collect(kind):
        pat = re.compile(
            rf"^#define\s+(NV_FUSE_\w+)__{kind}_ALIAS_(\d+)\s+(0x[0-9a-fA-F]+)\s*\n"
            rf"#define\s+\1__{kind}_ALIAS_\2_DATA\s+(\d+):(\d+)\s*\n"
            rf"#define\s+\1__{kind}_ALIAS_\2_WIDTH\s+(\d+)", re.M)
        out = {}
        for m in pat.finditer(text):
            out.setdefault(m.group(1), {})[int(m.group(2))] = [
                int(m.group(3), 16), int(m.group(4)), int(m.group(5)), int(m.group(6))]
        return out

    pri, red = collect("PRI"), collect("RED")
    alias_w = {m.group(1): int(m.group(2)) for m in
               re.finditer(r"^#define\s+(NV_FUSE_\w+)__WIDTH\s+(\d+)", text, re.M)}
    fixed = [{"name": nm, "addr": regs.get(nm, {}).get("addr"),
              "width": alias_w.get(nm), "pri": pri[nm], "red": red.get(nm, {})}
             for nm in sorted(pri)]
    fuseless = [{"name": nm, "addr": r["addr"], "width": r["width"]}
                for nm, r in sorted(regs.items())
                if nm.startswith("NV_FUSE_OPT_") and nm not in pri and "width" in r]
    # every register data field (status/control/plm/opt/...), not just fixed rows:
    register_fields = []
    for m in re.finditer(r"^#define\s+(NV_FUSE_\w+)_DATA\s+(\d+):(\d+)", text, re.M):
        field, hi, lo = m.group(1), int(m.group(2)), int(m.group(3))
        if field in pri:
            continue
        r = regs.get(field)
        if not r:
            continue
        if r["addr"] < 0x820000:
            continue
        register_fields.append({"field": field, "register": field,
                                "addr": r["addr"], "hi": hi, "lo": lo,
                                "width": hi - lo + 1})
    old = json.loads(OUT.read_text())
    old.update({"registers": regs, "fixed_fields": fixed, "fuseless_fields": fuseless,
                "register_fields": register_fields})
    OUT.write_text(json.dumps(old, separators=(",", ":")) + "\n")
    print(f"regenerated {OUT}: {len(fixed)} fixed, {len(fuseless)} fuseless fields")


if __name__ == "__main__":
    main()
