#!/usr/bin/env python3
"""verify_card.py — clean-room validator for AD102 card datasets.

Reads:
  data/cards/<pdi>/ad102_<pdi>_rows.txt       raw 1024 rows (KFUSE rows 0x340..0x3FF masked)
  data/cards/<pdi>/ad102_<pdi>_shadow.json    BAR0 NV_FUSE window (6144 dwords)
  data/cards/<pdi>/card.json                  contributor/board metadata
  tools/empirical_schema.py                   clean-room hardware-validated schema

Checks:
  * row file completeness (1024 rows) and KFUSE masking (0x340..0x3FF == 0)
  * controller residue sanitization (FUSEADDR 0x820004, FUSERDATA 0x820008, 0x82000C == 0)
  * AD102 identity (PMC_BOOT_0 upper 16 bits == 0x1920; BADF count == 4348)
  * PDI consistency across directory name, card.json, shadow.json, BAR0 0x820344/48, and raw rows 172..174
  * empirical fixed-row PRI==RED parity across rows 0..105 (53/53 even==odd pairs)
  * Chain-1 floorsweep decode (14/14 fields match live BAR0 shadows; 0 unmapped set bits)
  * GPC/TPC closure: STATUS_OPT_TPC_GPCg == (OPT_TPC_GPCg_DISABLE | OPT_TPC_GPCg_RECONFIG) for 12/12 GPCs
  * cross-die on-die IFF identity (rows 0x2E3..0x33F identical across all verified dies)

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

from empirical_schema import (
    CHAIN1_LAYOUT,
    EMPIRICAL_PARITY_PAIRS,
    IFF_ROW_HI,
    IFF_ROW_LO,
    KFUSE_ROW_HI,
    KFUSE_ROW_LO,
    TPC_DISABLE_ADDRS,
    TPC_RECONFIG_ADDRS,
    chain1_decode,
    chain1_live,
    pdi_from_rows,
    win_reg,
)

ROOT = Path(__file__).resolve().parents[1]


def parse_rows(path):
    rows, masked_note = {}, False
    for ln in Path(path).read_text().splitlines():
        if "KFUSE" in ln and ("ZERO" in ln or "MASK" in ln):
            masked_note = True
        m = re.match(r"^\s*R\s+(\d+)\s+([0-9A-Fa-f]{8})\s*$", ln)
        if m:
            rows[int(m.group(1))] = int(m.group(2), 16)
    return rows, masked_note


def load_card(dirpath):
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
    return {
        "dir": d, "pdi": pdi, "rows": rows, "masked": masked,
        "doc": doc, "card": card, "win": win,
    }


def reg(card, addr):
    return win_reg(card["win"], addr)


def verify_one(dirpath):
    c = load_card(dirpath)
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

    # KFUSE masking policy: rows 0x340..0x3FF must be zero
    if c["masked"]:
        if any(rows.get(r, 1) for r in range(KFUSE_ROW_LO, KFUSE_ROW_HI + 1)):
            errors.append("KFUSE masking declared but masked rows are non-zero")
    elif any(rows.get(r) for r in range(KFUSE_ROW_LO, KFUSE_ROW_HI + 1)):
        errors.append("KFUSE rows present but dataset does not declare/mask them")

    # Controller residue must be zeroed
    for a in (0x820004, 0x820008, 0x82000C):
        if win.get(a):
            errors.append(f"non-zero controller residue at 0x{a:06X}: 0x{win[a]:08X}")

    # PDI consistency: live BAR0 (0x820344/48) and raw rows (172..174)
    p0_live, p1_live = reg(c, 0x820344), reg(c, 0x820348)
    if p0_live is not None and p1_live is not None:
        live_pdi = f"{p1_live:08x}{p0_live:08x}"
        if live_pdi != pdi:
            errors.append(f"BAR0 PDI {live_pdi} != directory {pdi}")
    rows_pdi = pdi_from_rows(rows)
    pdi_ok = rows_pdi == pdi
    if not pdi_ok:
        errors.append(f"raw-row PDI {rows_pdi} != directory {pdi}")

    # Empirical even/odd parity across rows 0..105 (53 pairs)
    parity_ok = sum(1 for k in range(EMPIRICAL_PARITY_PAIRS) if rows.get(2 * k) == rows.get(2 * k + 1))
    parity_bad = EMPIRICAL_PARITY_PAIRS - parity_ok
    if parity_bad:
        errors.append(f"{parity_bad}/{EMPIRICAL_PARITY_PAIRS} fixed-row parity mismatches in rows 0..105")

    # Chain 1 decode vs live BAR0 shadows (14/14 fields, 0 unmapped set bits)
    dec1 = chain1_decode(rows)
    live1 = chain1_live(win)
    c1_match = 0
    for e in CHAIN1_LAYOUT:
        nm = e["name"]
        if dec1[nm] == live1[nm]:
            c1_match += 1
        else:
            errors.append(f"Chain-1 mismatch on {nm}: decoded=0x{dec1[nm]:X} live=0x{live1[nm]:X}")
    if dec1["_set_unknown"]:
        errors.append(f"unmapped set bits in Chain 1: {dec1['_set_unknown']}")

    # GPC/TPC closure: STATUS_OPT_TPC_GPCg == (OPT_TPC_GPCg_DISABLE | OPT_TPC_GPCg_RECONFIG)
    tpc_closure_ok = 0
    for g in range(12):
        st = reg(c, 0x820C38 + 4 * g)
        raw = reg(c, TPC_DISABLE_ADDRS[g])
        rec = reg(c, TPC_RECONFIG_ADDRS[g])
        if st is None or raw is None or rec is None:
            errors.append(f"GPC{g}: missing STATUS/DISABLE/RECONFIG register")
            continue
        if (st & 0x3F) == ((raw | rec) & 0x3F):
            tpc_closure_ok += 1
        else:
            errors.append(
                f"GPC{g} TPC closure mismatch: STATUS=0x{st:X} != RAW(0x{raw:X})|RECONFIG(0x{rec:X})"
            )

    iff_tuple = tuple(rows.get(r, 0) for r in range(IFF_ROW_LO, IFF_ROW_HI))

    return {
        "pdi": pdi, "card": c["card"], "ok": not errors, "errors": errors,
        "rows": len(rows), "masked": c["masked"],
        "pmc": f"0x{pmc:08X}", "pdi_from_rows": pdi_ok,
        "parity_ok": parity_ok, "parity_total": EMPIRICAL_PARITY_PAIRS,
        "chain1_match": c1_match, "chain1_total": len(CHAIN1_LAYOUT),
        "tpc_closure_ok": tpc_closure_ok,
        "window_nonzero": counts.get("readable_nonzero"),
        "window_badf": counts.get("badf"),
        "iff_tuple": iff_tuple,
    }


def main():
    dirs = [Path(a) for a in sys.argv[1:]] or sorted((ROOT / "data" / "cards").iterdir())
    all_ok = True
    iff_ref = None
    iff_ref_pdi = None
    for d in dirs:
        if not d.is_dir():
            continue
        r = verify_one(d)
        if iff_ref is None:
            iff_ref = r["iff_tuple"]
            iff_ref_pdi = r["pdi"]
        elif r["iff_tuple"] != iff_ref:
            r["errors"].append(f"on-die IFF rows 0x2E3..0x33F differ from {iff_ref_pdi}")
            r["ok"] = False
        status = "OK" if r["ok"] else "FAIL"
        print(
            f"[{status}] {r['pdi']}  rows={r['rows']} masked={r['masked']} "
            f"parity={r['parity_ok']}/{r['parity_total']} "
            f"chain1={r['chain1_match']}/{r['chain1_total']} "
            f"tpc_closure={r['tpc_closure_ok']}/12 pdi_rows={r['pdi_from_rows']}"
        )
        for e in r["errors"]:
            print("       !! " + e)
            all_ok = False
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
