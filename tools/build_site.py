#!/usr/bin/env python3
"""build_site.py — static GitHub Pages site for the AD102 fuse map (pure stdlib)."""
import csv
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / "map"
SITE = ROOT / "site"
DATA, ASSETS = SITE / "data", SITE / "assets"
REPO = "https://github.com/binulahi/ad102-fuse-map"
PAGES = [("index.html", "Overview"), ("cards.html", "Cards"), ("map.html", "Fuse map"),
         ("chain1.html", "Chain 1"), ("chain2.html", "Chain 2"),
         ("open.html", "Open problems"), ("contribute.html", "Contribute")]


def rows(name):
    p = MAP / name
    return list(csv.DictReader(open(p))) if p.exists() else []


def nums(rs, *cols):
    for r in rs:
        for c in cols:
            try: r[c] = int(r[c])
            except (KeyError, ValueError): pass
    return rs


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def shell(title, active, body, script=""):
    nav = "".join(f'<a class="{"active" if f == active else ""}" href="{f}">{label}</a>' for f, label in PAGES)
    return f'''<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>{esc(title)} · AD102 fuse map</title><link rel=stylesheet href="assets/style.css"></head><body>
<header class=top><div class=wrap><a class=brand href=index.html><b>AD102</b> fuse map</a><nav>{nav}</nav>
<a class=gh href="{REPO}">GitHub ↗</a></div></header><main class=wrap>{body}</main>
<footer class=wrap><p>Read-only research. No fuse programming, glitch procedures, VBIOS images, vendor source or
key material. Data: masked AD102 dies. MIT. Prior shadow map by <a href="https://github.com/nvmmonkey/ad102-fuse-map">Kit/nvmmonkey</a> (MIT).</p>
<p><a href="{REPO}/blob/main/LICENSE">License</a> · <a href="{REPO}/blob/main/NOTICE">Notice</a> ·
<a href="{REPO}">Source</a> · <a href="{REPO}/releases">Releases</a></p></footer>
<script src="assets/app.js"></script>{script}</body></html>'''


def build():
    for d in (SITE, DATA, ASSETS, SITE / "downloads"): d.mkdir(parents=True, exist_ok=True)
    per_die = nums(rows("per_die.csv"), "active_tpc", "tpc_defective", "tpc_reconfig",
                   "healthy_tpc_min", "healthy_tpc_max", "ceiling_sm_min", "ceiling_sm_max", "sku_id")
    per_gpc = nums(rows("per_gpc.csv"), "gpc", "gpc_disabled", "gpc_defective", "tpc_disable",
                   "tpc_defective", "tpc_reconfig", "pes_defective", "rop_defective")
    c1 = nums(rows("chain1_floorsweep.csv"), "lo", "hi", "width")
    c2_attr = nums(rows("chain2_attribution.csv"), "width", "position")
    c2_amb = nums(rows("chain2_ambiguous.csv"), "width", "candidates")
    c2_cov = nums(rows("chain2_coverage.csv"), "bit")
    payloads = {
        "per_die": per_die, "per_gpc": per_gpc,
        "chain1_floorsweep": c1, "chain1_bits": nums(rows("chain1_bits.csv"), "bit"),
        "chain2_attribution": c2_attr, "chain2_ambiguous": c2_amb,
        "chain2_coverage": c2_cov, "register_map": rows("register_map.csv"),
        "register_fields": nums(rows("register_fields.csv"), "hi", "lo", "width"),
        "fixed_row_map": rows("fixed_row_map.csv"), "security_registers": rows("security_registers.csv"),
        "row0": nums(rows("row0_bits.csv"), "bit"), "aux_chains": nums(rows("aux_chains.csv"), "chain", "block"),
    }
    for k, v in payloads.items():
        (DATA / f"{k}.json").write_text(json.dumps(v, separators=(",", ":")) + "\n")
    pd = [d["pdi"] for d in per_die]
    kit = ROOT / "dump" / "ad102_rowdump_kit.tar.gz"
    kit_html = ""
    if kit.exists():
        shutil.copy2(kit, SITE / "downloads" / kit.name)
        kit_html = f'<a class=btn href="downloads/{kit.name}">Download read-only dump kit ({kit.stat().st_size//1024} KiB)</a>'

    # ---- dashboard
    def die_table():
        return "".join(f'<tr><td><code>{d["pdi"][:14]}…</code></td><td>{esc(d["card"])}</td><td>{d["sku_id"]}</td>'
                       f'<td>{d["active_tpc"]}</td><td>{d["tpc_defective"]}</td><td><b>{d["healthy_tpc_min"]}–{d["healthy_tpc_max"]}</b> TPC'
                       f'<br><span class=muted>{d["ceiling_sm_min"]}–{d["ceiling_sm_max"]} SM</span></td></tr>' for d in per_die)
    body = f'''<section class=hero><p class=eyebrow>Ada Lovelace · AD102-A1 · 10de:2689</p>
<h1>AD102 fuse map</h1><p class=lead>Validated read-only fuse map for NVIDIA AD102 (RTX 4090 / RTX 4070 Ti SUPER AD102):
fixed-row map, 100% Chain-1 floorsweep, cross-die Chain-2 attribution, per-die defect atlas and honest unlock ceilings.</p>
<div class=badges><span class=badge>{len(per_die)} dies</span><span class=badge>860 fixed fields validated</span>
<span class=badge>Chain 1 · 115/115</span><span class=badge>Chain 2 · 158/417</span><span class=badge>MIT</span></div></section>
<section class=stats><div class=stat><b>{len(per_die)}</b><span>AD102 dies</span></div>
<div class=stat><b>860</b><span>fixed-row fields</span></div><div class=stat><b>115/115</b><span>Chain-1 bits</span></div>
<div class=stat><b>158/417</b><span>Chain-2 one-bits</span></div><div class=stat><b>46</b><span>Chain-2 fields located</span></div>
<div class=stat><b>{sum(d["tpc_defective"] for d in per_die)}</b><span>fused defective TPCs</span></div></section>
<h2>Cards</h2><table class=data><thead><tr><th>PDI</th><th>card</th><th>SKU</th><th>active TPC</th>
<th>defective TPC</th><th>healthy budget</th></tr></thead><tbody>{die_table()}</tbody></table>
<p class=muted>Healthy budget = fuse-derived TPCs usable after a hypothetical successful unlock, excluding the
die's RECONFIG TPC. 37c3's RECONFIG TPC is proven dead (61, not 62). See <a href=cards.html>Cards</a>.</p>
<section class=cols><div class=cardbox><h2>Validated</h2><ul class=check>
<li>Fixed-row map: 860 fields, 806/806 readable matches per die, 5 known exceptions, 682/682 redundancy copies.</li>
<li>Chain 1: 12/12 mask fields match live on all dies; 115/115 bits.</li>
<li>GPC/TPC model anchored externally: both 4090 dumps compute 64 TPC / 128 SM, every 4070 Ti S 33 TPC / 66 SM.</li>
<li>PDI reconstructed from raw rows for every dataset.</li></ul></div>
<div class=cardbox><h2>Not yet</h2><ul class=cross>
<li>Chain 2: 128 ambiguous fields (112 constant across current dies); need a 4090/4090D/6000 Ada/L40 raw dump.</li>
<li>Ceilings are fuse-derived, not hardware-tested; clean-die RECONFIG health unknown.</li>
<li>RTL gating/glitch truth table, board/power, 24 GB and 4090 VBIOS persistence remain open.</li>
<li>No destructive procedures, keys or vendor source here.</li></ul></div></section>
<h2>Explore</h2><div class=linkgrid>
<a class=linkcard href=cards.html><b>Cards & defect atlas</b><span>GPC/TPC grids, defects, ceilings.</span></a>
<a class=linkcard href=map.html><b>Fuse map browser</b><span>1,554 registers, bitfields, fixed rows, PLMs — searchable.</span></a>
<a class=linkcard href=chain1.html><b>Chain-1 floorsweep</b><span>Field layout and bit ruler.</span></a>
<a class=linkcard href=chain2.html><b>Chain-2 attribution</b><span>Bit coverage and ambiguity.</span></a>
<a class=linkcard href=open.html><b>Open problems</b><span>What data/experiments are missing.</span></a>
<a class=linkcard href=contribute.html><b>Contribute a dump</b><span>Read-only kit and rules.</span></a></div>'''
    (SITE / "index.html").write_text(shell("Overview", "index.html", body))

    # ---- cards
    out = ['<h1>Cards & defect atlas</h1><p class=lead>Per-die configuration. Each tile is a GPC; each cell is one of its six TPCs.</p>']
    for d in per_die:
        gr = [r for r in per_gpc if r["pdi"] == d["pdi"]]
        tiles = []
        for g in gr:
            cells = "".join(f'<i class="{"df" if (g["tpc_defective"]>>t)&1 else "rc" if (g["tpc_reconfig"]>>t)&1 else "off" if (g["tpc_disable"]>>t)&1 else "on"}"></i>' for t in range(6))
            tags = ", ".join(x for x in (["GPC defect"] if g["gpc_defective"] else []) + (["GPC off"] if g["gpc_disabled"] else []) + ([f"PES 0x{g['pes_defective']:X}"] if g["pes_defective"] else []) + ([f"ROP 0x{g['rop_defective']:X}"] if g["rop_defective"] else [])) or "clean"
            tiles.append(f'<div class="gpc{" disabled" if g["gpc_disabled"] else ""}"><b>GPC {g["gpc"]}</b><span class=tpcs>{cells}</span><small>{tags}</small></div>')
        out.append(f'''<section class=carddetail><h2>{esc(d["card"])} <small><code>{d["pdi"]}</code></small></h2>
<p class=meta>SKU {d["sku_id"]} · VBIOS {esc(d["vbios"])} · {esc(d["contributor"])} ·
<a href="{REPO}/tree/main/data/cards/{d["pdi"]}">data</a></p>
<div class=diebar><span>active {d["active_tpc"]} TPC</span><span>defective {d["tpc_defective"]}</span>
<span>RECONFIG {d["tpc_reconfig"]}</span><span>healthy <b>{d["healthy_tpc_min"]}–{d["healthy_tpc_max"]}</b> TPC</span>
<span>{d["ceiling_sm_min"]}–{d["ceiling_sm_max"]} SM</span></div><div class=gpcgrid>{''.join(tiles)}</div>
<p class=legend><i class=on></i>enabled <i class=off></i>product-disabled <i class=df></i>defective <i class=rc></i>RECONFIG</p></section>''')
    out.append('<p class=muted>Whole-GPC defects mark all six TPC bits; the GPC is unusable either way. See the certainty section in docs/05.</p>')
    (SITE / "cards.html").write_text(shell("Cards", "cards.html", "".join(out)))

    # ---- map browser
    body = '''<h1>Fuse map browser</h1><p class=lead>Searchable exports of the derived register map.</p>
<div class=tabs id=tabs><button data-tab=registers class=on>Registers (1,554)</button><button data-tab=fields>Bitfields (613)</button>
<button data-tab=fixed>Fixed rows (860)</button><button data-tab=security>Security / PLM</button><button data-tab=row0>Row 0</button></div>
<div id=tab-registers class="tabpane on"><div class=tablecard id=table-registers></div><p class=muted><a href="../map/register_map.csv">register_map.csv</a> · address, width, kind and class flags.</p></div>
<div id=tab-fields class=tabpane><div class=tablecard id=table-fields></div><p class=muted><a href="../map/register_fields.csv">register_fields.csv</a> · named bitfields for STATUS/CTRL/PLM/OPT registers.</p></div>
<div id=tab-fixed class=tabpane><div class=tablecard id=table-fixed></div><p class=muted><a href="../map/fixed_row_map.csv">fixed_row_map.csv</a> · PRI/RED alias slices + per-die values.</p></div>
<div id=tab-security class=tabpane><div class=tablecard id=table-security></div><p class=muted><a href="../map/security_registers.csv">security_registers.csv</a> · PLM/security/override/debug registers with live values.</p></div>
<div id=tab-row0 class=tabpane><div class=tablecard id=table-row0></div><p class=muted><a href="../map/row0_bits.csv">row0_bits.csv</a> · fuse row-0 security bits; DSOV is bit 2.</p></div>'''
    script = '<script>initTabs();</script>'
    (SITE / "map.html").write_text(shell("Fuse map", "map.html", body, script))

    # ---- chain1
    palette = ["#58a6ff","#3fb950","#d29922","#bc8cff","#f778ba","#39c5cf","#ff7b72","#a5d6ff","#7ee787","#e3b341","#ffa657","#db6d28"]
    segs = "".join(f'<span class=seg style="left:{e["lo"]*3}px;width:{e["width"]*3}px;background:{palette[i%len(palette)]}" title="{esc(e["field"])} bits {e["lo"]}–{e["hi"]}"></span>' for i, e in enumerate(c1))
    labels = "".join(f'<span class=rlabel style="left:{e["lo"]*3}px">{esc(e["field"].replace("NV_FUSE_OPT_","").replace("_DISABLE",""))}</span>' for e in c1)
    trows = "".join(f'<tr><td><code>{esc(e["field"])}</code></td><td>{e["lo"]}–{e["hi"]}</td><td>{e["width"]}</td>'
                    f'<td>0x{int(e["chain1_value"]):X}</td><td>{"✔ matches live" if e["chain1_value"] == e["live_value"] else "✖"}</td></tr>' for e in c1)
    body = f'''<h1>Chain 1 — floorsweep</h1><p class=lead>Fully decoded: 12 mask fields, 115/115 one-bits.
Bit 378 = <code>TPC_GPC4_RECONFIG</code>.</p><div class=statline><span><b>115/115</b> bits</span>
<span><b>12/12</b> mask fields match</span><span><b>385</b> bits total</span></div>
<h2>Bit ruler</h2><div class=scroll><div class=rulerwrap><div class=ruler style="width:{386*3}px">{segs}</div>
<div class=rlabels style="width:{386*3}px">{labels}</div></div></div>
<h2>Field table</h2><table class=data><thead><tr><th>field</th><th>bits</th><th>width</th><th>Chain-1</th><th>live check</th></tr></thead><tbody>{trows}</tbody></table>
<p class=muted>Reference die <code>37c3</code>; per-die values in <a href="../map/chain1_floorsweep.csv">chain1_floorsweep.csv</a>,
bit-by-bit in <a href="../map/chain1_bits.csv">chain1_bits.csv</a>.</p>'''
    (SITE / "chain1.html").write_text(shell("Chain 1", "chain1.html", body))

    # ---- chain2
    arows = "".join(f'<tr><td><code>{esc(a["field"])}</code></td><td>{a["width"]}</td><td>{a["position"]}</td><td>{" / ".join(str(a.get("value_"+p,"")) for p in pd)}</td></tr>' for a in c2_attr[:60])
    brows = "".join(f'<tr><td><code>{esc(a["field"])}</code></td><td>{a["width"]}</td><td>{a["candidates"]}</td><td>{"yes" if a["same_value_all_dies"]=="1" else "no"}</td><td>{" / ".join(str(a.get("value_"+p,"")) for p in pd)}</td></tr>' for a in c2_amb[:60])
    body = f'''<h1>Chain 2 — identity / calibration / trim</h1><p class=lead>Cross-die differential attribution:
a position is accepted only if its slice matches every die's live value.</p>
<div class=statline><span><b>158/417</b> one-bits</span><span><b>46</b> unique fields</span><span><b>128</b> ambiguous</span>
<span><b>112</b> constant across dies</span></div><h2>Bit coverage</h2>
<canvas id=chain2canvas height=70></canvas><p class=legend><i class=cov></i>attributed <i class=unc></i>unattributed · hover for details</p>
<p class=muted>The 112 same-value fields cannot be separated by another 4070 Ti S dump; a different SKU/family raw dump
(4090/4090D/6000 Ada/L40) is the best reference.</p>
<h2>Resolved fields (first 60)</h2><table class=data><thead><tr><th>field</th><th>width</th><th>position</th><th>per-die values</th></tr></thead><tbody>{arows}</tbody></table>
<h2>Still ambiguous (first 60)</h2><table class=data><thead><tr><th>field</th><th>width</th><th>candidates</th><th>same?</th><th>per-die values</th></tr></thead><tbody>{brows}</tbody></table>
<p class=muted>Full CSVs: <a href="../map/chain2_attribution.csv">attribution</a> ·
<a href="../map/chain2_ambiguous.csv">ambiguous</a> · <a href="../map/chain2_coverage.csv">coverage</a>.</p>'''
    (SITE / "chain2.html").write_text(shell("Chain 2", "chain2.html", body, '<script>initChain2("chain2canvas","data/chain2_coverage.json");</script>'))

    # ---- open problems
    issues = [
     (1, "Need a 4090 / 4090 D / RTX 6000 Ada / L40 raw dump", "data-needed,map", "112 Chain-2 fields are constant across current dies; one different die resolves the largest remaining block."),
     (2, "Need 1–2 more RTX 4070 Ti S AD102 raw dumps", "data-needed,map", "16 fields differ but still have multiple candidates."),
     (3, "Classify Chain-2 small-trim/internal residue", "map,open-problem", "44 fields are width ≤4; 53 one-bits outside width≥5 windows."),
     (4, "Are Chains 23/33 die-local repair metadata?", "map,open-problem", "Aux chains differ per die; likely repair/rework, no unlock dependency."),
     (5, "Board/power ground truth for ASUS PG139 SKU 0352", "hardware", "DRAM pads, VRM/monitor, NVVDD/PEX_RST/I²C taps, power margins."),
     (6, "Ada DSOV glitch campaign: stable-hold oracle", "hardware,unlock", "No public AD102 glitch data; GA100 timings do not transfer."),
     (7, "Post-glitch RTL truth table", "unlock,open-problem", "Measure write-path and data-path composition empirically."),
     (8, "Burn-safety plan for permanent overrides", "unlock,open-problem", "Only after reversible validation; sacrificial card; no public destructive recipe."),
     (9, "4090 VBIOS/DEVID persistence and 24 GB repopulation", "unlock,open-problem", "Second-stage engineering questions.")]
    cards = "".join(f'<a class=issuecard href="{REPO}/issues/{n}"><span class=issueno>#{n}</span><b>{esc(t)}</b><p>{esc(d)}</p><div>' + "".join(f'<span class=label>{x.strip()}</span>' for x in labs.split(",")) + '</div></a>' for n, t, labs, d in issues)
    body = f'<h1>Open problems</h1><p class=lead>The map is not finished and the unlock is not solved. Tracked as GitHub issues.</p><div class=issuegrid>{cards}</div><p>See <a href="{REPO}/blob/main/ROADMAP.md">ROADMAP.md</a> and <a href="{REPO}/blob/main/docs/06-rtl-gating-open.md">RTL gating</a>.</p>'
    (SITE / "open.html").write_text(shell("Open problems", "open.html", body))

    # ---- contribute
    body = f'''<h1>Contribute a raw dump</h1><p class=lead>The highest-value contribution is a read-only 1024-row dump from another AD102 die.
No fuse writes, no firmware changes, no driver patching.</p><section class=cols>
<div class=cardbox><h2>Collect</h2><ol><li>Linux host; root only for BAR0. Python 3 stdlib.</li><li>{kit_html or "Download the kit from the repo."}
<pre>tar xzf ad102_rowdump_kit.tar.gz
sudo ./ad102_rowdump_kit/run.sh</pre></li><li>Auto-detects AD102, reads 1024 rows + the 6144-dword window, verifies, prints <code>ad102_&lt;pdi&gt;_bundle.tar.gz</code>.</li>
<li>Open a PR adding <code>data/cards/&lt;PDI&gt;/</code>.</li></ol></div>
<div class=cardbox><h2>Rules</h2><ul class=cross><li><b>KFUSE rows 0x340–0x3FF must be zeroed.</b></li>
<li>No VBIOS/ROM images, vendor source text, keys or personal data.</li><li>Record consent/identity in card.json.</li>
<li>CI re-verifies every dataset and rejects stale generated files.</li></ul>
<a class=btn href="{REPO}/blob/main/CONTRIBUTING.md">CONTRIBUTING.md</a>
<a class=btn href="{REPO}/blob/main/dump/REQUEST.md">Dump request</a></div></section>
<h2>Validation every dump gets</h2><ul class=check><li>1024/1024 rows; PDI reconstructed and matched.</li>
<li>860 fixed fields decoded vs live shadow (806 readable matches, 5 known exceptions).</li>
<li>682/682 PRI/RED redundancy copies agree.</li><li>KFUSE masking enforced by CI.</li></ul>'''
    (SITE / "contribute.html").write_text(shell("Contribute", "contribute.html", body))

    (ASSETS / "style.css").write_text(CSS)
    (ASSETS / "app.js").write_text(JS.replace("__PDIS__", json.dumps(pd)))
    print("site built:", len(list(SITE.rglob("*"))), "files;", sum(p.stat().st_size for p in DATA.glob("*.json"))//1024, "KiB data")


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
.scroll{overflow-x:auto;padding-bottom:.6rem}.rulerwrap{position:relative;height:120px;min-width:1180px}.ruler{position:relative;height:46px;background:#0b0f14;border:1px solid #30363d;border-radius:6px}
.seg{position:absolute;top:6px;height:32px;border-radius:2px;opacity:.85}.rlabels{position:relative;height:60px}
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
makeTable(document.getElementById('table-registers'),{url:'data/register_map.json',cols:[['name','Register'],['address','Address'],['width','Width'],['kind','Kind'],['class_flags','Class']]});
makeTable(document.getElementById('table-fields'),{url:'data/register_fields.json',cols:[['field','Field'],['address','Address'],['hi','Hi'],['lo','Lo'],['width','Width'],['class_flags','Class']]});
makeTable(document.getElementById('table-fixed'),{url:'data/fixed_row_map.json',cols:[['name','Field'],['address','Address'],['width','Width'],['pri_slices','PRI slices'],['red_slices','RED slices']]});
makeTable(document.getElementById('table-security'),{url:'data/security_registers.json',cols:[['name','Register'],['address','Address'],['class_flags','Class']].concat(pd.map(p=>['value_'+p,'value '+p.slice(0,6)]))});
makeTable(document.getElementById('table-row0'),{url:'data/row0.json',cols:[['bit','Bit']].concat(pd.map(p=>['value_'+p,'value '+p.slice(0,6)]))});}
function initChain2(id,url){const c=document.getElementById(id);if(!c)return;const ctx=c.getContext('2d');
fetch(url).then(r=>r.json()).then(rows=>{function draw(){const dpr=devicePixelRatio||1,w=c.clientWidth,h=64;c.width=w*dpr;c.height=h*dpr;c.style.height=h+'px';ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
const n=rows.length,bw=w/n;let span=null;function flush(){if(!span)return;ctx.fillStyle=span.attr?'#2ea043':'#30363d';ctx.fillRect(span.x,8,Math.max(bw,span.w),48);span=null;}
rows.forEach((r,i)=>{let a=r.status==='attributed';if(!span||span.attr!==a){flush();span={x:i*bw,w:bw,attr:a}}else span.w+=bw});flush();
c.onmousemove=e=>{const rc=c.getBoundingClientRect(),i=Math.min(rows.length-1,Math.max(0,Math.floor((e.clientX-rc.left)/rc.width*rows.length))),r=rows[i];c.title='bit '+r.bit+' · '+(r.field||'unattributed');};}
draw();addEventListener('resize',draw);});}
window.PD=__PDIS__;"""


# fix repo-relative CSV links in generated pages (site is served from /ad102-fuse-map/)
def _fix_links():
    for page_file in SITE.glob("*.html"):
        t = page_file.read_text()
        t = t.replace('href="../map/', f'href="{REPO}/blob/main/map/')
        page_file.write_text(t)


if __name__ == "__main__":
    build()
    _fix_links()
