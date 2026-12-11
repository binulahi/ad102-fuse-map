#!/usr/bin/env python3
"""verify_card.py — independent validator for one AD102 card dataset (repo-local, portable).

Reads:
  data/cards/<pdi>/ad102_<pdi>_rows.txt       raw 1024 rows (KFUSE rows may be masked)
  data/cards/<pdi>/ad102_<pdi>_shadow.json    BAR0 NV_FUSE window (collector schema)
  tools/field_table.json                      derived field coordinates (no vendor source text)

Checks:
  * row file completeness / masking policy
  * PDI / PMC identity and shadow consistency
  * every fixed-row field decodes from the raw rows to the live shadow value
  * PRI/RED redundancy copies agree
  * known field-semantics exceptions are reported, not hidden

Usage:
  python3 tools/verify_card.py                     # all data/cards/*
  python3 tools/verify_card.py data/cards/PDI ...  # selected
Exit code 0 = OK, 1 = validation failure.
"""
import base64
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLE_PATH = ROOT / "tools" / "field_table.json"
MASK_LO, MASK_HI = 0x340, 0x3FF


def load_table():
    return json.loads(TABLE_PATH.read_text())


def parse_rows(path):
    rows, masked_note = {}, False
    for ln in Path(path).read_text().splitlines():
        if "KFUSE" in ln and ("ZERO" in ln or "MASK" in ln):
            masked_note = True
        m = re.match(r"^\s*R\s+(\d+)\s+([0-9A-Fa-f]{8})\s*$", ln)
        if m:
            rows[int(m.group(1))] = int(m.group(2), 16)
    return rows, masked_note


def load_card(dirpath, table):
    d = Path(dirpath)
    pdi = d.name
    rows, masked = parse_rows(d / f"ad102_{pdi}_rows.txt")
    doc = json.loads((d / f"ad102_{pdi}_shadow.json").read_text())
    card = json.loads((d / "card.json").read_text())
    if doc.get("window_b64"):
        words = struct.unpack("<6144I", base64.b64decode(doc["window_b64"]))
        win = {0x820000 + i * 4: v for i, v in enumerate(words)}
    else:
        win = {}
        for k, v in (doc.get("readable_all") or doc.get("readable", {})).items():
            win[int(k, 16)] = int(v, 16)
    return {"dir": d, "pdi": pdi, "rows": rows, "masked": masked,
            "doc": doc, "card": card, "win": win}


def reg(card, addr):
    v = card["win"].get(addr)
    if v is None or (v >> 16) == 0xBADF:
        return None
    return v


def decode_alias(entries, rows):
    """entries: {"0": [row, hi, lo, width], ...}; alias 0 = least-significant slice."""
    val = off = 0
    for k in sorted(entries, key=lambda x: int(x)):
        row, hi, lo, w = entries[k]
        if row not in rows:
            return None, None
        val |= ((rows[row] >> lo) & ((1 << (hi - lo + 1)) - 1)) << off
        off += w
    return val, off


def verify_one(dirpath, table):
    c = load_card(dirpath, table)
    pdi = c["pdi"]
    errors = []
    rows, win, doc = c["rows"], c["win"], c["doc"]

    if len(rows) != 1024:
        errors.append(f"only {len(rows)}/1024 rows")
    if pdi != doc.get("pdi"):
        errors.append(f"directory PDI {pdi} != shadow PDI {doc.get('pdi')}")
    if pdi != c["card"].get("pdi"):
        errors.append("card.json PDI mismatch")
    pmc = int(doc.get("PMC_BOOT_0", "0x0"), 16)
    if (pmc >> 16) != 0x1920:
        errors.append(f"PMC_BOOT_0 {pmc:#x} is not AD102")
    counts = doc.get("counts", {})
    if counts.get("badf") not in (None, 4348):
        errors.append(f"unexpected BADF count {counts.get('badf')}")

    # masking policy: if declared masked, rows 0x340..0x3FF must be zero and all others present
    if c["masked"]:
        if any(rows.get(r, 1) for r in range(MASK_LO, MASK_HI + 1)):
            errors.append("KFUSE masking declared but masked rows are non-zero")
    elif any(rows.get(r) for r in range(MASK_LO, MASK_HI + 1)):
        errors.append("KFUSE rows present but dataset does not declare/mask them")

    exceptions = set(table["known_readback_exceptions"])
    match = mism = nolive = badf = known = 0
    mismatch_names = []
    for f in table["fixed_fields"]:
        addr = f.get("addr")
        if addr is None:
            continue
        val, width = decode_alias(f["pri"], rows)
        if val is None:
            continue
        if width != f.get("width"):
            errors.append(f"width mismatch {f['name']}: table={f.get('width')} decoded={width}")
            continue
        live = win.get(addr)
        if live is None:
            nolive += 1
            continue
        if (live >> 16) == 0xBADF:
            badf += 1
            continue
        if val == live:
            match += 1
        elif f["name"] in exceptions:
            known += 1
        else:
            mism += 1
            mismatch_names.append(f["name"])

    # redundancy copies (independent of the shadow)
    red_bad = red_ok = 0
    for f in table["fixed_fields"]:
        if not f.get("red"):
            continue
        a, wa = decode_alias(f["pri"], rows)
        b, wb = decode_alias(f["red"], rows)
        if a is None or b is None:
            continue
        if a == b:
            red_ok += 1
        else:
            red_bad += 1

    # PDI self-identification from raw rows
    by_name = {f["name"]: f for f in table["fixed_fields"]}
    pdi_ok = None
    if "NV_FUSE_OPT_PDI_0" in by_name and "NV_FUSE_OPT_PDI_1" in by_name:
        p0, _ = decode_alias(by_name["NV_FUSE_OPT_PDI_0"]["pri"], rows)
        p1, _ = decode_alias(by_name["NV_FUSE_OPT_PDI_1"]["pri"], rows)
        if p0 is not None and p1 is not None:
            pdi_ok = f"{p1:08x}{p0:08x}" == pdi
            if not pdi_ok:
                errors.append(f"PDI from rows {p1:08x}{p0:08x} != directory {pdi}")

    if mism:
        errors.append(f"{mism} unexplained fixed-row mismatches: {mismatch_names[:5]}")
    if red_bad:
        errors.append(f"{red_bad} PRI/RED redundancy mismatches (of {red_ok + red_bad})")

    return {
        "pdi": pdi, "card": c["card"], "ok": not errors, "errors": errors,
        "rows": len(rows), "masked": c["masked"],
        "pmc": f"0x{pmc:08X}", "pdi_from_rows": pdi_ok,
        "fixed_match": match, "fixed_mismatch": mism, "fixed_nolive": nolive,
        "fixed_badf": badf, "known_exceptions": known,
        "red_ok": red_ok, "red_bad": red_bad,
        "window_nonzero": counts.get("readable_nonzero"),
        "window_badf": counts.get("badf"),
    }


def main():
    table = load_table()
    dirs = [Path(a) for a in sys.argv[1:]] or sorted((ROOT / "data" / "cards").iterdir())
    all_ok = True
    for d in dirs:
        if not d.is_dir():
            continue
        r = verify_one(d, table)
        status = "OK" if r["ok"] else "FAIL"
        print(f"[{status}] {r['pdi']}  rows={r['rows']} masked={r['masked']} "
              f"fixed={r['fixed_match']} match/{r['fixed_mismatch']} mism "
              f"({r['known_exceptions']} known, {r['fixed_badf']} blocked) "
              f"redundancy={r['red_ok']}/{r['red_ok'] + r['red_bad']} pdi_rows={r['pdi_from_rows']}")
        for e in r["errors"]:
            print("       !! " + e)
            all_ok = False
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
