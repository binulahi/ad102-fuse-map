#!/usr/bin/env python3
"""export_maps.py — export additional human/machine-readable maps from data/cards.

Adds to map/ and data/cards/<pdi>/:
  map/register_map.csv        every NV_FUSE register: name, address, width, class/kind
  map/fixed_row_map.csv       fixed-row fields: alias slices, address, per-card values
  map/fixed_differences.csv   fixed-row fields whose values differ across cards
  map/chain1_bits.csv         bit-by-bit Chain-1 stream with field attribution
  map/chain2_coverage.csv     bit-by-bit Chain-2 stream + attribution status
  map/aux_chains.csv          Chain-23/33 records per die
  data/cards/<pdi>/_window_6144.txt   plain <offset> <value> window (incl. zeros/BADF)
  data/cards/<pdi>/_ff_records.csv    decoded fuseless/on-die-IFF record rows
  data/cards/<pdi>/_iff_rows.csv      raw on-die IFF rows
  data/cards/<pdi>/_fuses.csv         named non-zero NV_FUSE values (no KFUSE key regs)

Deterministic; safe to run in CI. No vendor source text, no key material.
"""
import base64
import csv
import hashlib
import json
import struct
from pathlib import Path

from verify_card import load_card, load_table, decode_alias

ROOT = Path(__file__).resolve().parents[1]
TABLE = load_table()
CARDS = [load_card(d, TABLE) for d in sorted((ROOT / "data" / "cards").iterdir()) if d.is_dir()]
PDIS = [c["pdi"] for c in CARDS]

MAP_DIR = ROOT / "map"
MAP_DIR.mkdir(exist_ok=True)


def write_csv(path, cols, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])


def classify(name):
    flags = []
    if name.endswith("_PRIV_LEVEL_MASK"):
        return "plm", "priv-level-mask"
    if name.startswith("NV_FUSE_STATUS_"):
        flags.append("status")
    if name.startswith("NV_FUSE_CTRL_"):
        flags.append("control")
    if "RECONFIG_OVERRIDE" in name or "DISABLE_EXTEND" in name:
        flags.append("override")
    if "KFUSE" in name:
        flags.append("kfuse")
    if "DEBUG" in name:
        flags.append("debug")
    if "SECURE" in name or "PRIV" in name:
        flags.append("security")
    if name.startswith("NV_FUSE_FEATURE_OVERRIDE_"):
        flags.append("feature-override")
    if name.startswith("NV_FUSE_OPT_"):
        flags.append("opt")
    return "register", "+".join(flags)


# ---------------------------------------------------------------- register map
fixed_names = {f["name"] for f in TABLE["fixed_fields"]}
fuseless_names = {f["name"] for f in TABLE["fuseless_fields"]}
reg_rows = []
for name, r in sorted(TABLE["registers"].items()):
    if r["addr"] < 0x820000:
        continue
    kind, flags = classify(name)
    klass = "fixed" if name in fixed_names else ("fuseless" if name in fuseless_names else kind)
    reg_rows.append({"name": name, "address": f"0x{r['addr']:06X}",
                     "width": r.get("width", ""), "kind": klass, "class_flags": flags})
write_csv(MAP_DIR / "register_map.csv", ["name", "address", "width", "kind", "class_flags"], reg_rows)

# ---------------------------------------------------------------- fixed rows
# every register data field (bitfield names/positions)
rf_rows = []
for f in TABLE.get("register_fields", []):
    kind, flags = classify(f["field"])
    rf_rows.append({"register": f["register"], "field": f["field"],
                    "address": f"0x{f['addr']:06X}", "hi": f["hi"], "lo": f["lo"],
                    "width": f["width"], "class_flags": flags})
write_csv(MAP_DIR / "register_fields.csv",
          ["register", "field", "address", "hi", "lo", "width", "class_flags"], rf_rows)

fixed_rows, fixed_diffs = [], []
for f in sorted(TABLE["fixed_fields"], key=lambda x: (x.get("addr") or 0, x["name"])):
    row = {"name": f["name"], "address": f"0x{f['addr']:06X}" if f.get("addr") else "",
           "width": f.get("width")}
    pri = ";".join(f"r{s[0]}:[{s[1]}:{s[2]}]" for s in
                   [f["pri"][k] for k in sorted(f["pri"], key=int)])
    red = ";".join(f"r{s[0]}:[{s[1]}:{s[2]}]" for s in
                   [f["red"][k] for k in sorted(f["red"], key=int)]) if f.get("red") else ""
    row["pri_slices"] = pri
    row["red_slices"] = red
    vals = {}
    for c in CARDS:
        v, _ = decode_alias(f["pri"], c["rows"])
        vals[c["pdi"]] = v
        row[f"value_{c['pdi']}"] = "" if v is None else f"0x{v:X}"
    fixed_rows.append(row)
    if len({str(v) for v in vals.values()}) > 1:
        fixed_diffs.append(row)
write_csv(MAP_DIR / "fixed_row_map.csv",
          ["name", "address", "width", "pri_slices", "red_slices"] + [f"value_{p}" for p in PDIS],
          fixed_rows)
write_csv(MAP_DIR / "fixed_differences.csv",
          ["name", "address", "width"] + [f"value_{p}" for p in PDIS], fixed_diffs)


# ---------------------------------------------------------------- chain decode
def decode_fuseless(rows, chain_id):
    blocks = {}
    for r in range(0x144, 0x2E3):
        w = rows.get(r, 0)
        if w in (0, 0xFFFFFFFF):
            continue
        if (w >> 5) & 1:
            break
        cid = (((w >> 30) & 0x3) << 5) | (w & 0x1F)
        if cid in (0, 0x7F) or cid != chain_id:
            continue
        blocks[(w >> 6) & 0x1FFF] = (w >> 19) & 0x7FF
    if not blocks:
        return [], {}
    n = (max(blocks) + 1) * 11
    bits = [0] * n
    for b, d in blocks.items():
        for i in range(11):
            bits[b * 11 + i] = (d >> i) & 1
    return bits, blocks


c1bits = {c["pdi"]: decode_fuseless(c["rows"], 1)[0] for c in CARDS}
c2bits = {c["pdi"]: decode_fuseless(c["rows"], 2)[0] for c in CARDS}

field_at = {}
for e in TABLE["chain1_field_layout"]:
    for b in range(e["lo"], e["hi"] + 1):
        field_at[b] = e["name"]
c1_rows = []
for b in range(385):
    row = {"bit": b, "field": field_at.get(b, "UNMAPPED")}
    for c in CARDS:
        row[f"value_{c['pdi']}"] = c1bits[c["pdi"]][b] if b < len(c1bits[c["pdi"]]) else ""
    c1_rows.append(row)
write_csv(MAP_DIR / "chain1_bits.csv", ["bit", "field"] + [f"value_{p}" for p in PDIS], c1_rows)

# chain2 attribution from map/chain2_attribution.csv (generated by analyze_cards.py)
attrib = []
try:
    with open(MAP_DIR / "chain2_attribution.csv", newline="") as f:
        for r in csv.DictReader(f):
            attrib.append((int(r["position"]), int(r["width"]), r["field"]))
except FileNotFoundError:
    pass
pos_field = {}
for pos, w, name in attrib:
    for i in range(w):
        pos_field[pos + i] = name
maxc2 = max(len(v) for v in c2bits.values()) if c2bits else 0
c2_rows = []
for b in range(maxc2):
    row = {"bit": b, "status": "attributed" if b in pos_field else "unattributed",
           "field": pos_field.get(b, "")}
    for c in CARDS:
        row[f"value_{c['pdi']}"] = c2bits[c["pdi"]][b] if b < len(c2bits[c["pdi"]]) else ""
    c2_rows.append(row)
write_csv(MAP_DIR / "chain2_coverage.csv", ["bit", "status", "field"] + [f"value_{p}" for p in PDIS], c2_rows)

# aux chains 23/33
aux_rows = []
for c in CARDS:
    for cid in (23, 33):
        _, blocks = decode_fuseless(c["rows"], cid)
        for blk, dat in sorted(blocks.items()):
            aux_rows.append({"pdi": c["pdi"], "chain": cid, "block": blk,
                             "data_hex": f"0x{dat:03X}", "data_dec": dat})
write_csv(MAP_DIR / "aux_chains.csv", ["pdi", "chain", "block", "data_hex", "data_dec"], aux_rows)

# security / PLM / override registers with live per-card values
sec_rows = []
for name, r in sorted(TABLE["registers"].items(), key=lambda kv: kv[1]["addr"]):
    if r["addr"] < 0x820000:
        continue
    kind, flags = classify(name)
    if not any(t in flags for t in ("plm", "security", "override", "debug")) and kind != "plm":
        continue
    row = {"name": name, "address": f"0x{r['addr']:06X}", "width": r.get("width", ""),
           "class_flags": flags}
    for c in CARDS:
        v = c["win"].get(r["addr"])
        row[f"value_{c['pdi']}"] = "" if v is None else f"0x{v:08X}"
    sec_rows.append(row)
write_csv(MAP_DIR / "security_registers.csv",
          ["name", "address", "width", "class_flags"] + [f"value_{p}" for p in PDIS], sec_rows)

# row 0 bits (fuse-latched flags incl. DSOV / debug override / resense / production)
row0_rows = []
for b in range(32):
    row = {"bit": b}
    for c in CARDS:
        row[f"value_{c['pdi']}"] = (c["rows"].get(0, 0) >> b) & 1
    row0_rows.append(row)
write_csv(MAP_DIR / "row0_bits.csv", ["bit"] + [f"value_{p}" for p in PDIS], row0_rows)

# per-GPC detail table (floorsweep/defect view for the site and for analysis)
def reg(c, addr):
    v = c["win"].get(addr)
    return 0 if v is None or (v >> 16) == 0xBADF else v

gpc_rows = []
for c in CARDS:
    gdis = reg(c, TABLE["registers"]["NV_FUSE_OPT_GPC_DISABLE"]["addr"]) if "NV_FUSE_OPT_GPC_DISABLE" in TABLE["registers"] else 0
    gdef = reg(c, TABLE["registers"]["NV_FUSE_OPT_GPC_DEFECTIVE"]["addr"]) if "NV_FUSE_OPT_GPC_DEFECTIVE" in TABLE["registers"] else 0
    ropdef = reg(c, TABLE["registers"]["NV_FUSE_OPT_ROP_DEFECTIVE"]["addr"]) if "NV_FUSE_OPT_ROP_DEFECTIVE" in TABLE["registers"] else 0
    for g in range(12):
        def R(n):
            r = TABLE["registers"].get(n)
            return reg(c, r["addr"]) if r else 0
        gpc_rows.append({
            "pdi": c["pdi"], "gpc": g,
            "gpc_disabled": (gdis >> g) & 1, "gpc_defective": (gdef >> g) & 1,
            "tpc_disable": R(f"NV_FUSE_OPT_TPC_GPC{g}_DISABLE") & 0x3F,
            "tpc_defective": R(f"NV_FUSE_OPT_TPC_GPC{g}_DEFECTIVE") & 0x3F,
            "tpc_disable_cp": R(f"NV_FUSE_OPT_TPC_GPC{g}_DISABLE_CP") & 0x3F,
            "tpc_reconfig": R(f"NV_FUSE_OPT_TPC_GPC{g}_RECONFIG") & 0x3F,
            "pes_defective": R(f"NV_FUSE_OPT_PES_GPC{g}_DEFECTIVE") & 0x7,
            "rop_defective": (ropdef >> (2 * g)) & 0x3,
        })
write_csv(MAP_DIR / "per_gpc.csv",
          ["pdi", "gpc", "gpc_disabled", "gpc_defective", "tpc_disable", "tpc_defective",
           "tpc_disable_cp", "tpc_reconfig", "pes_defective", "rop_defective"], gpc_rows)

# ---------------------------------------------------------------- per-card files
kfuse_reg_addrs = {f"0x{r['addr']:06X}" for name, r in TABLE["registers"].items() if "KFUSE" in name}
for c in CARDS:
    pdi = c["pdi"]
    d = c["dir"]
    words = [c["win"].get(0x820000 + i * 4, 0) for i in range(6144)]
    with open(d / f"ad102_{pdi}_window_6144.txt", "w") as f:
        f.write("# AD102 BAR0 NV_FUSE window, offsets 0x820000..0x825FFC, 6144 dwords LE\n")
        for i, v in enumerate(words):
            f.write(f"0x{0x820000 + i * 4:06X} 0x{v:08X}\n")

    # named non-zero fuses (skip KFUSE key-related registers)
    rows_out = []
    for name, r in sorted(TABLE["registers"].items(), key=lambda kv: kv[1]["addr"]):
        addr = r["addr"]
        if addr < 0x820000:
            continue
        hexaddr = f"0x{addr:06X}"
        if hexaddr in kfuse_reg_addrs:
            continue
        v = c["win"].get(addr)
        if v is None or (v >> 16) == 0xBADF or v == 0:
            continue
        kind, flags = classify(name)
        klass = "fixed" if name in fixed_names else ("fuseless" if name in fuseless_names else kind)
        rows_out.append({"name": name, "address": hexaddr, "value": f"0x{v:08X}",
                         "width": r.get("width", ""), "kind": klass, "class_flags": flags})
    write_csv(d / f"ad102_{pdi}_fuses.csv", ["name", "address", "value", "width", "kind", "class_flags"], rows_out)

    # decoded fuseless/on-die-IFF records
    recs = []
    for r in range(0x144, 0x340):
        w = c["rows"].get(r, 0)
        if w == 0:
            continue
        typ = (w >> 5) & 1
        cid = (((w >> 30) & 0x3) << 5) | (w & 0x1F)
        blk = (w >> 6) & 0x1FFF
        dat = (w >> 19) & 0x7FF
        tag = "IFF" if typ else "FF"
        recs.append({"row": r, "row_hex": f"0x{r:03X}", "type": tag,
                     "chain": cid, "block": blk,
                     "data_hex": f"0x{dat:03X}", "raw": f"0x{w:08X}"})
    with open(d / f"ad102_{pdi}_ff_records.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["row", "row_hex", "type", "chain", "block", "data_hex", "raw"])
        w.writeheader()
        w.writerows(recs)

    # raw on-die IFF rows (bit5 marker)
    iffs = [{"row": r, "row_hex": f"0x{r:03X}", "value": f"0x{c['rows'][r]:08X}"}
            for r in range(0x2E3, 0x340) if c["rows"].get(r)]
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

print(f"register_map={len(reg_rows)} fixed_rows={len(fixed_rows)} fixed_diffs={len(fixed_diffs)} "
      f"chain1_bits={len(c1_rows)} chain2_bits={len(c2_rows)} aux={len(aux_rows)} cards={len(CARDS)}")
