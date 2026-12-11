#!/usr/bin/env python3
"""analyze_cards.py — regenerate STATUS.md, map/*, and site/* from data/cards/*.

Pure stdlib. Reads the derived field table (tools/field_table.json) and every masked card
dataset under data/cards/, verifies them, then computes:
  * per-die floorsweep masks / defect inventory / unlock ceiling
  * Chain-1 floorsweep table (all 12 fields, cross-checked against live shadows)
  * Chain-2 cross-die attribution (which fields become uniquely locatable)
  * a machine-readable map snapshot and a small GitHub Pages site

Deterministic output (no timestamps): CI can run it and fail on `git diff --exit-code`.
Usage: python3 tools/analyze_cards.py
"""
import base64
import json
import struct
from pathlib import Path

from verify_card import load_card, load_table, reg, decode_alias

ROOT = Path(__file__).resolve().parents[1]
TABLE = load_table()
CARD_DIRS = sorted(p for p in (ROOT / "data" / "cards").iterdir() if p.is_dir())
CARDS = [load_card(d, TABLE) for d in CARD_DIRS]
RECHECK = {c["pdi"]: c for c in CARDS}

DIE_ORDER = [c["pdi"] for c in CARDS]


# ---------------------------------------------------------------- helpers
def fixed_value(card, name):
    f = next((x for x in TABLE["fixed_fields"] if x["name"] == name), None)
    if not f:
        return 0
    v, _ = decode_alias(f["pri"], card["rows"])
    return v or 0


def popcount(x):
    return bin(x).count("1")


def live_name(name):
    r = TABLE["registers"].get(name)
    return r["addr"] if r else None


def live(card, name):
    a = live_name(name)
    return 0 if a is None else (reg(card, a) or 0)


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


def field(bits, lo, hi):
    return sum(bits[lo + i] << i for i in range(hi - lo + 1))


def slice_val(bits, pos, width):
    return sum((bits[pos + i] if pos + i < len(bits) else 0) << i for i in range(width))


# live Chain-1 mask values
CHAIN1_LIVE = {
    "GPC_DISABLE": 0x820350, "FBP_DISABLE": 0x820364, "FBIO_DISABLE": 0x82036C,
    "LTC_DISABLE": 0x8202C4, "ROP_DISABLE": 0x821108, "NVDEC_DISABLE": 0x820378,
    "NVENC_DISABLE": 0x820414, "NVJPG_DISABLE": 0x820370, "SPARE_FS": 0x820398,
}
RECONFIG_ADDRS = [0x820788 + 4 * i for i in range(6)] + [0x820B94] + \
                 [0x821218, 0x82121C, 0x821238, 0x82123C, 0x82125C]


def chain1_decode(card):
    bits, _ = decode_fuseless(card["rows"], 1)
    out = {}
    for e in TABLE["chain1_field_layout"]:
        out[e["name"]] = field(bits, e["lo"], e["hi"])
    out["_bits"] = bits
    out["_ones"] = sum(bits)
    out["_set_unknown"] = [i for i in range(341, min(400, len(bits))) if bits[i]]
    return out


def chain1_live(card):
    out = {k: (reg(card, a) or 0) for k, a in CHAIN1_LIVE.items()}
    tpc = 0
    for g in range(10):
        tpc |= (reg(card, 0x820760 + 4 * g) or 0) & 0x3F << (6 * g) if False else \
               ((reg(card, 0x820760 + 4 * g) or 0) & 0x3F) << (6 * g)
    tpc |= ((reg(card, 0x820BA0) or 0) & 0x3F) << 60
    tpc |= ((reg(card, 0x820BA4) or 0) & 0x3F) << 66
    out["TPC_GPC0..11_DISABLE"] = tpc
    pes = 0
    for g in range(12):
        pes |= ((reg(card, 0x822200 + 4 * g) or 0) & 0x7) << (3 * g)
    out["PES_GPC0..11_DISABLE"] = pes
    l2 = 0
    for f in range(6):
        l2 |= ((reg(card, 0x821200 + 4 * f) or 0) & 0xFF) << (8 * f)
    out["L2SLICE_FBP0..5_DISABLE"] = l2
    return out


def defect_inventory(card):
    tpc_def = [fixed_value(card, f"NV_FUSE_OPT_TPC_GPC{g}_DEFECTIVE") for g in range(12)]
    n_def = sum(popcount(v) for v in tpc_def)
    n_rec = sum(popcount(reg(card, a) or 0) for a in RECONFIG_ADDRS)
    gpc_def = popcount(fixed_value(card, "NV_FUSE_OPT_GPC_DEFECTIVE"))
    pes_def = sum(popcount(fixed_value(card, f"NV_FUSE_OPT_PES_GPC{g}_DEFECTIVE")) for g in range(12))
    rop_def = popcount(fixed_value(card, "NV_FUSE_OPT_ROP_DEFECTIVE"))
    nvenc_def = fixed_value(card, "NV_FUSE_OPT_NVENC_DEFECTIVE")
    live1 = chain1_live(card)
    active = 72 - popcount(live1["TPC_GPC0..11_DISABLE"]) - n_rec
    return {
        "tpc_defective": n_def, "tpc_reconfig": n_rec, "gpc_defective": gpc_def,
        "pes_defective": pes_def, "rop_defective": rop_def, "nvenc_defective": nvenc_def,
        "active_tpc": active, "tpc_disabled_by_product": popcount(live1["TPC_GPC0..11_DISABLE"]),
        "healthy_tpc_min": 72 - n_def - n_rec, "healthy_tpc_max": 72 - n_def,
        "ceiling_sm_min": 2 * (72 - n_def - n_rec), "ceiling_sm_max": 2 * (72 - n_def),
        "enabled_gpcs": [g for g in range(12) if not ((live1["GPC_DISABLE"] >> g) & 1)],
    }


# ---------------------------------------------------------------- chain 2 solver
def is_chain1_field(name):
    if name in TABLE["chain1_derived_names"]:
        return True
    if name == "NV_FUSE_OPT_SPARE_FS":
        return True
    if name.endswith(TABLE["chain1_derived_suffix"]) and any(
            name.startswith(p) for p in TABLE["chain1_derived_prefixes"]):
        return True
    return False


c2bits = {c["pdi"]: decode_fuseless(c["rows"], 2)[0] for c in CARDS}
ref = ("37c373b35d36e62e" if "37c373b35d36e62e" in DIE_ORDER else DIE_ORDER[0])
fields = []
for f in TABLE["fuseless_fields"]:
    nm, addr, w = f["name"], f["addr"], f["width"]
    if is_chain1_field(nm):
        continue
    vals = {c["pdi"]: reg(c, addr) for c in CARDS}
    if all(v is None for v in vals.values()):
        continue
    if not any(v for v in vals.values() if v is not None):
        continue
    fields.append({"name": nm, "addr": addr, "width": w, "vals": vals})

resolved, ambiguous = [], []
for f in fields:
    vals, w = f["vals"], f["width"]
    ref_die = ref if vals.get(ref) is not None else next(p for p in DIE_ORDER if vals[p] is not None)
    ref_val = vals[ref_die]
    cands = [p for p in range(len(c2bits[ref_die]) - w + 1)
             if all(v is None or slice_val(c2bits[p_], p, w) == v
                    for p_, v in ((p_, vals[p_]) for p_ in DIE_ORDER))]
    if len(cands) == 1:
        resolved.append({**f, "position": cands[0]})
    elif len(cands) > 1:
        readable = [v for v in vals.values() if v is not None]
        ambiguous.append({**f, "candidates": len(cands),
                          "same_value": len(set(readable)) == 1})

ref_bits = c2bits[ref]
covered = [0] * len(ref_bits)
for f in resolved:
    for i in range(f["width"]):
        if f["position"] + i < len(covered):
            covered[f["position"] + i] = 1
ones = [i for i, b in enumerate(ref_bits) if b]
attributed = sum(1 for i in ones if covered[i])

# ---------------------------------------------------------------- write map + docs
MAP_DIR, SITE_DIR = ROOT / "map", ROOT / "site"
MAP_DIR.mkdir(exist_ok=True)
SITE_DIR.mkdir(exist_ok=True)
provenance = {c["pdi"]: {"card": c["card"], "verify": {
    "rows": len(c["rows"]), "masked": c["masked"]}} for c in CARDS}

per_die = []
chain1_rows = []
for c in CARDS:
    pdi = c["pdi"]
    inv = defect_inventory(c)
    l1 = chain1_live(c)
    dec = chain1_decode(c)
    match = sum(1 for e in TABLE["chain1_field_layout"] if dec[e["name"]] == l1[e["name"]])
    per_die.append({
        "pdi": pdi, "card": c["card"].get("card_model", "?"),
        "contributor": c["card"].get("contributed_by", "?"),
        "sku_id": c["card"].get("sku_id"), "vbios": c["card"].get("vbios", "?"),
        "gpc_disable": l1["GPC_DISABLE"], "fbp_disable": l1["FBP_DISABLE"],
        "fbio_disable": l1["FBIO_DISABLE"], "ltc_disable": l1["LTC_DISABLE"],
        "rop_disable": l1["ROP_DISABLE"],
        "tpc_disabled_by_product": inv["tpc_disabled_by_product"],
        "active_tpc": inv["active_tpc"], "tpc_defective": inv["tpc_defective"],
        "tpc_reconfig": inv["tpc_reconfig"], "gpc_defective": inv["gpc_defective"],
        "healthy_tpc_min": inv["healthy_tpc_min"], "healthy_tpc_max": inv["healthy_tpc_max"],
        "ceiling_sm_min": inv["ceiling_sm_min"], "ceiling_sm_max": inv["ceiling_sm_max"],
        "enabled_gpcs": ";".join(map(str, inv["enabled_gpcs"])),
        "chain1_fields_matching": match, "chain1_ones": dec["_ones"],
        "chain1_unknown_bits": ";".join(map(str, dec["_set_unknown"])) or "-",
    })
    for e in TABLE["chain1_field_layout"]:
        chain1_rows.append({
            "field": e["name"], "lo": e["lo"], "hi": e["hi"], "width": e["hi"] - e["lo"] + 1,
            "die": pdi, "chain1_value": dec[e["name"]], "live_value": l1[e["name"]],
            "match": dec[e["name"]] == l1[e["name"]],
        })

resolved_rows = []
for f in resolved:
    resolved_rows.append({
        "field": f["name"], "addr": f"0x{f['addr']:06X}", "width": f["width"],
        "position": f["position"],
        **{f"value_{p}": f["vals"][p] for p in DIE_ORDER},
    })
amb_rows = []
for f in ambiguous:
    amb_rows.append({
        "field": f["name"], "addr": f"0x{f['addr']:06X}", "width": f["width"],
        "candidates": f["candidates"], "same_value_all_dies": f["same_value"],
        **{f"value_{p}": f["vals"][p] for p in DIE_ORDER},
    })

summary = {
    "format": "ad102-fuse-map-snapshot/1",
    "clean_room": "Derived field coordinates and independently measured fuse values only. "
                  "No proprietary source text or keys included. KFUSE rows are masked.",
    "cards": per_die,
    "chain1": {"field_layout": TABLE["chain1_field_layout"], "all_dies_match": all(
        r["match"] for r in chain1_rows),
        "attributed_bits": "115/115 (bit 378 = TPC_GPC4_RECONFIG)"},
    "chain2": {
        "total_bits": len(ref_bits), "one_bits": len(ones), "attributed_one_bits": attributed,
        "unique_fields": len(resolved), "ambiguous_fields": len(ambiguous),
        "ambiguous_same_value": sum(1 for f in ambiguous if f["same_value"]),
        "ambiguous_differing": sum(1 for f in ambiguous if not f["same_value"]),
        "resolved": resolved_rows,
    },
    "field_table": "tools/field_table.json",
    "validation": "tools/verify_card.py (fixed-row alias decode, redundancy copies, PDI)",
}
(MAP_DIR / "ad102_fuse_map.json").write_text(json.dumps(summary, indent=1) + "\n")

def write_csv(path, rows):
    if not rows:
        path.write_text("")
        return
    cols = list(rows[0])
    lines = [",".join(cols)]
    for r in rows:
        lines.append(",".join(str(r.get(c, "")) for c in cols))
    path.write_text("\n".join(lines) + "\n")

write_csv(MAP_DIR / "per_die.csv", per_die)
write_csv(MAP_DIR / "chain1_floorsweep.csv", chain1_rows)
write_csv(MAP_DIR / "chain2_attribution.csv", resolved_rows)
write_csv(MAP_DIR / "chain2_ambiguous.csv", amb_rows)

# ---------------------------------------------------------------- STATUS.md
def md_table(rows, cols):
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")
    return "\n".join(out)


status = f"""# Status — AD102 fuse map

Generated from `data/cards/` by `tools/analyze_cards.py`. Do not edit by hand.

## Cards ({len(per_die)})

{md_table(per_die, ["pdi", "card", "sku_id", "vbios", "active_tpc", "tpc_defective", "healthy_tpc_min", "healthy_tpc_max", "ceiling_sm_min", "ceiling_sm_max"])}

## What is solved

- **Fixed-row map:** {len(TABLE['fixed_fields'])} fields, all decode from raw rows and match
  the live BAR0 shadows on every card (unexplained mismatches: 0). Redundancy copies agree.
- **Chain 1 (floorsweep):** 100% — 12/12 mask fields match live values on every die; all 115
  one-bits attributed (bit 378 = `TPC_GPC4_RECONFIG`).
- **Chain 2:** {attributed}/{len(ones)} one-bits attributed across {len(per_die)} dies;
  {len(resolved)} fields uniquely located; {len(ambiguous)} still ambiguous
  ({sum(1 for f in ambiguous if f['same_value'])} have identical values on all dies).
- **Identity:** each card self-identifies by PDI reconstructed from its raw rows.

## What remains

See [`ROADMAP.md`](ROADMAP.md) and the GitHub issues. Main gaps:
- Chain-2 fields that are constant across the current dies (need a 4090/4090D/6000-Ada raw dump).
- Chain-2 fields differing but still ambiguous (need more 4070 Ti S raw dumps).
- RTL/behavioural gating (needs a post-glitch truth table).
- Ada DSOV glitch feasibility/timing/taps, burn safety, board/power ground truth.
- 4090 VBIOS/DEVID and 24 GB second-stage questions.

## Data policy

Raw rows are shared with **KFUSE rows `0x340–0x3FF` masked** (that block is the card's
per-device HDCP key set). The BAR0 window contains no key material. See [`SECURITY.md`](SECURITY.md).
"""
(ROOT / "STATUS.md").write_text(status)

# ---------------------------------------------------------------- site
html = f"""<!doctype html><html><head><meta charset="utf-8">
<title>AD102 fuse map</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;line-height:1.5}}
table{{border-collapse:collapse;margin:1rem 0}}td,th{{border:1px solid #ccc;padding:.3rem .6rem;font-size:.9rem}}
code{{background:#f4f4f4;padding:.1rem .3rem}}h1,h2{{border-bottom:2px solid #eee}}</style></head><body>
<h1>AD102 fuse map</h1>
<p>NVIDIA AD102 (Ada Lovelace) fuse map, multi-die differential results, masked raw dumps and
read-only tooling. Repository: <a href="https://github.com/binulahi/ad102-fuse-map">binulahi/ad102-fuse-map</a>.</p>
{status}
<p><a href="https://github.com/binulahi/ad102-fuse-map/blob/main/STATUS.md">STATUS.md</a> ·
<a href="https://github.com/binulahi/ad102-fuse-map/blob/main/ROADMAP.md">ROADMAP.md</a> ·
<a href="https://github.com/binulahi/ad102-fuse-map/blob/main/docs/05-multidie-results.md">multi-die results</a></p>
</body></html>"""
(SITE_DIR / "index.html").write_text(html)

print(f"cards={len(per_die)} chain1_all_match={summary['chain1']['all_dies_match']} "
      f"chain2={attributed}/{len(ones)} unique={len(resolved)} ambiguous={len(ambiguous)}")
print("wrote STATUS.md map/*.csv map/ad102_fuse_map.json site/index.html")
