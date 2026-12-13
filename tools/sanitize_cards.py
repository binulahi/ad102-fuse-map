#!/usr/bin/env python3
"""sanitize_cards.py — remove controller residue from published BAR0 windows.

The fuse-controller registers are not fuse data:
  0x820004 FUSEADDR  — last row read by firmware
  0x820008 FUSERDATA — its data. On a card whose firmware read KFUSE row >=0x340,
                       this is KFUSE/HDCP key material.
  0x82000C FUSEWDATA — write data (unused here)

Zeroes those three words in every committed ``*_shadow.json`` (readable,
readable_all, window_b64) and ``*_window_6144.txt``. Also rejects
hostname/cmdline/lspci keys if present. Idempotent.
"""
import base64
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BAD = {0x820004, 0x820008, 0x82000C}


def main():
    changed = 0
    for d in sorted((ROOT / "data" / "cards").iterdir()):
        if not d.is_dir():
            continue
        pdi = d.name
        js = d / f"ad102_{pdi}_shadow.json"
        doc = json.loads(js.read_text())
        for k in ("hostname", "kernel_cmdline", "cmdline", "lspci"):
            if k in doc:
                raise SystemExit(f"{js}: forbidden metadata key {k!r}")
        words = list(struct.unpack("<6144I", base64.b64decode(doc["window_b64"])))
        for a in BAD:
            words[(a - 0x820000) // 4] = 0
        doc["window_b64"] = base64.b64encode(struct.pack("<6144I", *words)).decode()
        for key in ("readable", "readable_all"):
            if key not in doc:
                continue
            filtered = {}
            for k, v in doc[key].items():
                addr = int(k, 16)
                if addr in BAD:
                    if key == "readable_all":
                        filtered[k] = "0x00000000"
                    continue
                filtered[k] = v
            doc[key] = filtered
        nonzero = sum(1 for v in words if v not in (0,) and (v >> 16) != 0xBADF)
        zero = sum(1 for v in words if v == 0)
        badf = sum(1 for v in words if (v >> 16) == 0xBADF)
        doc.setdefault("counts", {})
        doc["counts"].update({"readable_nonzero": nonzero, "zero": zero, "badf": badf})
        doc["sanitized"] = "FUSEADDR/FUSERDATA/FUSEWDATA zeroed (controller residue removed)"
        js.write_text(json.dumps(doc, indent=1) + "\n")
        txt = d / f"ad102_{pdi}_window_6144.txt"
        with open(txt, "w") as f:
            f.write("# AD102 BAR0 NV_FUSE window, offsets 0x820000..0x825FFC, 6144 dwords LE\n")
            f.write("# controller residue 0x820004/0x820008/0x82000C zeroed\n")
            for i, v in enumerate(words):
                f.write(f"0x{0x820000 + i * 4:06X} 0x{v:08X}\n")
        changed += 1
    print(f"sanitized {changed} card windows")


if __name__ == "__main__":
    main()
