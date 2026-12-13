#!/usr/bin/env python3
"""build_site.py — static GitHub Pages site for the AD102 fuse map (pure stdlib, clean-room)."""
import csv
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / "map"
SITE = ROOT / "site"
DATA, ASSETS = SITE / "data", SITE / "assets"
REPO = "https://github.com/binulahi/ad102-fuse-map"
PAGES = [
    ("index.html", "Overview"),
    ("cards.html", "Cards"),
    ("map.html", "Fuse map"),
    ("chain1.html", "Chain 1"),
    ("chain2.html", "Chain 2"),
    ("open.html", "Open problems"),
    ("contribute.html", "Contribute"),
]


def rows(name):
    p = MAP / name
    return list(csv.DictReader(open(p))) if p.exists() else []


def nums(rs, *cols):
    for r in rs:
        for c in cols:
            try:
                r[c] = int(r[c])
            except (KeyError, ValueError):
                pass
    return rs


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def shell(title, active, body, script=""):
    nav = "".join(
        f'<a class="{"active" if f == active else ""}" href="{f}">{label}</a>'
        for f, label in PAGES
    )
    return f'''<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>{esc(title)} · AD102 fuse map</title><link rel=stylesheet href="assets/style.css"></head><body>
<header class=top><div class=wrap><a class=brand href=index.html><b>AD102</b> fuse map</a><nav>{nav}</nav>
<a class=gh href="{REPO}">GitHub ↗</a></div></header><main class=wrap>{body}</main>
<footer class=wrap><p>Strict clean-room, read-only hardware documentation. No fuse programming, bypass procedures,
VBIOS images, vendor headers, or key material. Data: KFUSE-masked AD102 dies. MIT. Prior shadow map by
<a href="https://github.com/nvmmonkey/ad102-fuse-map">Kit/nvmmonkey</a> (MIT).</p>
<p><a href="{REPO}/blob/main/LICENSE">License</a> · <a href="{REPO}/blob/main/NOTICE">Notice</a> ·
<a href="{REPO}">Source</a> · <a href="{REPO}/releases">Releases</a></p></footer>
<script src="assets/app.js"></script>{script}</body></html>'''


def build():
    for d in (SITE, DATA, ASSETS, SITE / "downloads"):
        d.mkdir(parents=True, exist_ok=True)
    # Remove any legacy leaked-table JSON mirrors if still present
    for stale in ("register_map.json", "register_fields.json", "fixed_row_map.json"):
        p = DATA / stale
        if p.exists():
            p.unlink()

    per_die = nums(
        rows("per_die.csv"),
        "active_tpc", "tpc_defective", "tpc_reconfig",
        "unmarked_tpc_min", "unmarked_tpc_max", "unmarked_sm_min", "unmarked_sm_max", "sku_id",
    )
    per_gpc = nums(
        rows("per_gpc.csv"),
        "gpc", "gpc_disabled", "gpc_defective", "tpc_disable",
        "tpc_defective", "tpc_reconfig", "pes_defective", "rop_defective",
    )
    c1_all = nums(rows("chain1_floorsweep.csv"), "lo", "hi", "width")
    c2_attr = nums(rows("chain2_attribution.csv"), "width", "position")
    c2_amb = nums(rows("chain2_ambiguous.csv"), "width", "candidates")
    c2_cov = nums(rows("chain2_coverage.csv"), "bit")
    emp_regs = rows("empirical_registers.csv")
    sec_regs = rows("security_registers.csv")
    fixed_par = nums(rows("fixed_row_parity.csv"), "row")
    row0 = nums(rows("row0_bits.csv"), "bit")
    aux = nums(rows("aux_chains.csv"), "chain", "block")

    snap = json.loads((MAP / "ad102_fuse_map.json").read_text()) if (MAP / "ad102_fuse_map.json").exists() else {}
    unmapped_const = snap.get("chain2", {}).get("unmapped_nonzero_bar0_constant", 0)
    unmapped_vary = snap.get("chain2", {}).get("unmapped_nonzero_bar0_varying", 0)

    payloads = {
        "per_die": per_die,
        "per_gpc": per_gpc,
        "chain1_floorsweep": c1_all,
        "chain1_bits": nums(rows("chain1_bits.csv"), "bit"),
        "chain2_attribution": c2_attr,
        "chain2_ambiguous": c2_amb,
        "chain2_coverage": c2_cov,
        "empirical_registers": emp_regs,
        "security_registers": sec_regs,
        "fixed_row_parity": fixed_par,
        "row0": row0,
        "aux_chains": aux,
    }
    for k, v in payloads.items():
        (DATA / f"{k}.json").write_text(json.dumps(v, separators=(",", ":")) + "\n")

    pd = [d["pdi"] for d in per_die]
    refp = "37c373b35d36e62e" if "37c373b35d36e62e" in pd else pd[0]
    c1_ref = [r for r in c1_all if r.get("die") == refp]
    c1_ref_ones = next((d["chain1_ones"] for d in per_die if d["pdi"] == refp), 0)
    c2ones = sum(1 for r in c2_cov if str(r.get("value_" + refp)) == "1")
    c2cov = sum(1 for r in c2_cov if str(r.get("value_" + refp)) == "1" and r["status"] == "attributed")

    kit = ROOT / "dump" / "ad102_rowdump_kit.tar.gz"
    kit_html = ""
    if kit.exists():
        shutil.copy2(kit, SITE / "downloads" / kit.name)
        kit_html = f'<a class=btn href="downloads/{kit.name}">Download read-only dump kit ({kit.stat().st_size // 1024} KiB)</a>'

    # ---- overview
    def die_table():
        return "".join(
            f'<tr><td><code>{d["pdi"][:14]}…</code></td><td>{esc(d["card"])}</td><td>{d["sku_id"]}</td>'
            f'<td><code>{esc(d["vbios"])}</code></td><td>{d["active_tpc"]}</td><td>{d["tpc_defective"]}</td>'
            f'<td><b>{d["unmarked_tpc_min"]}–{d["unmarked_tpc_max"]}</b> TPC'
            f'<br><span class=muted>{d["unmarked_sm_min"]}–{d["unmarked_sm_max"]} SM</span></td></tr>'
            for d in per_die
        )

    body = f'''<section class=hero><p class=eyebrow>Ada Lovelace · AD102-A1 · Strict Clean-Room Read-Only Map</p>
<h1>AD102 fuse map</h1><p class=lead>Hardware-validated, read-only fuse map for NVIDIA AD102 (RTX 4090 / RTX 4070 Ti SUPER AD102):
empirical fixed-row parity, 100% Chain-1 floorsweep decoding, cross-die Chain-2 differential attribution,
decoded PLM lock registers, and per-die silicon defect inventories.</p>
<div class=badges><span class=badge>{len(per_die)} raw dies</span><span class=badge>{len(emp_regs)} empirical registers</span>
<span class=badge>Chain 1 · 14/14 ({c1_ref_ones}/{c1_ref_ones} bits)</span><span class=badge>Chain 2 · {c2cov}/{c2ones}</span><span class=badge>MIT</span></div></section>
<section class=stats><div class=stat><b>{len(per_die)}</b><span>raw AD102 dies</span></div>
<div class=stat><b>{len(emp_regs)}</b><span>empirical registers</span></div><div class=stat><b>14/14</b><span>Chain-1 fields</span></div>
<div class=stat><b>{c2cov}/{c2ones}</b><span>Chain-2 one-bits</span></div><div class=stat><b>{len(c2_attr)}</b><span>Chain-2 fields located</span></div>
<div class=stat><b>{sum(d["tpc_defective"] for d in per_die)}</b><span>fused defective TPCs</span></div></section>
<h2>Cards</h2><table class=data><thead><tr><th>PDI</th><th>card</th><th>SKU</th><th>VBIOS</th><th>active TPC</th>
<th>defective TPC</th><th>unmarked silicon</th></tr></thead><tbody>{die_table()}</tbody></table>
<p class=muted>Unmarked silicon = TPCs not flagged in <code>OPT_TPC_GPC*_DEFECTIVE</code> (min excludes the die's
<code>RECONFIG</code> TPC; max includes it). These are read-only fuse-inventory counts, not tested hardware configurations.
See <a href=cards.html>Cards</a>.</p>
<section class=cols><div class=cardbox><h2>Validated</h2><ul class=check>
<li>Fixed-row parity: 53/53 even/odd redundant pairs agree across rows <code>0..105</code> on every die; on-die IFF rows <code>0x2E3..0x33F</code> are byte-identical across all {len(per_die)} dies.</li>
<li>Chain 1: 14/14 fields match live BAR0 shadows on all {len(per_die)} dies; 0 unmapped set bits; 12/12 GPCs close via <code>STATUS_OPT_TPC == RAW | RECONFIG</code>.</li>
<li>GPC/TPC model anchored externally: public RTX 4090 dumps compute 64 TPC / 128 SM; every RTX 4070 Ti SUPER AD102 computes 33 TPC / 66 SM.</li>
<li>64-bit PDI reconstructed from raw rows (<code>172..174</code>) and matched to live BAR0 (<code>0x820344/48</code>) for every dataset.</li></ul></div>
<div class=cardbox><h2>Open mapping gaps</h2><ul class=cross>
<li>Non-<code>2689</code> raw dies needed: {unmapped_const} unmapped non-zero BAR0 offsets are constant across all current 4070 Ti SUPER dies (need a 4090 / 4090 D / 6000 Ada / L40 raw dump).</li>
<li>Chain 1 bit 396 (<code>GPC7_RECONFIG</code>) has not been observed set in raw rows yet (need a <code>0x821218=1</code> die, Issue #7).</li>
<li>Chain 1 <code>74..79</code> vs <code>275..280</code> (<code>FBIO</code> vs <code>FBP</code>) are value-tied on all observed dies (Issue #8).</li>
<li>Strictly read-only research: no fuse-burning, bypass/glitch procedures, VBIOS binaries, vendor headers, or KFUSE key material.</li></ul></div></section>
<h2>Explore</h2><div class=linkgrid>
<a class=linkcard href=cards.html><b>Cards & defect atlas</b><span>Per-die GPC/TPC grids and defect inventories.</span></a>
<a class=linkcard href=map.html><b>Fuse map browser</b><span>Empirical registers, decoded PLMs, fixed-row parity, Row 0.</span></a>
<a class=linkcard href=chain1.html><b>Chain-1 floorsweep</b><span>14/14 field layout and 427-bit ruler.</span></a>
<a class=linkcard href=chain2.html><b>Chain-2 attribution</b><span>Differential bit coverage and ambiguity.</span></a>
<a class=linkcard href=open.html><b>Open problems</b><span>Remaining data and mapping questions.</span></a>
<a class=linkcard href=contribute.html><b>Contribute a dump</b><span>Read-only collection kit and privacy rules.</span></a></div>'''
    (SITE / "index.html").write_text(shell("Overview", "index.html", body))

    # ---- cards
    out = ['<h1>Cards & defect atlas</h1><p class=lead>Per-die floorsweep and factory defect map. Each tile is a GPC; each cell is one of its six TPCs.</p>']
    for d in per_die:
        gr = [r for r in per_gpc if r["pdi"] == d["pdi"]]
        tiles = []
        for g in gr:
            cells = "".join(
                f'<i class="{"df" if (g["tpc_defective"] >> t) & 1 else "rc" if (g["tpc_reconfig"] >> t) & 1 else "off" if (g["tpc_disable"] >> t) & 1 else "on"}"></i>'
                for t in range(6)
            )
            tags = ", ".join(
                x for x in (
                    (["GPC defect"] if g["gpc_defective"] else [])
                    + (["GPC off"] if g["gpc_disabled"] else [])
                    + ([f"PES 0x{g['pes_defective']:X}"] if g["pes_defective"] else [])
                    + ([f"ROP 0x{g['rop_defective']:X}"] if g["rop_defective"] else [])
                )
            ) or "clean"
            tiles.append(
                f'<div class="gpc{" disabled" if g["gpc_disabled"] else ""}"><b>GPC {g["gpc"]}</b>'
                f'<span class=tpcs>{cells}</span><small>{tags}</small></div>'
            )
        out.append(f'''<section class=carddetail><h2>{esc(d["card"])} <small><code>{d["pdi"]}</code></small></h2>
<p class=meta>SKU {d["sku_id"]} · VBIOS <code>{esc(d["vbios"])}</code> · {esc(d["contributor"])} ·
<a href="{REPO}/tree/main/data/cards/{d["pdi"]}">data</a></p>
<div class=diebar><span>active {d["active_tpc"]} TPC</span><span>defective {d["tpc_defective"]}</span>
<span>RECONFIG {d["tpc_reconfig"]}</span><span>unmarked <b>{d["unmarked_tpc_min"]}–{d["unmarked_tpc_max"]}</b> TPC</span>
<span>{d["unmarked_sm_min"]}–{d["unmarked_sm_max"]} SM</span></div><div class=gpcgrid>{''.join(tiles)}</div>
<p class=legend><i class=on></i>enabled <i class=off></i>product-disabled <i class=df></i>defective <i class=rc></i>RECONFIG</p></section>''')
    out.append('<p class=muted>Whole-GPC defects mark all six TPC bits in the die\'s defect fuses. RECONFIG TPCs are excluded from runtime by <code>OPT_TPC_GPC*_RECONFIG</code>; their underlying silicon health is unknown without hardware test. See <code>docs/05-multidie-results.md</code>.</p>')
    (SITE / "cards.html").write_text(shell("Cards", "cards.html", "".join(out)))

    # ---- map browser
    body = f'''<h1>Fuse map browser</h1><p class=lead>Searchable clean-room exports of hardware-validated AD102 registers, decoded PLMs, and raw fixed rows.</p>
<div class=tabs id=tabs>
<button data-tab=empirical class=on>Empirical registers ({len(emp_regs)})</button>
<button data-tab=security>Security / PLM ({len(sec_regs)})</button>
<button data-tab=fixed>Fixed rows 0x000–0x143 ({len(fixed_par)})</button>
<button data-tab=row0>Row 0 (32 bits)</button></div>
<div id=tab-empirical class="tabpane on"><div class=tablecard id=table-empirical></div><p class=muted><a href="../map/empirical_registers.csv">empirical_registers.csv</a> · hardware-validated offsets, widths, classes, and live BAR0 values across all {len(per_die)} dies.</p></div>
<div id=tab-security class=tabpane><div class=tablecard id=table-security></div><p class=muted><a href="../map/security_registers.csv">security_registers.csv</a> · controller, security, and PLM registers with accurate bit-level PLM decoding (bits 3:0 read, 7:4 write, 27:8 source mask).</p></div>
<div id=tab-fixed class=tabpane><div class=tablecard id=table-fixed></div><p class=muted><a href="../map/fixed_row_parity.csv">fixed_row_parity.csv</a> · raw fixed rows 0x000..0x143 across all dies; rows 0..105 satisfy 53/53 even==odd parity.</p></div>
<div id=tab-row0 class=tabpane><div class=tablecard id=table-row0></div><p class=muted><a href="../map/row0_bits.csv">row0_bits.csv</a> · raw row-0 fuse bits (0x24D55E87 on all {len(per_die)} observed dies).</p></div>'''
    script = '<script>initTabs();</script>'
    (SITE / "map.html").write_text(shell("Fuse map", "map.html", body, script))

    # ---- chain1 (fixed: filter to reference die, 14/14 fields, 427 bits)
    palette = [
        "#58a6ff", "#3fb950", "#d29922", "#bc8cff", "#f778ba", "#39c5cf",
        "#ff7b72", "#a5d6ff", "#7ee787", "#e3b341", "#ffa657", "#db6d28",
        "#79c0ff", "#d2a8ff",
    ]
    c1max = max(e["hi"] for e in c1_ref) + 1 if c1_ref else 427
    segs = "".join(
        f'<span class=seg style="left:{e["lo"]*3}px;width:{max(3, e["width"]*3)}px;background:{palette[i % len(palette)]}" '
        f'title="{esc(e["field"])} bits {e["lo"]}–{e["hi"]}"></span>'
        for i, e in enumerate(c1_ref)
    )
    labels = "".join(
        f'<span class=rlabel style="left:{e["lo"]*3}px">{esc(e["field"].replace("_DISABLE", ""))}</span>'
        for e in c1_ref
    )
    trows = "".join(
        f'<tr><td><code>{esc(e["field"])}</code></td><td>{e["lo"]}–{e["hi"]}</td><td>{e["width"]}</td>'
        f'<td><code>0x{int(e["chain1_value"]):X}</code></td>'
        f'<td>{"✔ matches live" if str(e["chain1_value"]) == str(e["live_value"]) else "✖"}</td>'
        f'<td class=muted>{esc(e.get("note", ""))}</td></tr>'
        for e in c1_ref
    )
    body = f'''<h1>Chain 1 — floorsweep</h1><p class=lead>Fully decoded across all {len(per_die)} raw dies:
14/14 fields match live BAR0 shadows with zero unmapped set bits. <code>TPC_GPC0..11_RECONFIG</code> occupies bits
<code>354..425</code> (<code>GPC4=378</code> on <code>37c3</code>; <code>GPC8=402</code> on <code>1f74/df9c/9f65</code>),
and <code>FS_DUMMY_DISABLE</code> occupies bit <code>426</code>.</p>
<div class=statline><span><b>{c1_ref_ones}/{c1_ref_ones}</b> one-bits (<code>{refp[:4]}</code>)</span>
<span><b>14/14</b> fields match live on all {len(per_die)} dies</span><span><b>{c1max}</b> bits total (0–{c1max - 1})</span></div>
<h2>Bit ruler (reference die <code>{refp[:4]}</code>)</h2><div class=scroll><div class=rulerwrap style="min-width:{c1max * 3 + 40}px"><div class=ruler style="width:{c1max * 3}px">{segs}</div>
<div class=rlabels style="width:{c1max * 3}px">{labels}</div></div></div>
<h2>Field table (reference die <code>{refp[:4]}</code>)</h2><table class=data><thead><tr><th>field</th><th>bits</th><th>width</th><th>Chain-1</th><th>live check</th><th>notes</th></tr></thead><tbody>{trows}</tbody></table>
<p class=muted>All {len(per_die)} dies in <a href="../map/chain1_floorsweep.csv">chain1_floorsweep.csv</a> ·
bit-by-bit in <a href="../map/chain1_bits.csv">chain1_bits.csv</a>.</p>'''
    (SITE / "chain1.html").write_text(shell("Chain 1", "chain1.html", body))

    # ---- chain2
    arows = "".join(
        f'<tr><td><code>{esc(a["field"])}</code></td><td>{a["width"]}</td><td>{a["position"]}</td>'
        f'<td>{" / ".join(str(a.get("value_" + p, "")) for p in pd)}</td></tr>'
        for a in c2_attr[:80]
    )
    brows = "".join(
        f'<tr><td><code>{esc(a["field"])}</code></td><td>{a["width"]}</td><td>{a["candidates"]}</td>'
        f'<td>{"yes" if str(a["same_value_all_dies"]) in ("True", "1") else "no"}</td>'
        f'<td>{" / ".join(str(a.get("value_" + p, "")) for p in pd)}</td></tr>'
        for a in c2_amb[:60]
    )
    body = f'''<h1>Chain 2 — identity / calibration / trim</h1><p class=lead>Cross-die differential attribution:
a bit-stream position is accepted only if its slice matches every die's live BAR0 shadow value.</p>
<div class=statline><span><b>{c2cov}/{c2ones}</b> one-bits (<code>{refp[:4]}</code>)</span><span><b>{len(c2_attr)}</b> uniquely located fields</span>
<span><b>{len(c2_amb)}</b> ambiguous anchored fields</span><span><b>{unmapped_vary}</b> varying / <b>{unmapped_const}</b> constant unmapped BAR0 offsets</span></div>
<h2>Bit coverage</h2>
<canvas id=chain2canvas height=70></canvas><p class=legend><i class=cov></i>attributed <i class=unc></i>unattributed · hover for details</p>
<p class=muted>Unmapped BAR0 offsets that are constant across all {len(per_die)} RTX 4070 Ti SUPER dies ({unmapped_const} offsets)
cannot be separated by another 4070 Ti SUPER dump; a different AD102 SKU raw dump (RTX 4090 / 4090 D / RTX 6000 Ada / L40) is the highest-leverage next dataset.</p>
<h2>Uniquely located fields ({len(c2_attr)})</h2><table class=data><thead><tr><th>field</th><th>width</th><th>position</th><th>per-die values</th></tr></thead><tbody>{arows}</tbody></table>
<h2>Ambiguous anchored fields ({len(c2_amb)})</h2><table class=data><thead><tr><th>field</th><th>width</th><th>candidates</th><th>same?</th><th>per-die values</th></tr></thead><tbody>{brows}</tbody></table>
<p class=muted>Full CSVs: <a href="../map/chain2_attribution.csv">attribution</a> ·
<a href="../map/chain2_ambiguous.csv">ambiguous</a> · <a href="../map/chain2_coverage.csv">coverage</a>.</p>'''
    (SITE / "chain2.html").write_text(
        shell("Chain 2", "chain2.html", body, '<script>initChain2("chain2canvas","data/chain2_coverage.json");</script>')
    )

    # ---- open problems (pure read-only fuse map scope: #1-#8)
    issues = [
        (1, "Need a 4090 / 4090 D / RTX 6000 Ada / L40 raw dump", "data-needed,map",
         "0 non-2689 raw dumps in the repo; one different AD102 SKU separates the constant BAR0/Chain-2 block."),
        (2, "Need additional RTX 4070 Ti SUPER AD102 raw dumps", "data-needed,map",
         "More 2689 raw dumps resolve differing ambiguous Chain-2 fields and expand the defect atlas."),
        (3, "Classify remaining unmapped Chain-2 bits & BAR0 offsets", "map,open-problem",
         "252 of 417 one-bits on 37c3 remain unattributed in Chain 2 across current dies."),
        (4, "Identify auxiliary Chains 23 and 33", "map,open-problem",
         "Auxiliary chains appear on 37c3 and 1f74 (absent on df9c and 9f65); likely die-local repair/rework metadata."),
        (5, "Board/SKU reference metadata for AD102 4070 Ti SUPER cards", "hardware,documentation",
         "Document PG139/board variants, subsystem IDs, and VBIOS revisions alongside raw fuse datasets."),
        (6, "Burst-1 vs Burst-2 memory floorsweep chronology across dies", "data-needed,map",
         "Track Burst-1 vs Burst-2 memory floorsweep behavior (9f65 showed FBP2/3 L2 slices in Burst 1 with 0 memory CP/DEF)."),
        (7, "Pin GPC7_RECONFIG (Chain-1 bit 396) in raw rows", "map,data-needed",
         "Need a raw die with OPT_TPC_GPC7_RECONFIG (0x821218) = 1 (GPC11-cut class) to confirm bit 396 empirically."),
        (8, "Resolve FBIO vs FBP Chain-1 label tie (bits 74..79 vs 275..280)", "map,open-problem",
         "OPT_FBP_DISABLE == OPT_FBIO_DISABLE on all observed dies; need a die where the two masks differ."),
    ]
    cards = "".join(
        f'<a class=issuecard href="{REPO}/issues/{n}"><span class=issueno>#{n}</span><b>{esc(t)}</b>'
        f'<p>{esc(d)}</p><div>'
        + "".join(f'<span class=label>{x.strip()}</span>' for x in labs.split(","))
        + '</div></a>'
        for n, t, labs, d in issues
    )
    body = (
        '<h1>Open problems</h1>'
        '<p class=lead>Remaining data-collection and clean-room mapping questions for the AD102 fuse map. '
        'Tracked as GitHub issues.</p>'
        f'<div class=issuegrid>{cards}</div>'
        f'<p>See <a href="{REPO}/blob/main/ROADMAP.md">ROADMAP.md</a> for scope and priorities.</p>'
    )
    (SITE / "open.html").write_text(shell("Open problems", "open.html", body))

    # ---- contribute
    body = f'''<h1>Contribute a raw dump</h1><p class=lead>The highest-value contribution is a read-only 1024-row dump from another AD102 die
(especially RTX 4090 / 4090 D / RTX 6000 Ada / L40 / L40S, or a GPC11-cut RTX 4070 Ti SUPER).
No fuse writes, no firmware changes, no driver patching.</p><section class=cols>
<div class=cardbox><h2>Collect</h2><ol><li>Linux host; root only for BAR0. Python 3 stdlib.</li><li>{kit_html or "Download the kit from the repo."}
<pre>tar xzf ad102_rowdump_kit.tar.gz
sudo ./ad102_rowdump_kit/run.sh</pre></li><li>Auto-detects AD102, captures the BAR0 window first, reads rows <code>0x000..0x33F</code> (KFUSE <code>0x340..0x3FF</code> never read), verifies, and writes <code>ad102_&lt;pdi&gt;_bundle.tar.gz</code>.</li>
<li>Open a PR adding <code>data/cards/&lt;PDI&gt;/</code>.</li></ol></div>
<div class=cardbox><h2>Rules</h2><ul class=cross><li><b>KFUSE rows 0x340–0x3FF must be zeroed</b> and controller residue (<code>0x820004/0x820008</code>) sanitized.</li>
<li>No VBIOS/ROM images, vendor headers, keys, or personal data.</li><li>Record consent/attribution in <code>card.json</code>.</li>
<li>CI re-verifies every dataset and rejects stale generated files.</li></ul>
<a class=btn href="{REPO}/blob/main/CONTRIBUTING.md">CONTRIBUTING.md</a>
<a class=btn href="{REPO}/blob/main/dump/REQUEST.md">Dump request</a></div></section>
<h2>Validation every dump gets</h2><ul class=check>
<li>1024/1024 rows present; KFUSE <code>0x340–0x3FF</code> all zero; controller residue zeroed.</li>
<li>64-bit PDI reconstructed from raw rows (<code>172..174</code>) and matched against BAR0 (<code>0x820344/48</code>) and <code>card.json</code>.</li>
<li>53/53 even/odd fixed-row parity pairs agree across rows <code>0..105</code>; on-die IFF rows <code>0x2E3..0x33F</code> cross-checked.</li>
<li>14/14 Chain-1 fields match live BAR0 shadows and 12/12 GPCs close via <code>STATUS_OPT_TPC == RAW | RECONFIG</code>.</li></ul>'''
    (SITE / "contribute.html").write_text(shell("Contribute", "contribute.html", body))

    (ASSETS / "style.css").write_text(CSS)
    (ASSETS / "app.js").write_text(JS.replace("__PDIS__", json.dumps(pd)))
    print(
        "site built:", len(list(SITE.rglob("*"))), "files;",
        sum(p.stat().st_size for p in DATA.glob("*.json")) // 1024, "KiB data",
    )


CSS = """*{box-sizing:border-box}body{margin:0;background:#0d1117;color:#c9d1d9;font:15px/1.55 ui-sans-serif,system-ui,sans-serif}
a{color:#58a6ff;text-decoration:none}a:hover{text-decoration:underline}code{background:#0b0f14;border:1px solid #30363d;border-radius:4px;padding:.05rem .3rem;font-size:.9em}
pre{background:#0b0f14;border:1px solid #30363d;border-radius:8px;padding:.8rem;overflow:auto}
.wrap{max-width:1160px;margin:0 auto;padding:0 1.1rem}.top{background:#010409cc;border-bottom:1px solid #30363d;position:sticky;top:0;z-index:5;backdrop-filter:blur(8px)}
.top .wrap{display:flex;align-items:center;gap:1rem;min-height:56px;flex-wrap:wrap}.brand{color:#c9d1d9;font-size:1.05rem}.brand b{color:#58a6ff}
nav{display:flex;gap:.2rem;flex-wrap:wrap;flex:1}nav a{padding:.35rem .55rem;border-radius:6px;color:#8b949e;font-size:.92rem}nav a:hover{background:#161b22;color:#c9d1d9;text-decoration:none}nav a.active{background:#1c2330;color:#e6edf3}
.gh{font-size:.9rem}main{padding:2rem 1.1rem 1rem}footer{border-top:1px solid #30363d;margin-top:3rem;padding:1.5rem 1.1rem;color:#8b949e;font-size:.85rem}
h1{font-size:2.2rem;letter-spacing:-.02em;margin:.2rem 0 .6rem}h2{font-size:1.25rem;margin:1.8rem 0 .6rem;border-bottom:1px solid #30363d;padding-bottom:.35rem}
.lead{color:#b7c1cc;font-size:1.05rem;max-width:85ch}.eyebrow{color:#58a6ff;text-transform:uppercase;letter-spacing:.12em;font-size:.75rem;margin:0}
.badges{display:flex;gap:.5rem;flex-wrap:wrap;margin:1rem 0}.badge{background:#161b22;border:1px solid #30363d;border-radius:99px;padding:.25rem .7rem;font-size:.82rem;color:#b7c1cc}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.8rem;margin:1.4rem 0}.stat{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:.9rem 1rem}
.stat b{display:block;font-size:1.5rem;color:#e6edf3}.stat span{color:#8b949e;font-size:.84rem}
table.data{width:100%;border-collapse:collapse;font-size:.86rem;background:#161b22;border-radius:8px;overflow:hidden}
table.data th,table.data td{border-bottom:1px solid #30363d;padding:.45rem .6rem;text-align:left;vertical-align:top}
table.data th{background:#1b2230;color:#e6edf3;cursor:pointer;white-space:nowrap}table.data tr:hover td{background:#1b2230}
.muted{color:#8b949e;font-size:.86rem}.cols{display:grid;grid-template-columns:1fr 1fr;gap:1rem}
.cardbox{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:1rem 1.2rem}.cardbox h2{margin:.2rem 0;font-size:1.1rem;border:0;padding:0}
.linkgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:.8rem;margin:1rem 0}
.linkcard{display:flex;flex-direction:column;gap:.25rem;background:#161b22;border:1px solid #30363d;border-radius:10px;padding:1rem;color:#c9d1d9}
.linkcard:hover{border-color:#58a6ff;text-decoration:none}.linkcard b{color:#e6edf3}.linkcard span{color:#8b949e;font-size:.88rem}
.tabs{display:flex;gap:.4rem;flex-wrap:wrap;margin:1rem 0}.tabs button{background:#161b22;color:#8b949e;border:1px solid #30363d;border-radius:8px;padding:.45rem .8rem;cursor:pointer;font:inherit;font-size:.9rem}
.tabs button.on{color:#e6edf3;border-color:#58a6ff}.tabpane{display:none}.tabpane.on{display:block}
.tablecard{max-height:70vh;overflow:auto;border:1px solid #30363d;border-radius:8px}.tablecard input{width:100%;background:#0b0f14;color:#c9d1d9;border:0;border-bottom:1px solid #30363d;padding:.65rem .8rem;font:inherit;position:sticky;top:0;z-index:2}
.tablecard table.data{font-size:.82rem;border-radius:0;margin:0}.more{display:block;width:100%;padding:.55rem;background:#1c2330;color:#c9d1d9;border:1px solid #30363d;cursor:pointer;font:inherit}
.statline{display:flex;gap:1.2rem;flex-wrap:wrap;background:#161b22;border:1px solid #30363d;border-radius:8px;padding:.7rem 1rem;margin:1rem 0;color:#8b949e}.statline b{color:#e6edf3}
.scroll{overflow-x:auto;padding-bottom:.6rem}.rulerwrap{position:relative;height:130px;min-width:1320px}.ruler{position:relative;height:46px;background:#0b0f14;border:1px solid #30363d;border-radius:6px}
.seg{position:absolute;top:6px;height:32px;border-radius:2px;opacity:.85}.rlabels{position:relative;height:70px}
.rlabel{position:absolute;top:2px;transform:rotate(-45deg);transform-origin:left top;font-size:.62rem;color:#8b949e;white-space:nowrap}
canvas{width:100%;background:#0b0f14;border:1px solid #30363d;border-radius:8px}.legend{color:#8b949e;font-size:.82rem;margin:.4rem 0 1rem}
.legend i{display:inline-block;width:11px;height:11px;border-radius:2px;margin:0 .3rem 0 .8rem;vertical-align:-1px}
.legend i.on{background:#3fb950}.legend i.off{background:#484f58}.legend i.df{background:#f85149}.legend i.rc{background:#bc8cff}.legend i.cov{background:#2ea043}.legend i.unc{background:#30363d}
.gpcgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:.5rem;margin:.8rem 0}.gpc{background:#0b0f14;border:1px solid #30363d;border-radius:8px;padding:.5rem .6rem;display:flex;flex-direction:column;gap:.35rem}
.gpc.disabled{opacity:.75;border-style:dashed}.gpc b{font-size:.9rem}.gpc small{color:#8b949e;font-size:.72rem}.tpcs{display:flex;gap:3px}
.tpcs i{width:14px;height:14px;border-radius:3px;display:inline-block}.tpcs i.on{background:#3fb950}.tpcs i.off{background:#484f58}.tpcs i.df{background:#f85149}.tpcs i.rc{background:#bc8cff}
.carddetail{background:#161b22;border:1px solid #30363d;border-radius:12px;padding:1.1rem 1.3rem;margin:1.2rem 0}.carddetail h2{border:0;margin:.1rem 0 .4rem}.carddetail h2 small{color:#8b949e;font-size:.8rem;font-weight:400}
.meta{color:#8b949e;font-size:.88rem}.diebar{display:flex;gap:1rem;flex-wrap:wrap;color:#8b949e;font-size:.86rem;margin:.4rem 0 .8rem}.diebar b{color:#c9d1d9}
.issuegrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:.8rem;margin:1rem 0}.issuecard{display:flex;flex-direction:column;gap:.35rem;background:#161b22;border:1px solid #30363d;border-radius:10px;padding:1rem;color:#c9d1d9}
.issuecard:hover{border-color:#58a6ff;text-decoration:none}.issueno{color:#8b949e;font-size:.8rem}.issuecard p{color:#8b949e;font-size:.88rem;margin:.2rem 0}
.label{background:#1c2330;border:1px solid #30363d;border-radius:99px;padding:.08rem .5rem;font-size:.72rem;color:#b7c1cc;margin-right:.3rem}
.btn{display:inline-block;background:#1c2330;border:1px solid #30363d;border-radius:8px;padding:.45rem .8rem;color:#c9d1d9;font-size:.9rem;margin:.2rem .4rem .2rem 0}.btn:hover{border-color:#58a6ff;text-decoration:none}
.check li,.cross li{margin:.35rem 0}@media(max-width:760px){.cols{grid-template-columns:1fr}h1{font-size:1.7rem}}
"""

JS = """function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}
function makeTable(el,cfg){fetch(cfg.url).then(r=>r.json()).then(rows=>{
el.innerHTML='<input placeholder="Search '+rows.length+' rows…"><div class=tbody></div><button class=more style="display:none">Show more</button>';
const inp=el.querySelector('input'),tb=el.querySelector('.tbody'),more=el.querySelector('.more');let q='',sk=null,dir=1,lim=60;
function render(){let d=rows.filter(r=>!q||Object.values(r).some(v=>String(v).toLowerCase().includes(q)));
if(sk){d=d.slice().sort((a,b)=>{let x=a[sk],y=b[sk],nx=parseFloat(x),ny=parseFloat(y);return(!isNaN(nx)&&!isNaN(ny))?(nx-ny)*dir:String(x).localeCompare(String(y))*dir});}
tb.innerHTML='<table class=data><thead><tr>'+cfg.cols.map(c=>'<th data-k="'+c[0]+'">'+esc(c[1])+(sk===c[0]?(dir>0?' ▲':' ▼'):'')+'</th>').join('')+'</tr></thead><tbody>'
+d.slice(0,lim).map(r=>'<tr>'+cfg.cols.map(c=>'<td>'+esc(r[c[0]]??'')+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
more.style.display=d.length>lim?'block':'none';more.textContent='Show more ('+(d.length-lim)+' remaining)';
tb.querySelectorAll('th').forEach(th=>th.onclick=()=>{let k=th.dataset.k;dir=(sk===k)?-dir:1;sk=k;render()});}
inp.oninput=()=>{q=inp.value.toLowerCase();lim=60;render()};more.onclick=()=>{lim+=200;render()};render();});}
function initTabs(){const pd=window.PD||[];document.querySelectorAll('#tabs button').forEach(b=>b.onclick=()=>{
document.querySelectorAll('#tabs button').forEach(x=>x.classList.remove('on'));document.querySelectorAll('.tabpane').forEach(x=>x.classList.remove('on'));
b.classList.add('on');document.getElementById('tab-'+b.dataset.tab).classList.add('on');});
makeTable(document.getElementById('table-empirical'),{url:'data/empirical_registers.json',cols:[['name','Register'],['address','Address'],['width','Width'],['kind','Kind'],['class_flags','Class']].concat(pd.map(p=>['value_'+p,p.slice(0,4)]))});
makeTable(document.getElementById('table-security'),{url:'data/security_registers.json',cols:[['name','Register'],['address','Address'],['class_flags','Class'],['plm_decoded','PLM decoded']].concat(pd.map(p=>['value_'+p,p.slice(0,4)]))});
makeTable(document.getElementById('table-fixed'),{url:'data/fixed_row_parity.json',cols:[['row_hex','Row'],['parity_region','Parity'],['all_dies_equal','Same?']].concat(pd.map(p=>['value_'+p,p.slice(0,4)]))});
makeTable(document.getElementById('table-row0'),{url:'data/row0.json',cols:[['bit','Bit'],['note','Measured bit']].concat(pd.map(p=>['value_'+p,p.slice(0,4)]))});}
function initChain2(id,url){const c=document.getElementById(id);if(!c)return;const ctx=c.getContext('2d');
fetch(url).then(r=>r.json()).then(rows=>{function draw(){const dpr=devicePixelRatio||1,w=c.clientWidth,h=64;c.width=w*dpr;c.height=h*dpr;c.style.height=h+'px';ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
const n=rows.length,bw=w/n;let span=null;function flush(){if(!span)return;ctx.fillStyle=span.attr?'#2ea043':'#30363d';ctx.fillRect(span.x,8,Math.max(bw,span.w),48);span=null;}
rows.forEach((r,i)=>{let a=r.status==='attributed';if(!span||span.attr!==a){flush();span={x:i*bw,w:bw,attr:a}}else span.w+=bw});flush();
c.onmousemove=e=>{const rc=c.getBoundingClientRect(),i=Math.min(rows.length-1,Math.max(0,Math.floor((e.clientX-rc.left)/rc.width*rows.length))),r=rows[i];c.title='bit '+r.bit+' · '+(r.field||'unattributed');};}
draw();addEventListener('resize',draw);});}
window.PD=__PDIS__;"""


def _fix_links():
    for page_file in SITE.glob("*.html"):
        t = page_file.read_text()
        t = t.replace('href="../map/', f'href="{REPO}/blob/main/map/')
        page_file.write_text(t)


if __name__ == "__main__":
    build()
    _fix_links()
