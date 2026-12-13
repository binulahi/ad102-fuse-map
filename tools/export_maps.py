#!/usr/bin/env python3
"""export_maps.py — export clean-room human/machine-readable maps from data/cards.

Generates under map/ and data/cards/<pdi>/:
  map/empirical_registers.csv  hardware-validated NV_FUSE registers + per-card live values
  map/security_registers.csv   measured controller/security/PLM registers + decoded PLM bits
  map/fixed_row_parity.csv     raw fixed rows 0x000..0x143 across all dies (parity & diffs)
  map/row0_bits.csv            row 0 bit breakdown across all dies
  map/chain1_bits.csv          bit-by-bit Chain-1 stream (0..426) with field attribution
  map/chain2_coverage.csv      bit-by-bit Chain-2 stream + attribution status
  map/aux_chains.csv           Chain-23/33 records per die
  map/per_gpc.csv              per-die, per-GPC floorsweep and defect matrix
  data/cards/<pdi>/_window_6144.txt  plain <offset> <value> BAR0 NV_FUSE window
  data/cards/<pdi>/_fuses.csv        empirically named non-zero NV_FUSE values
  data/cards/<pdi>/_ff_records.csv   decoded fuseless/on-die-IFF record rows
  data/cards/<pdi>/_iff_rows.csv     raw on-die IFF rows (0x2E3..0x33F)
  data/sha256sums.txt & map/sha256sums.txt

Deterministic; safe to run in CI. Strict clean-room: no vendor source text, no key material.
"""
import csv
import hashlib
from pathlib import Path

from empirical_schema import (
    CHAIN1_LAYOUT,
    EMPIRICAL_PARITY_PAIRS,
    EMPIRICAL_REGISTERS,
    FUSELESS_ROW_LO,
    IFF_ROW_HI,
    IFF_ROW_LO,
    PES_DEFECTIVE_ADDRS,
    TPC_DEFECTIVE_ADDRS,
    TPC_DISABLE_ADDRS,
    TPC_DISABLE_CP_ADDRS,
    TPC_RECONFIG_ADDRS,
    decode_fuseless,
    decode_plm,
)
from verify_card import load_card, reg

ROOT = Path(__file__).resolve().parents[1]
CARDS = [load_card(d) for d in sorted((ROOT / "data" / "cards").iterdir()) if d.is_dir()]
PDIS = [c["pdi"] for c in CARDS]
MAP_DIR = ROOT / "map"
MAP_DIR.mkdir(exist_ok=True)


def write_csv(path, cols, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])


# ---------------------------------------------------------------- empirical register map
emp_rows = []
for r in sorted(EMPIRICAL_REGISTERS, key=lambda x: (x["addr"], x["name"])):
    row = {
        "name": r["name"],
        "address": f"0x{r['addr']:06X}",
        "width": r["width"],
        "kind": r["kind"],
        "class_flags": r["class"],
    }
    for c in CARDS:
        v = c["win"].get(r["addr"])
        row[f"value_{c['pdi']}"] = "" if v is None else f"0x{v:08X}"
    emp_rows.append(row)
write_csv(
    MAP_DIR / "empirical_registers.csv",
    ["name", "address", "width", "kind", "class_flags"] + [f"value_{p}" for p in PDIS],
    emp_rows,
)

# ---------------------------------------------------------------- security / PLM registers (with accurate decode)
sec_rows = []
for r in sorted(EMPIRICAL_REGISTERS, key=lambda x: (x["addr"], x["name"])):
    if r["kind"] not in ("plm", "control") and "security" not in r["class"] and "debug" not in r["class"]:
        continue
    vals = [c["win"].get(r["addr"]) for c in CARDS]
    plm_text = ""
    if r["kind"] == "plm":
        uniq = sorted({v for v in vals if v is not None and (v >> 16) != 0xBADF})
        plm_text = " ; ".join(decode_plm(v) for v in uniq) if uniq else "blocked/unreadable"
    row = {
        "name": r["name"],
        "address": f"0x{r['addr']:06X}",
        "width": r["width"],
        "kind": r["kind"],
        "class_flags": r["class"],
        "plm_decoded": plm_text,
    }
    for c in CARDS:
        v = c["win"].get(r["addr"])
        row[f"value_{c['pdi']}"] = "" if v is None else f"0x{v:08X}"
    sec_rows.append(row)
write_csv(
    MAP_DIR / "security_registers.csv",
    ["name", "address", "width", "kind", "class_flags", "plm_decoded"] + [f"value_{p}" for p in PDIS],
    sec_rows,
)

# ---------------------------------------------------------------- fixed-row empirical parity table (0x000..0x143)
fixed_parity_rows = []
for row_idx in range(0, FUSELESS_ROW_LO):
    vals = [c["rows"].get(row_idx, 0) for c in CARDS]
    if row_idx < EMPIRICAL_PARITY_PAIRS * 2:
        partner = row_idx ^ 1
        pair_eq = all(c["rows"].get(row_idx, 0) == c["rows"].get(partner, 0) for c in CARDS)
        region = "even==odd (verified)" if pair_eq else "even/odd diff"
    else:
        region = "single-copy / non-paired"
    row = {
        "row": row_idx,
        "row_hex": f"0x{row_idx:03X}",
        "parity_region": region,
        "all_dies_equal": "yes" if len(set(vals)) == 1 else "no",
    }
    for c in CARDS:
        row[f"value_{c['pdi']}"] = f"0x{c['rows'].get(row_idx, 0):08X}"
    fixed_parity_rows.append(row)
write_csv(
    MAP_DIR / "fixed_row_parity.csv",
    ["row", "row_hex", "parity_region", "all_dies_equal"] + [f"value_{p}" for p in PDIS],
    fixed_parity_rows,
)

# ---------------------------------------------------------------- row 0 bits
ROW0_LABELS = {
    2: "DISABLE_SW_OVERRIDE (measured: 1 on all dies)",
    3: "DEBUG_FEATURE_SW_OVR_EN (measured: 0 on all dies)",
    25: "DEBUG_SW_OVR_EN (measured: 0 on all dies)",
    26: "FUSE_RESENSE_DISABLE (measured: 1 on all dies)",
    29: "PRODUCTION_MODE (measured: 1 on all dies)",
}
row0_rows = []
for b in range(32):
    row = {"bit": b, "note": ROW0_LABELS.get(b, "")}
    for c in CARDS:
        row[f"value_{c['pdi']}"] = (c["rows"].get(0, 0) >> b) & 1
    row0_rows.append(row)
write_csv(MAP_DIR / "row0_bits.csv", ["bit", "note"] + [f"value_{p}" for p in PDIS], row0_rows)

# ---------------------------------------------------------------- chain 1 & chain 2 bitstreams
c1bits = {c["pdi"]: decode_fuseless(c["rows"], 1)[0] for c in CARDS}
c2bits = {c["pdi"]: decode_fuseless(c["rows"], 2)[0] for c in CARDS}

field_at = {}
for e in CHAIN1_LAYOUT:
    for b in range(e["lo"], e["hi"] + 1):
        field_at[b] = e["name"]

c1_rows = []
for b in range(427):
    row = {"bit": b, "field": field_at.get(b, "UNMAPPED")}
    for c in CARDS:
        row[f"value_{c['pdi']}"] = c1bits[c["pdi"]][b] if b < len(c1bits[c["pdi"]]) else 0
    c1_rows.append(row)
write_csv(MAP_DIR / "chain1_bits.csv", ["bit", "field"] + [f"value_{p}" for p in PDIS], c1_rows)

attrib = []
attr_csv = MAP_DIR / "chain2_attribution.csv"
if attr_csv.exists():
    with open(attr_csv, newline="") as f:
        for r in csv.DictReader(f):
            attrib.append((int(r["position"]), int(r["width"]), r["field"]))
pos_field = {}
for pos, w, name in attrib:
    for i in range(w):
        pos_field[pos + i] = name
maxc2 = max(len(v) for v in c2bits.values()) if c2bits else 0
c2_rows = []
for b in range(maxc2):
    row = {
        "bit": b,
        "status": "attributed" if b in pos_field else "unattributed",
        "field": pos_field.get(b, ""),
    }
    for c in CARDS:
        row[f"value_{c['pdi']}"] = c2bits[c["pdi"]][b] if b < len(c2bits[c["pdi"]]) else ""
    c2_rows.append(row)
write_csv(MAP_DIR / "chain2_coverage.csv", ["bit", "status", "field"] + [f"value_{p}" for p in PDIS], c2_rows)

# ---------------------------------------------------------------- aux chains 23 / 33
aux_rows = []
for c in CARDS:
    for cid in (23, 33):
        _, blocks = decode_fuseless(c["rows"], cid)
        for blk, dat in sorted(blocks.items()):
            aux_rows.append({
                "pdi": c["pdi"], "chain": cid, "block": blk,
                "data_hex": f"0x{dat:03X}", "data_dec": dat,
            })
write_csv(MAP_DIR / "aux_chains.csv", ["pdi", "chain", "block", "data_hex", "data_dec"], aux_rows)

# ---------------------------------------------------------------- per-GPC detail matrix
gpc_rows = []
for c in CARDS:
    gdis = reg(c, 0x820350) or 0
    gdef = reg(c, 0x8205C4) or 0
    ropdef = reg(c, 0x821114) or 0
    for g in range(12):
        gpc_rows.append({
            "pdi": c["pdi"],
            "gpc": g,
            "gpc_disabled": (gdis >> g) & 1,
            "gpc_defective": (gdef >> g) & 1,
            "tpc_disable": (reg(c, TPC_DISABLE_ADDRS[g]) or 0) & 0x3F,
            "tpc_defective": (reg(c, TPC_DEFECTIVE_ADDRS[g]) or 0) & 0x3F,
            "tpc_disable_cp": (reg(c, TPC_DISABLE_CP_ADDRS[g]) or 0) & 0x3F,
            "tpc_reconfig": (reg(c, TPC_RECONFIG_ADDRS[g]) or 0) & 0x3F,
            "pes_defective": (reg(c, PES_DEFECTIVE_ADDRS[g]) or 0) & 0x7,
            "rop_defective": (ropdef >> (2 * g)) & 0x3,
        })
write_csv(
    MAP_DIR / "per_gpc.csv",
    [
        "pdi", "gpc", "gpc_disabled", "gpc_defective", "tpc_disable", "tpc_defective",
        "tpc_disable_cp", "tpc_reconfig", "pes_defective", "rop_defective",
    ],
    gpc_rows,
)

# ---------------------------------------------------------------- per-card exports
for c in CARDS:
    pdi = c["pdi"]
    d = c["dir"]
    words = [c["win"].get(0x820000 + i * 4, 0) for i in range(6144)]
    with open(d / f"ad102_{pdi}_window_6144.txt", "w") as f:
        f.write("# AD102 BAR0 NV_FUSE window, offsets 0x820000..0x825FFC, 6144 dwords LE\n")
        for i, v in enumerate(words):
            f.write(f"0x{0x820000 + i * 4:06X} 0x{v:08X}\n")

    # Empirically named non-zero registers (skip KFUSE PLM / sanitized controller words)
    rows_out = []
    for r in sorted(EMPIRICAL_REGISTERS, key=lambda x: (x["addr"], x["name"])):
        if "kfuse" in r["class"] or "controller-sanitized" in r["class"]:
            continue
        v = c["win"].get(r["addr"])
        if v is None or (v >> 16) == 0xBADF or v == 0:
            continue
        rows_out.append({
            "name": r["name"],
            "address": f"0x{r['addr']:06X}",
            "value": f"0x{v:08X}",
            "width": r["width"],
            "kind": r["kind"],
            "class_flags": r["class"],
        })
    write_csv(
        d / f"ad102_{pdi}_fuses.csv",
        ["name", "address", "value", "width", "kind", "class_flags"],
        rows_out,
    )

    recs = []
    for row_idx in range(FUSELESS_ROW_LO, IFF_ROW_HI):
        w = c["rows"].get(row_idx, 0)
        if w == 0:
            continue
        typ = (w >> 5) & 1
        cid = (((w >> 30) & 0x3) << 5) | (w & 0x1F)
        blk = (w >> 6) & 0x1FFF
        dat = (w >> 19) & 0x7FF
        recs.append({
            "row": row_idx, "row_hex": f"0x{row_idx:03X}",
            "type": "IFF" if typ else "FF",
            "chain": cid, "block": blk,
            "data_hex": f"0x{dat:03X}", "raw": f"0x{w:08X}",
        })
    with open(d / f"ad102_{pdi}_ff_records.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["row", "row_hex", "type", "chain", "block", "data_hex", "raw"])
        w.writeheader()
        w.writerows(recs)

    iffs = [
        {"row": row_idx, "row_hex": f"0x{row_idx:03X}", "value": f"0x{c['rows'][row_idx]:08X}"}
        for row_idx in range(IFF_ROW_LO, IFF_ROW_HI)
        if c["rows"].get(row_idx)
    ]
    with open(d / f"ad102_{pdi}_iff_rows.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["row", "row_hex", "value"])
        w.writeheader()
        w.writerows(iffs)


# ---------------------------------------------------------------- checksums
def write_sums(dirpath, outname):
    out = dirpath / outname
    lines = []
    for f in sorted(dirpath.rglob("*")):
        if not f.is_file() or f == out or f.name.endswith(".pyc"):
            continue
        lines.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(ROOT)}")
    out.write_text("\n".join(lines) + "\n")


write_sums(ROOT / "data", "sha256sums.txt")
write_sums(MAP_DIR, "sha256sums.txt")

print(
    f"empirical_registers={len(emp_rows)} security_registers={len(sec_rows)} "
    f"fixed_rows={len(fixed_parity_rows)} chain1_bits={len(c1_rows)} "
    f"chain2_bits={len(c2_rows)} aux={len(aux_rows)} cards={len(CARDS)}"
)
