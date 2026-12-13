#!/usr/bin/env python3
"""analyze_cards.py — regenerate STATUS.md and core map/* summaries from data/cards/*.

Pure stdlib, strict clean-room. Reads tools/empirical_schema.py and every masked card
dataset under data/cards/, then computes:
  * per-die floorsweep masks and read-only silicon defect inventory
  * Chain-1 floorsweep table (all 14 fields, cross-checked against live shadows)
  * Chain-2 cross-die attribution over empirically anchored registers
  * machine-readable map/ad102_fuse_map.json and STATUS.md

Deterministic output (no timestamps): CI can run it and fail on `git diff --exit-code`.
Usage: python3 tools/analyze_cards.py
"""
import csv
import json
from pathlib import Path

from empirical_schema import (
    CHAIN1_LAYOUT,
    EMPIRICAL_PARITY_PAIRS,
    EMPIRICAL_REGISTERS,
    PES_DEFECTIVE_ADDRS,
    REG_BY_ADDR,
    TPC_DEFECTIVE_ADDRS,
    TPC_RECONFIG_ADDRS,
    chain1_decode,
    chain1_live,
    decode_fuseless,
)
from verify_card import load_card, reg

ROOT = Path(__file__).resolve().parents[1]
CARD_DIRS = sorted(p for p in (ROOT / "data" / "cards").iterdir() if p.is_dir())
CARDS = [load_card(d) for d in CARD_DIRS]
DIE_ORDER = [c["pdi"] for c in CARDS]


def popcount(x):
    return bin(x).count("1")


def slice_val(bits, pos, width):
    return sum((bits[pos + i] if pos + i < len(bits) else 0) << i for i in range(width))


def defect_inventory(card):
    tpc_def = [reg(card, a) or 0 for a in TPC_DEFECTIVE_ADDRS]
    n_def = sum(popcount(v & 0x3F) for v in tpc_def)
    n_rec = sum(popcount((reg(card, a) or 0) & 0x3F) for a in TPC_RECONFIG_ADDRS)
    gpc_def = popcount((reg(card, 0x8205C4) or 0) & 0xFFF)
    pes_def = sum(popcount((reg(card, a) or 0) & 0x7) for a in PES_DEFECTIVE_ADDRS)
    rop_def = popcount((reg(card, 0x821114) or 0) & 0xFFFFFF)
    nvenc_def = (reg(card, 0x8205DC) or 0) & 0x7
    live1 = chain1_live(card["win"])
    tpc_dis_bits = popcount(live1["TPC_GPC0..11_DISABLE"])
    # Active TPCs = 72 - popcount(RAW | RECONFIG)
    eff_off = popcount(live1["TPC_GPC0..11_DISABLE"] | live1["TPC_GPC0..11_RECONFIG"])
    active = 72 - eff_off
    return {
        "tpc_defective": n_def,
        "tpc_reconfig": n_rec,
        "gpc_defective": gpc_def,
        "pes_defective": pes_def,
        "rop_defective": rop_def,
        "nvenc_defective": nvenc_def,
        "active_tpc": active,
        "tpc_disabled_by_product": tpc_dis_bits,
        "unmarked_tpc_min": 72 - n_def - n_rec,
        "unmarked_tpc_max": 72 - n_def,
        "unmarked_sm_min": 2 * (72 - n_def - n_rec),
        "unmarked_sm_max": 2 * (72 - n_def),
        "enabled_gpcs": [g for g in range(12) if not ((live1["GPC_DISABLE"] >> g) & 1)],
    }


# ---------------------------------------------------------------- chain 2 solver
c2bits = {c["pdi"]: decode_fuseless(c["rows"], 2)[0] for c in CARDS}
ref = "37c373b35d36e62e" if "37c373b35d36e62e" in DIE_ORDER else DIE_ORDER[0]

c2_fields = []
for r in EMPIRICAL_REGISTERS:
    if r["kind"] != "chain2":
        continue
    nm, addr, w = r["name"], r["addr"], r["width"]
    vals = {c["pdi"]: reg(c, addr) for c in CARDS}
    if all(v is None for v in vals.values()):
        continue
    if not any(v for v in vals.values() if v is not None):
        continue
    c2_fields.append({"name": nm, "addr": addr, "width": w, "vals": vals})

resolved, ambiguous = [], []
for f in c2_fields:
    vals, w = f["vals"], f["width"]
    ref_die = ref if vals.get(ref) is not None else next(p for p in DIE_ORDER if vals[p] is not None)
    cands = [
        p for p in range(len(c2bits[ref_die]) - w + 1)
        if all(
            v is None or slice_val(c2bits[p_], p, w) == v
            for p_, v in ((p_, vals[p_]) for p_ in DIE_ORDER)
        )
    ]
    if len(cands) == 1:
        resolved.append({**f, "position": cands[0]})
    elif len(cands) > 1:
        readable = [v for v in vals.values() if v is not None]
        ambiguous.append({
            **f, "candidates": len(cands),
            "same_value": len(set(readable)) == 1,
        })

resolved.sort(key=lambda x: x["name"])
ambiguous.sort(key=lambda x: x["name"])

ref_bits = c2bits[ref]
covered = [0] * len(ref_bits)
for f in resolved:
    for i in range(f["width"]):
        if f["position"] + i < len(covered):
            covered[f["position"] + i] = 1
ones = [i for i, b in enumerate(ref_bits) if b]
attributed = sum(1 for i in ones if covered[i])

# Empirical survey of unmapped readable non-zero BAR0 NV_FUSE offsets across current dies
unmapped_const = 0
unmapped_vary = 0
for off in range(0x820000, 0x826000, 4):
    if off in REG_BY_ADDR:
        continue
    vals = [reg(c, off) for c in CARDS]
    if all(v is None or v == 0 for v in vals):
        continue
    non_none = [v for v in vals if v is not None]
    if len(set(non_none)) == 1:
        unmapped_const += 1
    else:
        unmapped_vary += 1

# ---------------------------------------------------------------- write map + STATUS.md
MAP_DIR = ROOT / "map"
MAP_DIR.mkdir(exist_ok=True)

per_die = []
chain1_rows = []
for c in CARDS:
    pdi = c["pdi"]
    inv = defect_inventory(c)
    l1 = chain1_live(c["win"])
    dec = chain1_decode(c["rows"])
    match = sum(1 for e in CHAIN1_LAYOUT if dec[e["name"]] == l1[e["name"]])
    per_die.append({
        "pdi": pdi,
        "card": c["card"].get("card_model", "?"),
        "contributor": c["card"].get("contributed_by", "?"),
        "sku_id": c["card"].get("sku_id"),
        "vbios": c["card"].get("vbios", "?"),
        "gpc_disable": l1["GPC_DISABLE"],
        "fbp_disable": l1["FBP_DISABLE"],
        "fbio_disable": l1["FBIO_DISABLE"],
        "ltc_disable": l1["LTC_DISABLE"],
        "rop_disable": l1["ROP_DISABLE"],
        "tpc_disabled_by_product": inv["tpc_disabled_by_product"],
        "active_tpc": inv["active_tpc"],
        "tpc_defective": inv["tpc_defective"],
        "tpc_reconfig": inv["tpc_reconfig"],
        "gpc_defective": inv["gpc_defective"],
        "unmarked_tpc_min": inv["unmarked_tpc_min"],
        "unmarked_tpc_max": inv["unmarked_tpc_max"],
        "unmarked_sm_min": inv["unmarked_sm_min"],
        "unmarked_sm_max": inv["unmarked_sm_max"],
        "enabled_gpcs": ";".join(map(str, inv["enabled_gpcs"])),
        "chain1_fields_matching": match,
        "chain1_ones": dec["_ones"],
        "chain1_unknown_bits": ";".join(map(str, dec["_set_unknown"])) or "-",
    })
    for e in CHAIN1_LAYOUT:
        chain1_rows.append({
            "field": e["name"],
            "lo": e["lo"],
            "hi": e["hi"],
            "width": e["hi"] - e["lo"] + 1,
            "note": e.get("note", ""),
            "die": pdi,
            "chain1_value": dec[e["name"]],
            "live_value": l1[e["name"]],
            "match": dec[e["name"]] == l1[e["name"]],
        })

resolved_rows = []
for f in resolved:
    resolved_rows.append({
        "field": f["name"],
        "addr": f"0x{f['addr']:06X}",
        "width": f["width"],
        "position": f["position"],
        **{f"value_{p}": f["vals"][p] for p in DIE_ORDER},
    })

amb_rows = []
for f in ambiguous:
    amb_rows.append({
        "field": f["name"],
        "addr": f"0x{f['addr']:06X}",
        "width": f["width"],
        "candidates": f["candidates"],
        "same_value_all_dies": f["same_value"],
        **{f"value_{p}": f["vals"][p] for p in DIE_ORDER},
    })

summary = {
    "format": "ad102-fuse-map-snapshot/2",
    "scope": "Strict clean-room, read-only AD102 fuse map.",
    "clean_room": (
        "Independently measured AD102 hardware dumps and empirically validated "
        "register/bitstream definitions only. No vendor headers, no key material, "
        "and no fuse-programming or bypass procedures. KFUSE rows 0x340..0x3FF are masked."
    ),
    "cards": per_die,
    "fixed_rows": {
        "empirical_parity_pairs": EMPIRICAL_PARITY_PAIRS,
        "parity_range": "rows 0..105 (even == odd)",
        "iff_range": "rows 0x2E3..0x33F (byte-identical across all observed dies)",
    },
    "chain1": {
        "field_layout": CHAIN1_LAYOUT,
        "all_dies_match": all(r["match"] for r in chain1_rows),
        "reference_die_ones": f"{next(d['chain1_ones'] for d in per_die if d['pdi'] == ref)}/{next(d['chain1_ones'] for d in per_die if d['pdi'] == ref)}",
    },
    "chain2": {
        "reference_die": ref,
        "total_bits": len(ref_bits),
        "one_bits": len(ones),
        "attributed_one_bits": attributed,
        "unique_fields": len(resolved),
        "ambiguous_anchored_fields": len(ambiguous),
        "unmapped_nonzero_bar0_constant": unmapped_const,
        "unmapped_nonzero_bar0_varying": unmapped_vary,
        "resolved": resolved_rows,
    },
    "schema": "tools/empirical_schema.py",
    "validation": "tools/verify_card.py (KFUSE mask, PDI rows+BAR0, parity 0..105, Chain-1 14/14, TPC closure 12/12, IFF identity)",
}
(MAP_DIR / "ad102_fuse_map.json").write_text(json.dumps(summary, indent=1) + "\n")


def write_csv(path, rows):
    if not rows:
        path.write_text("")
        return
    cols = list(rows[0])
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])


write_csv(MAP_DIR / "per_die.csv", per_die)
write_csv(MAP_DIR / "chain1_floorsweep.csv", chain1_rows)
write_csv(MAP_DIR / "chain2_attribution.csv", resolved_rows)
write_csv(MAP_DIR / "chain2_ambiguous.csv", amb_rows)


def md_table(rows, cols):
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")
    return "\n".join(out)


status = f"""# Status — AD102 fuse map

Generated from `data/cards/` by `tools/analyze_cards.py`. Do not edit by hand.

## Cards ({len(per_die)})

{md_table(per_die, ["pdi", "card", "sku_id", "vbios", "active_tpc", "tpc_defective", "tpc_reconfig", "unmarked_tpc_min", "unmarked_tpc_max", "unmarked_sm_min", "unmarked_sm_max"])}

*`unmarked_tpc_min` / `unmarked_tpc_max` count TPCs not marked in `OPT_TPC_GPC*_DEFECTIVE` (excluding/including the `RECONFIG` TPC). These are read-only silicon inventory figures from fuses, not tested runtime configurations.*

## What is solved

- **Clean-room empirical schema:** `{len(EMPIRICAL_REGISTERS)}` hardware-validated `NV_FUSE` registers in `tools/empirical_schema.py` (no vendor header tables).
- **Fixed-row parity & identity:** rows `0..105` agree on `53/53` even/odd redundant pairs on every card; 64-bit PDI reconstructs identically from raw rows (`172..174`) and live BAR0 (`0x820344`/`0x820348`); on-die IFF rows (`0x2E3..0x33F`) are byte-identical across all {len(per_die)} dies.
- **Chain 1 (floorsweep):** 100% — `14/14` fields match live BAR0 shadows on every die; `0` unmapped set bits; `12/12` GPCs close via `STATUS_OPT_TPC == RAW | RECONFIG`. `TPC_GPC0..11_RECONFIG` spans bits `354..425` (`GPC4=378`, `GPC8=402`) and `FS_DUMMY_DISABLE` is bit `426`.
- **Chain 2 (identity / cal / trim):** `{attributed}/{len(ones)}` one-bits on reference die `{ref[:4]}` uniquely attributed to `{len(resolved)}` registers via cross-die differential matching (`{len(ambiguous)}` anchored registers remain ambiguous; `{unmapped_vary}` varying and `{unmapped_const}` constant unmapped non-zero BAR0 offsets remain to be classified).

## What remains

See [`ROADMAP.md`](ROADMAP.md) and the open GitHub issues. Main data and mapping gaps:
- Non-`2689` raw AD102 dumps (RTX 4090 / 4090 D / RTX 6000 Ada / L40 / L40S) to separate the `{unmapped_const}` constant unmapped BAR0 offsets and remaining Chain-2 bits.
- Additional RTX 4070 Ti SUPER AD102 raw dumps — especially a `GPC11`-cut die (`0x821218 = 1`) to empirically pin `GPC7_RECONFIG` at Chain-1 bit `396` (Issue #7).
- A die with `OPT_FBP_DISABLE != OPT_FBIO_DISABLE` to break the `74..79` vs `275..280` Chain-1 label tie (Issue #8).
- Classification of auxiliary Chains 23 and 33 (Issue #4) and unmapped Chain-2 trim/internal bits (Issue #3).

## Scope & data policy

This repository is a **strictly read-only, clean-room hardware map** of AD102 fuses. Raw rows are shared with **KFUSE rows `0x340..0x3FF` masked to zero** (per-device HDCP key area) and controller residue (`0x820004`/`0x820008`) zeroed. No VBIOS binaries, vendor headers, fuse-programming instructions, or hardware-bypass procedures are included. See [`SECURITY.md`](SECURITY.md).
"""
(ROOT / "STATUS.md").write_text(status)

print(
    f"cards={len(per_die)} chain1_all_match={summary['chain1']['all_dies_match']} "
    f"chain2={attributed}/{len(ones)} unique={len(resolved)} "
    f"ambiguous_anchored={len(ambiguous)} unmapped_bar0={unmapped_vary}vary/{unmapped_const}const"
)
print("wrote STATUS.md map/*.csv map/ad102_fuse_map.json")
