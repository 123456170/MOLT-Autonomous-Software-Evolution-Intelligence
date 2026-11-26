# ============================================================================
# MOLT · Autonomous Software Evolution Intelligence
# Single-file Streamlit platform demo. Runs fully offline, no API key.
# Auto-plays a live, deterministic evolution run on a deliberately outdated
# open-source app (flaskr-legacy): werkzeug.contrib.cache -> cachelib.
# Run:  pip install -r requirements.txt  &&  streamlit run app.py
# ============================================================================
import bisect
import html
import inspect
import random
import time
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="MOLT · Autonomous Software Evolution Intelligence",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

ss = st.session_state
_HAS_FRAG = hasattr(st, "fragment")
_HAS_W = "width" in inspect.signature(st.button).parameters
WKW = {"width": "stretch"} if _HAS_W else {"use_container_width": True}

# ---------------------------------------------------------------- palette --
ACID = "#34f5a3"; CYAN = "#29c5ff"; MAG = "#ff4fd8"; VIO = "#8b7bff"
AMB = "#ffb020"; ORG = "#ff7a45"; RED = "#ff4d5e"; MUT = "#8fae9f"
TXT = "#dff0e6"; SURF = "#0e1a14"; LINE = "#1e3b2d"

CSS = '''
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=IBM+Plex+Mono:wght@400;600&family=Inter:wght@400;600&display=swap');
:root{--acid:#34f5a3;--cyan:#29c5ff;--mag:#ff4fd8;--vio:#8b7bff;--amb:#ffb020;--red:#ff4d5e;--line:#1e3b2d;--surf:#0e1a14;--txt:#dff0e6;--mut:#8fae9f;}
html,body,[class*="st-"]{font-family:'Inter',system-ui,sans-serif;}
h1,h2,h3{font-family:'Space Grotesk',sans-serif !important;color:#eafff3 !important;letter-spacing:-.01em;}
h2{font-size:20px !important;} h3{font-size:16px !important;}
[data-testid="stAppViewContainer"]{color:var(--txt);background:
 radial-gradient(900px 500px at 12% -8%, rgba(52,245,163,.10), transparent 60%),
 radial-gradient(800px 520px at 92% 112%, rgba(41,197,255,.09), transparent 60%),
 radial-gradient(700px 420px at 78% -6%, rgba(255,79,216,.06), transparent 60%),
 linear-gradient(160deg,#070d0b 0%,#0a130f 45%,#081014 100%);}
[data-testid="stAppViewContainer"]::before{content:"";position:fixed;inset:0;z-index:0;pointer-events:none;opacity:.05;
 background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='140' height='140'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/></filter><rect width='140' height='140' filter='url(%23n)' opacity='0.55'/></svg>");}
[data-testid="stHeader"]{background:transparent;}
[data-testid="stToolbar"],#MainMenu,footer{display:none !important;}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#0b1410,#0a120e);border-right:1px solid var(--line);}
.block-container{padding-top:1.2rem;padding-bottom:3rem;max-width:1440px;}
[data-testid="stWidgetLabel"] p{color:var(--mut) !important;font-family:'IBM Plex Mono',monospace !important;font-size:11px !important;text-transform:uppercase;letter-spacing:.08em;}
[data-testid="stMarkdownContainer"] p{color:#cfe6d8;}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{color:#7f9a8c !important;font-size:11.5px;}
::-webkit-scrollbar{width:10px;height:10px;}
::-webkit-scrollbar-track{background:#0a120e;}
::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#19c37d,#34f5a3);border-radius:8px;border:2px solid #0a120e;}
::-webkit-scrollbar-thumb:hover{background:#5cffbe;}
*{scrollbar-color:#2fbf83 #0a120e;scrollbar-width:thin;}
.stButton>button,.stDownloadButton>button{background:var(--surf);border:1px solid #24483a;color:#d9efe3;font-family:'IBM Plex Mono',monospace;font-weight:600;font-size:12.5px;border-radius:10px;transition:all .18s ease;}
.stButton>button:hover,.stDownloadButton>button:hover{border-color:var(--acid);color:var(--acid);box-shadow:0 0 18px rgba(52,245,163,.22);transform:translateY(-1px);}
.stButton>button:focus-visible{outline:2px solid var(--acid);outline-offset:2px;}
button[kind="primary"],[data-testid="stBaseButton-primary"]{background:linear-gradient(135deg,#34f5a3,#0fae74) !important;color:#04150c !important;border:none !important;box-shadow:0 4px 26px rgba(52,245,163,.35);}
button[kind="primary"]:hover,[data-testid="stBaseButton-primary"]:hover{color:#04150c !important;box-shadow:0 6px 34px rgba(52,245,163,.55);}
.stButton>button:disabled,.stDownloadButton>button:disabled{opacity:.35;transform:none;box-shadow:none;cursor:not-allowed;}
div[role="radiogroup"]{gap:6px;flex-wrap:wrap;}
div[role="radiogroup"]>label{background:var(--surf);border:1px solid var(--line);border-radius:999px;padding:6px 14px;margin:0;transition:all .18s ease;cursor:pointer;}
div[role="radiogroup"]>label>div:first-child{display:none;}
div[role="radiogroup"]>label p{font-family:'IBM Plex Mono',monospace !important;font-size:11.5px !important;color:#b9d6c6 !important;text-transform:uppercase;letter-spacing:.06em;}
div[role="radiogroup"]>label:hover{border-color:var(--acid);}
div[role="radiogroup"]>label:focus-within{outline:2px solid var(--acid);outline-offset:2px;}
div[role="radiogroup"]>label:has(input:checked),div[role="radiogroup"]>label:has([aria-checked="true"]){background:linear-gradient(135deg,#34f5a3,#19c37d);border-color:transparent;box-shadow:0 0 16px rgba(52,245,163,.3);}
div[role="radiogroup"]>label:has(input:checked) p,div[role="radiogroup"]>label:has([aria-checked="true"]) p{color:#04150c !important;font-weight:600;}
.st-key-nav>div>label{padding:9px 16px;}
[data-testid="stSlider"] [role="slider"]{background:var(--acid) !important;border:2px solid #0a130f;box-shadow:0 0 12px rgba(52,245,163,.55);}
[data-baseweb="slider"]>div>div{background:#16281f !important;}
[data-baseweb="slider"]>div>div:nth-child(2){background:linear-gradient(90deg,#0fae74,#34f5a3) !important;}
[data-testid="stSlider"] [data-testid="stTickBar"]{display:none;}
[data-testid="stToggle"] [data-baseweb="checkbox"]>div:first-child{background:#1e3b2d !important;}
[data-testid="stToggle"] label:has(input:checked)>div:first-child{background:#19c37d !important;}
div[data-baseweb="select"]>div{background:var(--surf) !important;border-color:var(--line) !important;color:#e6f4ea !important;}
div[data-baseweb="select"] svg{fill:var(--mut);}
ul[role="listbox"]{background:#0e1a14 !important;border:1px solid var(--line);}
ul[role="listbox"] li{color:#cfe6d8;background:transparent;}
ul[role="listbox"] li:hover{background:#16281f;}
ul[role="listbox"] li[aria-selected="true"]{background:#16352a;}
[data-testid="stExpander"]{background:#0d1712;border:1px solid var(--line);border-radius:12px;}
[data-testid="stExpander"] summary p{color:#cfe6d8 !important;}
[data-testid="stExpander"] svg{fill:var(--acid);}
div[data-testid="stCodeBlock"]{background:#050b08 !important;border:1px solid var(--line);border-radius:12px;}
div[data-testid="stCodeBlock"] pre,div[data-testid="stCodeBlock"] code{background:transparent !important;}
div[data-testid="stCodeBlock"] button{color:var(--acid) !important;background:rgba(52,245,163,.08) !important;border-radius:8px;opacity:.95;}
div[data-testid="stCodeBlock"] button:hover{background:rgba(52,245,163,.2) !important;}
.hero{position:relative;overflow:hidden;border:1px solid #1f4232;border-radius:18px;padding:20px 26px;margin-bottom:14px;
 background:linear-gradient(120deg,#0a1a12 0%,#0e2a1c 45%,#0b1f2e 100%);animation:fadeup .5s ease both;}
.hero::before{content:"";position:absolute;inset:-40%;pointer-events:none;
 background:radial-gradient(420px 240px at 20% 30%,rgba(52,245,163,.16),transparent 60%),radial-gradient(380px 220px at 80% 70%,rgba(41,197,255,.14),transparent 60%),radial-gradient(300px 200px at 60% 20%,rgba(255,79,216,.10),transparent 60%);
 animation:drift 9s ease-in-out infinite alternate;}
@keyframes drift{from{transform:translate(-3%,-2%) rotate(-1deg);}to{transform:translate(3%,2%) rotate(1deg);}}
@keyframes fadeup{from{opacity:0;transform:translateY(8px);}to{opacity:1;transform:none;}}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(52,245,163,.5);}70%{box-shadow:0 0 0 9px rgba(52,245,163,0);}100%{box-shadow:0 0 0 0 rgba(52,245,163,0);}}
@keyframes pulseA{0%{box-shadow:0 0 0 0 rgba(255,176,32,.55);}70%{box-shadow:0 0 0 9px rgba(255,176,32,0);}100%{box-shadow:0 0 0 0 rgba(255,176,32,0);}}
@keyframes blink{0%,55%{opacity:1;}56%,100%{opacity:0;}}
@keyframes shimmer{from{background-position:-200px 0;}to{background-position:200px 0;}}
.hero>*{position:relative;}
.brand{font-family:'Space Grotesk',sans-serif;font-size:30px;font-weight:700;color:#eafff3;line-height:1.05;}
.brand em{font-style:normal;background:linear-gradient(90deg,#34f5a3,#29c5ff);-webkit-background-clip:text;background-clip:text;color:transparent;}
.sub{color:#9db8aa;font-size:13px;margin-top:5px;max-width:760px;}
.chip{display:inline-block;font-family:'IBM Plex Mono',monospace;font-size:10.5px;text-transform:uppercase;letter-spacing:.07em;padding:3px 9px;border-radius:6px;border:1px solid;margin:2px 4px 2px 0;white-space:nowrap;}
.card{background:linear-gradient(180deg,#101c15,#0c1511);border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin-bottom:10px;}
.card.hov{transition:all .18s ease;}
.card.hov:hover{border-color:#2e5c47;transform:translateY(-2px);box-shadow:0 8px 26px rgba(0,0,0,.35);}
.klabel{font-family:'IBM Plex Mono',monospace;font-size:10.5px;text-transform:uppercase;letter-spacing:.09em;color:var(--mut);}
.kval{font-family:'Space Grotesk',sans-serif;font-size:29px;font-weight:700;color:#eafff3;font-variant-numeric:tabular-nums;line-height:1.15;}
.ksub{font-family:'IBM Plex Mono',monospace;font-size:11px;color:var(--mut);}
.bar{height:8px;background:#142219;border-radius:6px;overflow:hidden;border:1px solid #16281f;}
.bar i{display:block;height:100%;border-radius:6px;}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px;vertical-align:middle;}
.dot.live{animation:pulse .9s ease-out infinite;}
.dot.warnp{animation:pulseA .9s ease-out infinite;}
.steps{display:flex;gap:4px;overflow-x:auto;padding:4px 2px 8px;}
.step{flex:1;min-width:86px;text-align:center;padding:8px 4px;border-radius:10px;border:1px solid var(--line);background:#0c1611;font-family:'IBM Plex Mono',monospace;font-size:10px;text-transform:uppercase;letter-spacing:.05em;color:#6f8a7c;}
.step.done{color:var(--acid);border-color:#2e5c47;background:#0e2018;}
.step.act{color:#04150c;background:linear-gradient(135deg,#34f5a3,#19c37d);border-color:transparent;font-weight:600;animation:pulse .9s ease-out infinite;}
.step .ic{display:block;font-size:14px;margin-bottom:3px;}
.term{font-family:'IBM Plex Mono',monospace;font-size:12px;background:#050b08;border:1px solid var(--line);border-radius:12px;height:342px;overflow-y:auto;display:flex;flex-direction:column-reverse;padding:10px 12px;box-shadow:inset 0 0 40px rgba(0,0,0,.5);}
.term .ln{white-space:pre-wrap;padding:2px 6px;border-left:2px solid transparent;line-height:1.5;}
.term .ts{color:#54705f;margin-right:8px;}
.term .ag{font-weight:600;margin-right:8px;}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(215px,1fr));gap:10px;}
.agent{background:#0c1611;border:1px solid var(--line);border-radius:12px;padding:10px 12px;}
.agent .nm{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:14px;color:#eafff3;}
.agent .rl{font-size:11px;color:var(--mut);margin:1px 0 6px;}
.agent .tk{font-family:'IBM Plex Mono',monospace;font-size:10.5px;color:#7f9a8c;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.ev{font-family:'IBM Plex Mono',monospace;font-size:11.5px;background:#050b08;border:1px solid #142219;border-radius:8px;padding:8px 10px;color:#a9c9b8;white-space:pre-wrap;margin:8px 0 4px;}
.tbl{border:1px solid var(--line);border-radius:12px;overflow:auto;background:#0a130f;}
.tbl table{width:100%;border-collapse:collapse;font-size:12px;}
.tbl th{font-family:'IBM Plex Mono',monospace;font-size:10px;text-transform:uppercase;letter-spacing:.08em;color:var(--mut);text-align:left;padding:8px 12px;background:#0e1a14;border-bottom:1px solid var(--line);position:sticky;top:0;}
.tbl td{padding:7px 12px;border-bottom:1px solid #12211a;color:#cfe6d8;font-variant-numeric:tabular-nums;}
.tbl tr:hover td{background:#0e1c15;}
.mono{font-family:'IBM Plex Mono',monospace;}
.shim{height:14px;border-radius:6px;background:linear-gradient(90deg,#12211a 25%,#1c3a2c 50%,#12211a 75%);background-size:400px 100%;animation:shimmer .9s linear infinite;margin:8px 0;}
.caret{display:inline-block;width:8px;background:var(--acid);animation:blink .8s step-end infinite;}
.narr{background:#0a1510;border:1px solid #234a38;border-left:3px solid var(--acid);border-radius:12px;padding:14px 16px;font-size:14px;color:#d7efe2;line-height:1.65;min-height:96px;}
.gaterow{display:flex;align-items:center;gap:10px;padding:9px 12px;border-bottom:1px solid #12211a;font-size:13px;}
.gaterow:last-child{border-bottom:none;}
.biglock{font-size:34px;line-height:1;}
@media (max-width:760px){
 [data-testid="stHorizontalBlock"]{flex-wrap:wrap;}
 [data-testid="stHorizontalBlock"]>[data-testid="stColumn"],[data-testid="stHorizontalBlock"]>[data-testid="column"]{flex:1 1 100% !important;min-width:100% !important;}
 .brand{font-size:22px;} .kval{font-size:23px;} .term{height:260px;}
}
</style>
'''

def md(s): st.markdown(s, unsafe_allow_html=True)
def esc(s): return html.escape(str(s))
def chip(t, fg): return f'<span class="chip" style="color:{fg};border-color:{fg}55;background:{fg}14">{t}</span>'
def bar(pct, grad="linear-gradient(90deg,#19c37d,#34f5a3,#29c5ff)"):
    p = max(0.0, min(100.0, pct))
    return f'<div class="bar"><i style="width:{p:.1f}%;background:{grad}"></i></div>'
def dot(c, live=False): return f'<span class="dot {"live" if live else ""}" style="background:{c}"></span>'
def fmt_t(t): return f"{int(t)//60:02d}:{t%60:04.1f}"

def show_fig(fig, key):
    kw = {"config": {"displayModeBar": False}, "key": key}
    try: st.plotly_chart(fig, width="stretch", **kw)
    except TypeError: st.plotly_chart(fig, use_container_width=True, **kw)

def btn(label, key=None, primary=False, disabled=False, help=None, on_click=None):
    global WKW
    kw = dict(key=key, type="primary" if primary else "secondary",
                disabled=disabled, help=help, on_click=on_click)
    try:
        return st.button(label, **kw, **WKW)
    except TypeError:
        WKW = {"use_container_width": True} if "width" in WKW else {"width": "stretch"}
        return st.button(label, **kw, **WKW)

def dl(label, data, file_name, mime, key):
    global WKW
    try:
        return st.download_button(label, data=data, file_name=file_name, mime=mime, key=key, **WKW)
    except TypeError:
        WKW = {"use_container_width": True} if "width" in WKW else {"width": "stretch"}
        return st.download_button(label, data=data, file_name=file_name, mime=mime, key=key, **WKW)

# ============================================================== demo data ==
GATE_T = 75.0
DEPLOY_DUR = 8.0
NAV = ["🛰 Mission", "🕸 Architecture", "🔎 Findings & Plan", "🧬 Code & Tests",
       "📈 Performance", "🛡 Release Gate", "▶ Walkthrough", "📦 Source & Setup"]

PHASES = [
    ("Index repository", "SCOUT", 0.0, 6.0, "SCOUT clones flaskr-legacy, parses every file with tree-sitter and indexes 512 commits of Git history. Symbols, imports and hotspots become structured facts — no LLM guesswork."),
    ("Discover architecture", "ATLAS", 6.0, 14.0, "ATLAS lifts the import graph into a 15-node dependency model, measures fan-in/fan-out and coupling, and hunts circular imports that block isolated testing."),
    ("Audit dependencies", "SENTRY", 14.0, 22.0, "SENTRY resolves every pin against PyPI metadata, EOL timelines and CVE feeds. Werkzeug 0.16.1 is end-of-life and pinned in place by a module that no longer exists upstream."),
    ("Detect outdated patterns", "ATLAS", 22.0, 28.0, "Pattern detectors cross-reference AST facts with the dependency audit: removed modules, unsafe loaders, dead test runners and a 1,842-line god module. Eight findings, scored by blast radius."),
    ("Plan migration", "PATHFINDER", 28.0, 36.0, "PATHFINDER evaluates three candidate strategies and commits to the safest: a drop-in cachelib adapter on an isolated branch, five incremental steps, each independent and revertible."),
    ("Generate replacement", "FORGE", 36.0, 46.0, "FORGE (local Qwen2.5-Coder, no API key) generates the replacement module and rewrites import sites via tree-sitter AST edits — 23 LOC across 3 files, nothing else touched."),
    ("Regression tests", "CRUCIBLE", 46.0, 62.0, "CRUCIBLE runs the full 48-test suite inside a network-isolated container. Attempt 1 exposes one white-box test coupled to Werkzeug internals; FORGE repairs it against the public contract; attempt 2 is fully green."),
    ("Benchmark A/B", "CRUCIBLE", 62.0, 70.0, "Identical 60-second load profiles replay against legacy and evolved branches. Latency percentiles, throughput, RSS and cold-import time are compared under the same seed."),
    ("Quality gates", "ARBITER", 70.0, 75.0, "ARBITER seals the evidence bundle and evaluates every quality gate. Production stays write-locked: the evolution now waits for a human signature. Autonomy proposes — humans dispose."),
]
PH_SHORT = ["Index", "Architect", "Audit", "Detect", "Plan", "Generate", "Test", "Benchmark", "Gate"]

AGENTS = [
    ("SCOUT", "Repository analysis", "tree-sitter · git", [(0, 6)]),
    ("ATLAS", "Architecture discovery", "dependency graph engine", [(6, 14), (22, 28)]),
    ("SENTRY", "Dependency assessment", "PyPI · EOL · CVE feeds", [(14, 22), (22, 28)]),
    ("PATHFINDER", "Migration planning", "incremental quality engine", [(28, 36)]),
    ("FORGE", "Code generation", "local LLM · Qwen2.5-Coder", [(36, 46), (54, 57)]),
    ("CRUCIBLE", "Testing & verification", "isolated containers · pytest", [(46, 54), (56.4, 70)]),
    ("ARBITER", "Quality gates & release", "policy engine · human gate", [(70, 75)]),
]

ISSUES = [
    dict(sev="CRIT", c=RED, title="Removed-module lock-in: werkzeug.contrib.cache", file="flaskr/cache.py:3",
         ev="from werkzeug.contrib.cache import SimpleCache\n# Werkzeug==0.16.1 pinned — contrib removed in 1.0 (2020)",
         agent="SENTRY", note="Blocks all Werkzeug security upgrades. CVE-2023-25577 / CVE-2023-46136 exposed.", fix="ev-0042"),
    dict(sev="HIGH", c=ORG, title="imp-based plugin loader", file="flaskr/plugins.py:11",
         ev="import imp\nimp.load_source('plugin_%s' % name, path)",
         agent="ATLAS", note="imp removed in Python 3.12. Migration path: importlib.util.spec_from_file_location.", fix="#0043"),
    dict(sev="HIGH", c=ORG, title="Abandoned Flask-Script extension", file="requirements.txt:6",
         ev="Flask-Script==2.0.6   # last release 2017 — unmaintained",
         agent="SENTRY", note="Superseded by the built-in Flask CLI (click). Dead upstream, no security fixes.", fix="#0046"),
    dict(sev="HIGH", c=ORG, title="Unsafe yaml.load + PyYAML 3.13", file="flaskr/utils.py:27",
         ev="yaml.load(open('config.yml'))   # PyYAML 3.13",
         agent="SENTRY", note="CVE-2020-14343: arbitrary code execution via untrusted YAML. Needs PyYAML 6 + safe_load.", fix="#0045"),
    dict(sev="MED", c=AMB, title="collections.MutableMapping import", file="flaskr/utils.py:9",
         ev="from collections import MutableMapping",
         agent="ATLAS", note="Removed in Python 3.10. Mechanical rewrite to collections.abc.", fix="#0043"),
    dict(sev="MED", c=AMB, title="nose test runner (dead since 2015)", file="requirements.txt:8",
         ev="nose==1.3.7   # incompatible with Python >= 3.10",
         agent="CRUCIBLE", note="Blocks runtime upgrades. Suite already pytest-compatible; switch is low-risk.", fix="#0046"),
    dict(sev="MED", c=AMB, title="Circular import: auth ↔ db", file="flaskr/auth.py:4 · flaskr/db.py:6",
         ev="auth.py:  from flaskr import db\ndb.py:    from flaskr import auth   # cycle, coupling 0.82",
         agent="ATLAS", note="Prevents isolated unit testing and independent deployment of the auth module.", fix="#0044"),
    dict(sev="LOW", c=MUT, title="God module: flaskr.py", file="flaskr/flaskr.py",
         ev="flaskr.py — 1,842 LOC · 34 routes · cyclomatic complexity 218",
         agent="ATLAS", note="Decompose into blueprints (auth, blog, admin) once cycles are broken.", fix="#0047"),
]
SEV_ORDER = {"CRIT": 0, "HIGH": 1, "MED": 2, "LOW": 3}

PLAN = [
    ("Add cachelib 0.13.0", "Additive pin — zero behavior change, instantly revertible.", "LOW", ACID, "a41f9c2"),
    ("Generate drop-in cache adapter", "FORGE rewrites flaskr/cache.py against the identical get/set/delete contract.", "LOW", ACID, "7be33d0"),
    ("AST-rewrite 3 import sites", "tree-sitter edits flaskr.py:41, blog.py:12, tests/test_cache.py:6. No hand-waving regex.", "LOW", ACID, "e02c47f"),
    ("Isolated regression + contract probes", "48 tests + 12 API probes in docker --network=none. Failure blocks the pipeline.", "MED", AMB, "container"),
    ("A/B benchmark + sealed report", "Same-seed load replay; evidence hashed and bound to the approval request.", "LOW", ACID, "verifier"),
]
QUEUE = [("#0043", "imp → importlib plugin loader"), ("#0044", "Break auth ↔ db cycle"),
         ("#0045", "PyYAML 6 + safe_load"), ("#0046", "nose → pytest · Flask-Script → Flask CLI"),
         ("#0047", "Blueprint decomposition of flaskr.py")]

PERF = [
    ("Cache-hit latency p50", "ms", 0.42, 0.38, "lower"),
    ("Cache-hit latency p95", "ms", 1.90, 1.40, "lower"),
    ("Cache-hit latency p99", "ms", 3.10, 2.20, "lower"),
    ("Throughput", "req/s", 1240, 1362, "higher"),
    ("Memory RSS", "MB", 84.2, 79.6, "lower"),
    ("Cold import time", "ms", 412, 368, "lower"),
]

DIFF = """--- a/requirements.txt
+++ b/requirements.txt
@@ -4,6 +4,7 @@
 Werkzeug==0.16.1
 Jinja2==2.10
 itsdangerous==0.24
+cachelib==0.13.0
 click==6.7
--- a/flaskr/cache.py
+++ b/flaskr/cache.py
@@ -1,14 +1,17 @@
-# flaskr/cache.py — written 2015-04-12
-from werkzeug.contrib.cache import SimpleCache
+# flaskr/cache.py — evolved by FORGE · ev-0042
+# Drop-in replacement: cachelib is the maintained successor
+# of werkzeug.contrib.cache — identical get/set/delete contract.
+from cachelib import SimpleCache

 cache = SimpleCache(threshold=500, default_timeout=300)

-def cached_posts(blog_id):
-    key = "posts::%s" % blog_id
+def cached_posts(blog_id: int):
+    key = f"posts::{blog_id}"
     rv = cache.get(key)
     if rv is None:
         rv = load_posts(blog_id)
         cache.set(key, rv)
     return rv

-def invalidate(blog_id):
-    cache.delete("posts::%s" % blog_id)
+def invalidate(blog_id: int) -> None:
+    cache.delete(f"posts::{blog_id}")
--- a/flaskr/blog.py
+++ b/flaskr/blog.py
@@ -12 +12 @@
-from werkzeug.contrib.cache import SimpleCache
+from cachelib import SimpleCache
"""

BEFORE_CODE = '''# flaskr/cache.py — written 2015-04-12
from werkzeug.contrib.cache import SimpleCache

cache = SimpleCache(threshold=500, default_timeout=300)

def cached_posts(blog_id):
    key = "posts::%s" % blog_id
    rv = cache.get(key)
    if rv is None:
        rv = load_posts(blog_id)
        cache.set(key, rv)
    return rv

def invalidate(blog_id):
    cache.delete("posts::%s" % blog_id)'''

AFTER_CODE = '''# flaskr/cache.py — evolved by FORGE · ev-0042
# Drop-in replacement: cachelib is the maintained successor
# of werkzeug.contrib.cache — identical get/set/delete contract.
from cachelib import SimpleCache

cache = SimpleCache(threshold=500, default_timeout=300)

def cached_posts(blog_id: int):
    key = f"posts::{blog_id}"
    rv = cache.get(key)
    if rv is None:
        rv = load_posts(blog_id)
        cache.set(key, rv)
    return rv

def invalidate(blog_id: int) -> None:
    cache.delete(f"posts::{blog_id}")'''

DOCKER_CMD = "docker run --rm --network=none \\\n  --read-only --tmpfs /tmp:rw,size=64m \\\n  --memory=512m --cpus=1.0 \\\n  -v ./flaskr-legacy:/src:ro \\\n  python:3.11-slim \\\n  pytest -q /src/tests --cov=flaskr"

SUITES = {
    "auth": ["login_ok", "login_bad_password", "logout_clears_session", "register_validates_email",
             "register_duplicate_user", "password_hash_roundtrip", "session_cookie_flags",
             "csrf_token_reject", "lockout_after_5_attempts"],
    "blog": ["create_post", "edit_post_owner_only", "delete_post_soft", "index_pagination",
             "draft_not_listed", "markdown_render_escape", "permalink_slug", "author_profile",
             "rss_feed_xml", "search_query_sanitized", "tag_filter", "comment_rate_limit"],
    "cache": ["set_get_roundtrip", "ttl_expiry", "delete_key", "threshold_eviction", "default_timeout",
              "multi_key_batch", "pickle_fallback", "unicode_keys", "internal_prune_order",
              "invalidate_on_publish", "contract_get_set_delete"],
    "db": ["connect_row_factory", "schema_init_idempotent", "migration_version", "transaction_rollback",
           "close_on_teardown", "query_param_binding", "busy_timeout_retry", "integrity_error_map"],
    "plugins": ["load_valid_plugin", "reject_bad_signature", "sandbox_import", "hook_registration",
                "unload_cleanup", "version_gate", "missing_manifest", "duplicate_name"],
}
SUITE_C = {"auth": CYAN, "blog": VIO, "cache": ACID, "db": AMB, "plugins": MAG}
FAIL_NAME = "cache::test_internal_prune_order"

# ------------------------------------------------------------- event tape --
def _ev(t, ag, lv, msg, kind=None, **data):
    return {"t": float(t), "ag": ag, "lv": lv, "msg": msg, "kind": kind, "data": data}

def build_events():
    E = []
    rng = random.Random(42)
    for i, (name, ag, s, e, _) in enumerate(PHASES):
        E.append(_ev(s + 0.05, ag, "sys", f"phase {i+1}/9 · {name.lower()} — engaged", "phase"))
    for t, m in [(0.3, "git clone --depth 50 · flaskr-legacy @ 8f3c21d (fork of pallets/flaskr, 2015)"),
                 (1.2, "tree-sitter: parsing 12 Python files…"), (2.4, "indexed 3,436 LOC · 214 symbols"),
                 (3.6, "resolved 24 import edges · 15 graph nodes"), (4.8, "history scan: 512 commits · hotspot flaskr.py (218 edits/yr)")]:
        E.append(_ev(t, "SCOUT", "info", m))
    for t, m in [(6.4, "lifting import graph → dependency model"), (8.2, "coupling matrix computed · mean fan-out 3.0"),
                 (10.2, "cycle detected: auth ↔ db (coupling 0.82)"), (11.6, "cycle detected: flaskr ↔ plugins"),
                 (13.0, "god-module flag: flaskr.py · CCN 218")]:
        E.append(_ev(t, "ATLAS", "info", m))
    for t, lv, m in [(14.5, "info", "resolving 7 direct pins against PyPI metadata"),
                     (16.0, "warn", "Werkzeug 0.16.1 — EOL since 2020 · contrib module removed upstream"),
                     (17.2, "err", "CVE-2023-25577 · CVE-2023-46136 exposure on pinned Werkzeug"),
                     (18.4, "err", "PyYAML 3.13 — CVE-2020-14343 (unsafe loader RCE)"),
                     (19.6, "warn", "Flask-Script 2.0.6 — abandoned 2017"), (20.8, "warn", "nose 1.3.7 — dead test runner")]:
        E.append(_ev(t, "SENTRY", lv, m))
    for i, iss in enumerate(ISSUES):
        E.append(_ev(22.6 + i * 0.62, iss["agent"], "warn" if iss["sev"] != "CRIT" else "err",
                     f"finding {i+1}/8 [{iss['sev']}] {iss['title']}", "issue", idx=i))
    for t, m in [(28.5, "evaluating 3 candidate strategies (adapter · vendored fork · full bump)"),
                 (29.8, "selected: drop-in cachelib adapter — contract-identical, minimal blast radius")]:
        E.append(_ev(t, "PATHFINDER", "plan", m))
    for i, (title, _, _, _, _) in enumerate(PLAN):
        E.append(_ev(30.8 + i * 0.6, "PATHFINDER", "plan", f"step {i+1}/5 · {title}", "plan_step", idx=i))
    E.append(_ev(33.8, "PATHFINDER", "plan", "branch molt/ev-0042-cachelib created from main@8f3c21d"))
    E.append(_ev(34.6, "PATHFINDER", "plan", "quality criteria bound: coverage · perf guardrail · diff budget · 0 new CVEs"))
    E.append(_ev(36.5, "FORGE", "gen", "local engine: Qwen2.5-Coder-14B @ llama.cpp · ctx 32k · no API key"))
    for t, path, loc in [(38.2, "requirements.txt", 1), (40.6, "flaskr/cache.py", 19), (43.0, "flaskr/blog.py", 3)]:
        E.append(_ev(t, "FORGE", "gen", f"generated {path} (+{loc} LOC) · commit staged", "file", path=path, loc=loc))
    E.append(_ev(44.8, "FORGE", "gen", "diff sealed: 23 LOC across 3 files · AST-verified import rewrite"))
    E.append(_ev(46.4, "CRUCIBLE", "sys", "docker run --rm --network=none python:3.11-slim · read-only mount"))
    E.append(_ev(47.0, "CRUCIBLE", "sys", "pytest attempt 1/2 · 48 tests collected"))
    names = [(s, n) for s, ns in SUITES.items() for n in ns]
    for i, (s, n) in enumerate(names):
        full = f"{s}::test_{n}"
        ok = full != FAIL_NAME
        E.append(_ev(47.2 + i * 0.132, "CRUCIBLE", "ok" if ok else "err",
                     f"{'PASS' if ok else 'FAIL'} {full}", "test",
                     suite=s, name=f"test_{n}", ms=rng.randint(8, 240), ok=ok, attempt=1, idx=i))
    E.append(_ev(53.8, "CRUCIBLE", "err", "attempt 1: 47/48 · FAIL cache::test_internal_prune_order"))
    E.append(_ev(54.4, "FORGE", "gen", "diagnosis: white-box test asserted Werkzeug private _cache ordering"))
    E.append(_ev(55.6, "FORGE", "gen", "repair: test rewritten against public eviction contract · commit 9d41e2a"))
    E.append(_ev(56.6, "CRUCIBLE", "sys", "pytest attempt 2/2 · full suite rerun (no partial passes accepted)"))
    for i, (s, n) in enumerate(names):
        E.append(_ev(57.0 + i * 0.089, "CRUCIBLE", "ok", f"PASS {s}::test_{n}", "test",
                     suite=s, name=f"test_{n}", ms=rng.randint(8, 240), ok=True, attempt=2, idx=i))
    E.append(_ev(61.8, "CRUCIBLE", "ok", "attempt 2: 48/48 PASS · coverage 87.4% → 91.2%", "coverage"))
    for t, m in [(62.5, "A/B harness: 60s load profile @ 1.2k rps · identical seed both branches"),
                 (64.0, "p50 0.42 → 0.38 ms · p95 1.90 → 1.40 ms"), (66.0, "throughput 1,240 → 1,362 req/s"),
                 (68.0, "RSS 84.2 → 79.6 MB · cold import 412 → 368 ms")]:
        E.append(_ev(t, "CRUCIBLE", "info", m, "perf"))
    E.append(_ev(69.4, "CRUCIBLE", "ok", "verdict: +9.8% throughput · zero regressions beyond guardrail", "perf_done"))
    for t, m in [(70.4, "gate ✓ regression 48/48"), (71.0, "gate ✓ coverage floor"), (71.6, "gate ✓ performance guardrail"),
                 (72.2, "gate ✓ diff budget"), (72.8, "gate ✓ security audit — 0 new CVEs"),
                 (73.4, "gate ✓ API contract 12/12 probes"), (74.6, "evidence bundle sealed · sha 4c7f9e2")]:
        E.append(_ev(t, "ARBITER", "ok", m, "audit"))
    E.append(_ev(75.0, "ARBITER", "warn", "AWAITING HUMAN APPROVAL — production write-lock engaged", "gate"))
    E.sort(key=lambda e: e["t"])
    return E

EVENTS = build_events()
ETIMES = [e["t"] for e in EVENTS]
TEST_EVENTS = [e for e in EVENTS if e["kind"] == "test"]
ISSUE_TIMES = [e["t"] for e in EVENTS if e["kind"] == "issue"]
PLAN_TIMES = [e["t"] for e in EVENTS if e["kind"] == "plan_step"]
FILE_EVENTS = [e for e in EVENTS if e["kind"] == "file"]

def deploy_events(at):
    return [_ev(at + 0.5, "ARBITER", "ok", "approval token verified · merge --no-ff molt/ev-0042-cachelib → main", "audit"),
            _ev(at + 2.0, "ARBITER", "ok", "tag v1.4.0 · signed · protected-branch policy satisfied", "audit"),
            _ev(at + 3.2, "CRUCIBLE", "sys", "canary 5% · error rate 0.00% · p95 1.4 ms", "audit"),
            _ev(at + 5.0, "CRUCIBLE", "ok", "canary health checks green · 12/12 probes", "audit"),
            _ev(at + 6.4, "ARBITER", "ok", "promote 100% · fleet 12/12 healthy", "audit"),
            _ev(at + 7.4, "PATHFINDER", "plan", "evolution ledger updated · risk 72 → 31 · next candidate #0043", "audit"),
            _ev(at + 8.0, "ARBITER", "ok", "EVOLUTION #0042 COMPLETE — production modernized with human approval", "deployed")]

# --------------------------------------------------------------- graph -----
NODES = {
    "flaskr/flaskr.py":  dict(kind="int", loc=1842, ccn=218, risk=("warn", "warn"), mode="both", note="God module · 34 routes. Blueprint split queued (#0047)."),
    "flaskr/auth.py":    dict(kind="int", loc=214, ccn=34, risk=("warn", "warn"), mode="both", note="Circular import with db. Cycle break queued (#0044)."),
    "flaskr/db.py":      dict(kind="int", loc=187, ccn=22, risk=("warn", "warn"), mode="both", note="SQLite layer · imports auth for row hooks (cycle)."),
    "flaskr/blog.py":    dict(kind="int", loc=342, ccn=41, risk=("ok", "ok"), mode="both", note="Healthy module · cache import site rewritten in ev-0042."),
    "flaskr/cache.py":   dict(kind="int", loc=96, ccn=9, risk=("crit", "ok"), mode="both", note="MVP target: werkzeug.contrib.cache → cachelib (ev-0042)."),
    "flaskr/plugins.py": dict(kind="int", loc=158, ccn=26, risk=("warn", "warn"), mode="both", note="imp-based loader · removed in Py3.12 (#0043)."),
    "flaskr/utils.py":   dict(kind="int", loc=121, ccn=18, risk=("crit", "crit"), mode="both", note="Unsafe yaml.load + collections.abc drift (#0045/#0043)."),
    "flaskr/config.py":  dict(kind="int", loc=64, ccn=4, risk=("ok", "ok"), mode="both", note="Static configuration · clean."),
    "Flask 0.12.4":      dict(kind="ext", risk=("warn", "warn"), mode="both", note="2018 release · upgrade path blocked by ecosystem pins."),
    "Werkzeug 0.16.1":   dict(kind="ext", risk=("crit", "warn"), mode="both", note="EOL · pinned by contrib usage. ev-0042 unblocks the upgrade path."),
    "Jinja2 2.10":       dict(kind="ext", risk=("warn", "warn"), mode="both", note="Outdated · sandbox escapes fixed in later 2.x."),
    "PyYAML 3.13":       dict(kind="ext", risk=("crit", "crit"), mode="both", note="CVE-2020-14343 · unsafe loader RCE (#0045)."),
    "Flask-Script 2.0.6":dict(kind="ext", risk=("warn", "warn"), mode="both", note="Abandoned 2017 · migrate to Flask CLI (#0046)."),
    "nose 1.3.7":        dict(kind="ext", risk=("warn", "warn"), mode="both", note="Dead test runner · blocks Py ≥ 3.10 (#0046)."),
    "requests 2.19.1":   dict(kind="ext", risk=("warn", "warn"), mode="both", note="Outdated · bundled urllib3 CVEs."),
    "cachelib 0.13.0":   dict(kind="ext", risk=("extok", "extok"), mode="after", note="Maintained successor of werkzeug.contrib.cache · audited clean."),
}
EDGES = [
    ("flaskr/flaskr.py", "flaskr/auth.py", "both"), ("flaskr/flaskr.py", "flaskr/db.py", "both"),
    ("flaskr/flaskr.py", "flaskr/blog.py", "both"), ("flaskr/flaskr.py", "flaskr/cache.py", "both"),
    ("flaskr/flaskr.py", "flaskr/plugins.py", "both"), ("flaskr/flaskr.py", "flaskr/utils.py", "both"),
    ("flaskr/flaskr.py", "flaskr/config.py", "both"), ("flaskr/auth.py", "flaskr/db.py", "both"),
    ("flaskr/db.py", "flaskr/auth.py", "cycle"), ("flaskr/blog.py", "flaskr/cache.py", "both"),
    ("flaskr/blog.py", "flaskr/db.py", "both"), ("flaskr/plugins.py", "flaskr/flaskr.py", "cycle"),
    ("flaskr/db.py", "flaskr/config.py", "both"), ("flaskr/auth.py", "flaskr/utils.py", "both"),
    ("flaskr/blog.py", "flaskr/utils.py", "both"), ("flaskr/plugins.py", "flaskr/utils.py", "both"),
    ("flaskr/flaskr.py", "Flask 0.12.4", "both"), ("flaskr/flaskr.py", "Flask-Script 2.0.6", "risk"),
    ("flaskr/auth.py", "Flask 0.12.4", "both"), ("flaskr/flaskr.py", "Jinja2 2.10", "both"),
    ("flaskr/cache.py", "Werkzeug 0.16.1", "removed"), ("flaskr/cache.py", "cachelib 0.13.0", "after"),
    ("flaskr/utils.py", "PyYAML 3.13", "risk"), ("flaskr/blog.py", "requests 2.19.1", "both"),
    ("flaskr/flaskr.py", "nose 1.3.7", "risk"),
]
_G = nx.DiGraph()
_G.add_nodes_from(NODES.keys())
_G.add_edges_from([(s, d) for s, d, _ in EDGES])
_raw = nx.spring_layout(_G, seed=11, k=0.9, iterations=200)
_xs = [p[0] for p in _raw.values()]; _ys = [p[1] for p in _raw.values()]
_mx = max(max(_xs) - min(_xs), 1e-6); _my = max(max(_ys) - min(_ys), 1e-6)
POS = {n: ((p[0] - min(_xs)) / _mx * 2 - 1, (p[1] - min(_ys)) / _my * 2 - 1) for n, p in _raw.items()}
RISK_C = {"crit": RED, "warn": AMB, "ok": ACID, "extok": CYAN}
RISK_L = {"crit": "critical", "warn": "outdated / debt", "ok": "healthy (internal)", "extok": "healthy (external)"}

_x = np.linspace(0, 60, 120)
_rng = np.random.default_rng(7)
CURVE_BEFORE = 0.42 + 0.05 * np.sin(_x / 3) + _rng.normal(0, 0.03, 120) + 1.35 * np.exp(-((_x - 21) ** 2) / 3) + 1.1 * np.exp(-((_x - 43) ** 2) / 4)
CURVE_AFTER = 0.38 + 0.03 * np.sin(_x / 4) + _rng.normal(0, 0.015, 120) + 0.25 * np.exp(-((_x - 21) ** 2) / 3)

SCENES = [
    ("The patient", 7, "This is flaskr-legacy — a real-world Flask tutorial app frozen around 2015. Twelve files, 3,436 lines, seven pinned dependencies, and a cache module wired to an API that Werkzeug deleted years ago. It runs, but every year the maintenance tax compounds."),
    ("Diagnosis", 8, "SCOUT, ATLAS and SENTRY cross-examine the code: tree-sitter facts meet PyPI metadata and CVE feeds. Eight findings surface — a removed-module lock-in, two import cycles, an unsafe YAML loader, a dead test runner, and a 1,842-line god module. Each is scored by blast radius, not vibes."),
    ("The plan", 8, "PATHFINDER refuses the big-bang rewrite. It commits to five incremental steps on an isolated branch: add cachelib, generate a contract-identical adapter, AST-rewrite three import sites, then prove everything. Every step is independently revertible. Production is never touched."),
    ("Surgery", 8, "FORGE — a local open-source LLM, no API key, no code leaving the network — writes the replacement module. tree-sitter guarantees the import rewrites are structural, not regex guesswork. Total blast radius: 23 lines across 3 files."),
    ("Proof", 8, "CRUCIBLE locks the candidate in a network-isolated container and runs all 48 tests. Attempt one exposes a white-box test coupled to Werkzeug internals. FORGE repairs it against the public contract, and the full suite reruns: 48 of 48 green, coverage up to 91.2%."),
    ("Vitals", 8, "Same seed, same load, two branches. The evolved cache is faster where it matters: p95 down from 1.9 to 1.4 milliseconds, throughput up 9.8%, memory down 4.6 MB. Improvement is evidence, not a claim."),
    ("The gate", 8, "ARBITER seals the evidence bundle and stops. Every quality gate is green, but production stays write-locked. The autonomy loop proposes; a human disposes. One signed approval is the only key that opens the release."),
    ("Evolution complete", 7, "Approved, merged, canaried, promoted. Risk score falls from 72 to 31, the Werkzeug upgrade path is unblocked, and the ledger already queues the next evolution: imp → importlib. The system never stops studying itself."),
]
WT_CUM = [0.0]
for _, d, _ in SCENES: WT_CUM.append(WT_CUM[-1] + d)
WT_TOTAL = WT_CUM[-1]

REQ_TEXT = "streamlit\nplotly\npandas\nnumpy\nnetworkx\n"

# ------------------------------------------------------------- session -----
def init():
    for k, v in dict(t=1.2, playing=True, last=None, approval=None, extra=[], celebrated=False,
                     wt=0.0, wplay=True, queued=False, figs={}, src=None).items():
        ss.setdefault(k, v)
    if "scrub" not in ss: ss["scrub"] = 1.0

def reset_cb():
    ss.t = 1.2; ss.playing = True; ss.last = None; ss.approval = None
    ss.extra = []; ss.celebrated = False; ss.queued = False
    ss.wt = 0.0; ss.wplay = True; ss.scrub = 1.0; ss.figs = {}

def scrub_cb():
    ss.t = float(ss.scrub); ss.playing = False; ss.last = None

# ------------------------------------------------------------- derived -----
def emitted(t):
    i = bisect.bisect_right(ETIMES, t)
    return EVENTS[:i] + [e for e in ss.extra if e["t"] <= t]

def issue_count(t): return bisect.bisect_right(ISSUE_TIMES, t)
def plan_count(t): return bisect.bisect_right(PLAN_TIMES, t)
def files_done(t): return [e for e in FILE_EVENTS if e["t"] <= t]
def loc_done(t): return sum(e["data"]["loc"] for e in files_done(t))
def tests_done(t, attempt):
    return [e for e in TEST_EVENTS if e["data"]["attempt"] == attempt and e["t"] <= t]
def risk_score(t):
    if t < 46: return 72
    return round(72 - 41 * min((t - 46) / 29.0, 1.0))
def coverage(t): return 91.2 if t >= 61.8 else None

def phase_at(t):
    for i, (_, _, s, e, _) in enumerate(PHASES):
        if s <= t < e: return i, (t - s) / (e - s)
    return 8, 1.0

def gates_now(t):
    cov = coverage(t)
    rows = [
        ("Regression suite", 61.8, t >= 61.8, "48/48 passing · attempt 2" if t >= 61.8 else "suite running in sandbox…"),
        ("Coverage floor", 61.8, cov is not None and cov >= ss.get("cov_min", 85), f"{cov if cov is not None else '—'}% vs required ≥ {ss.get('cov_min', 85)}%"),
        ("Performance guardrail", 69.4, t >= 69.4, f"+9.8% throughput vs max regression −{ss.get('perf_tol', 2)}%"),
        ("Diff budget", 44.8, t >= 44.8 and 23 <= ss.get("diff_max", 150), f"23 LOC vs budget ≤ {ss.get('diff_max', 150)} LOC"),
        ("Security audit", 72.8, t >= 72.8, "0 new CVEs · cachelib 0.13.0 audited clean"),
        ("API contract", 73.4, t >= 73.4, "12/12 probes · get/set/delete parity verified"),
    ]
    out = []
    for name, et, ok, detail in rows:
        state = "pend" if t < et else ("pass" if ok else "fail")
        out.append((name, state, detail))
    return out

def gate_ready(t):
    return t >= GATE_T and all(s == "pass" for _, s, _ in gates_now(t))

def mission_status():
    t = ss.t; a = ss.approval
    if a:
        if a["decision"] == "rejected": return "PARKED", AMB
        return ("DEPLOYING", CYAN) if t - a["at"] < DEPLOY_DUR else ("EVOLVED", ACID)
    if t >= GATE_T: return "AWAITING APPROVAL", AMB
    return ("LIVE", ACID) if ss.playing else ("PAUSED", MUT)

def tick():
    now = time.monotonic(); last = ss.last; ss.last = now
    if last is None: return
    wall = min(now - last, 1.2)
    if ss.playing:
        t = ss.t + wall * float(ss.get("speed", 1.5))
        a = ss.approval
        if a is None: t = min(t, GATE_T)
        else: t = min(t, a["at"] + DEPLOY_DUR + 0.6)
        ss.t = t
        if a and a["decision"] == "approved" and t >= a["at"] + DEPLOY_DUR + 0.4:
            ss.playing = False
    if ss.get("nav") == NAV[6] and ss.wplay:
        ws = 2.0 if ss.get("wspeed") == "2×" else 1.0
        ss.wt = min(ss.wt + wall * ws, WT_TOTAL)
        if ss.wt >= WT_TOTAL: ss.wplay = False

# --------------------------------------------------------------- figs ------
PLOT_FONT = dict(family="IBM Plex Mono, monospace", color="#cfe6d8", size=11)
HOVER = dict(bgcolor="#0e1a14", bordercolor="#2e5c47", font=dict(color="#e6f4ea", family="IBM Plex Mono", size=12))

def fig_arch(mode, focus, sel, height=520):
    key = ("arch", mode, focus, sel, height)
    if key in ss.figs: return ss.figs[key]
    after = mode.startswith("After")
    groups = {"norm": [], "risk": [], "removed": [], "new": [], "cyc": []}
    for s, d, kind in EDGES:
        if kind == "removed" and after: continue
        if kind == "after" and not after: continue
        if kind == "after": g = "new"
        elif kind == "removed": g = "removed"
        elif kind == "cycle" and focus: g = "cyc"
        elif kind == "risk": g = "risk"
        else: g = "norm"
        groups[g].append((s, d))
    styles = {"norm": ("#2e5c47", 1.3, "solid", .75), "risk": (ORG, 1.8, "dot", .9),
              "removed": (RED, 2.6, "solid", .95), "new": (ACID, 2.8, "solid", 1.0), "cyc": (MAG, 2.8, "dash", 1.0)}
    traces = []
    for g, es in groups.items():
        if not es: continue
        xs, ys = [], []
        for s, d in es:
            xs += [POS[s][0], POS[d][0], None]; ys += [POS[s][1], POS[d][1], None]
        c, w, dash, op = styles[g]
        traces.append(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=c, width=w, dash=dash), opacity=op, hoverinfo="skip"))
    nodes = [n for n in NODES if NODES[n]["mode"] != "after" or after]
    cols = [RISK_C[NODES[n]["risk"][1 if after else 0]] for n in nodes]
    sizes = [(16 + (NODES[n]["loc"] ** 0.5) / 2.6) if NODES[n]["kind"] == "int" else 21 for n in nodes]
    syms = ["circle" if NODES[n]["kind"] == "int" else "diamond" for n in nodes]
    xs = [POS[n][0] for n in nodes]; ys = [POS[n][1] for n in nodes]
    traces.append(go.Scatter(x=xs, y=ys, mode="markers", marker=dict(size=[s * 2.1 for s in sizes], color=cols, symbol=syms), opacity=.14, hoverinfo="skip"))
    labels = [n.split("/")[-1] if NODES[n]["kind"] == "int" else n for n in nodes]
    hover = [f"<b>{n}</b><br>{'module · ' + str(NODES[n]['loc']) + ' LOC · CCN ' + str(NODES[n]['ccn']) if NODES[n]['kind'] == 'int' else 'external package'}<br>risk: {RISK_L[NODES[n]['risk'][1 if after else 0]]}<br>{NODES[n]['note']}" for n in nodes]
    traces.append(go.Scatter(x=xs, y=ys, mode="markers+text", text=labels, textposition="top center",
                             textfont=dict(size=10, color="#cfe6d8", family="IBM Plex Mono"),
                             marker=dict(size=sizes, color=cols, symbol=syms, line=dict(width=1.5, color="#0a130f")),
                             hovertemplate="%{hovertext}<extra></extra>", hovertext=hover))
    if sel in POS and sel in nodes:
        i = nodes.index(sel)
        traces.append(go.Scatter(x=[xs[i]], y=[ys[i]], mode="markers",
                                 marker=dict(size=sizes[i] + 15, symbol="circle-open", color=ACID, line=dict(width=3, color=ACID)), hoverinfo="skip"))
    fig = go.Figure(traces)
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=8, b=8), showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      xaxis=dict(visible=False, range=[-1.3, 1.3]), yaxis=dict(visible=False, range=[-1.3, 1.3]),
                      dragmode="pan", uirevision="arch", font=PLOT_FONT, hoverlabel=HOVER)
    ss.figs[key] = fig
    return fig

def _perf_layout(fig, h):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=PLOT_FONT, hoverlabel=HOVER, uirevision="perf",
                      legend=dict(orientation="h", y=1.12, x=0, font=dict(size=11)),
                      xaxis=dict(gridcolor="#142219", zeroline=False), yaxis=dict(gridcolor="#142219", zeroline=False))
    return fig

def fig_latency(h=300):
    key = ("lat", h)
    if key in ss.figs: return ss.figs[key]
    cats = ["p50", "p95", "p99"]
    fig = go.Figure([
        go.Bar(name="legacy", x=cats, y=[0.42, 1.90, 3.10], marker_color=AMB, marker_pattern_shape="/",
               text=["0.42 ms", "1.90 ms", "3.10 ms"], textposition="outside", textfont=dict(size=11)),
        go.Bar(name="evolved", x=cats, y=[0.38, 1.40, 2.20], marker_color=ACID,
               text=["0.38 ms", "1.40 ms", "2.20 ms"], textposition="outside", textfont=dict(size=11)),
    ])
    fig.update_layout(barmode="group", title=dict(text="Cache-hit latency (ms) — lower is better", font=dict(size=13)))
    fig = _perf_layout(fig, h); ss.figs[key] = fig; return fig

def fig_sys(h=300):
    key = ("sys", h)
    if key in ss.figs: return ss.figs[key]
    cats = ["Throughput", "Memory RSS", "Cold import"]
    fig = go.Figure([
        go.Bar(name="legacy", x=cats, y=[100, 100, 100], marker_color=AMB, marker_pattern_shape="/",
               text=["1,240 req/s", "84.2 MB", "412 ms"], textposition="outside", textfont=dict(size=11)),
        go.Bar(name="evolved", x=cats, y=[109.8, 94.5, 89.3], marker_color=CYAN,
               text=["1,362 req/s", "79.6 MB", "368 ms"], textposition="outside", textfont=dict(size=11)),
    ])
    fig.update_layout(barmode="group", title=dict(text="Relative to legacy baseline (%) — direct values labeled", font=dict(size=13)))
    fig = _perf_layout(fig, h); ss.figs[key] = fig; return fig

def fig_dist(h=260):
    key = ("dist", h)
    if key in ss.figs: return ss.figs[key]
    fig = go.Figure([
        go.Scatter(x=_x, y=CURVE_BEFORE, name="legacy · median latency", mode="lines",
                   line=dict(color=AMB, width=2, dash="dot"), fill="tozeroy", fillcolor="rgba(255,176,32,.08)"),
        go.Scatter(x=_x, y=CURVE_AFTER, name="evolved · median latency", mode="lines",
                   line=dict(color=ACID, width=2.4), fill="tozeroy", fillcolor="rgba(52,245,163,.10)"),
    ])
    fig.update_layout(title=dict(text="60-second same-seed load replay · latency (ms)", font=dict(size=13)),
                      xaxis_title="seconds", hovermode="x unified")
    fig = _perf_layout(fig, h); ss.figs[key] = fig; return fig

# ------------------------------------------------------------- renderers ---
LV_C = {"sys": CYAN, "info": MUT, "ok": ACID, "warn": AMB, "err": RED, "gen": MAG, "plan": VIO}

def render_strip():
    t = ss.t; label, color = mission_status(); a = ss.approval
    pi, pp = phase_at(t)
    ph_name = PHASES[pi][0]
    if a and a["decision"] == "approved":
        d = t - a["at"]
        ph_name = "Deploy · approved" if d < DEPLOY_DUR else "Evolution complete"
        pct = min(d / DEPLOY_DUR, 1) * 100; plabel = "deployment"
    elif a and a["decision"] == "rejected":
        pct = 100; plabel = "parked"
    else:
        pct = min(t / GATE_T, 1) * 100; plabel = "evolution"
    live = label in ("LIVE", "DEPLOYING")
    warnp = label == "AWAITING APPROVAL"
    dd = "warnp" if warnp else ("live" if live else "")
    c1, c2, c3, c4 = st.columns([5.4, 1, 1.15, 1])
    with c1:
        md(f'''<div class="card" style="margin-bottom:0;padding:12px 16px">
        <div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap">
          <span class="mono" style="font-size:12px;color:{color};font-weight:600"><span class="dot {dd}" style="background:{color}"></span>{label}</span>
          <span class="klabel">ev-0042</span>
          <span class="mono" style="font-size:12px;color:#cfe6d8">{esc(ph_name)}</span>
          <span class="mono" style="font-size:12px;color:{MUT}">T+{fmt_t(t)}</span>
        </div>
        <div style="margin-top:8px">{bar(pct)}</div>
        <div class="ksub" style="margin-top:4px">{plabel} progress · {pct:.0f}%</div></div>''')
    with c2:
        if btn("⏸ Pause" if ss.playing else "▶ Run", key="m_play"):
            ss.playing = not ss.playing; ss.last = None
    with c3:
        if btn("⏭ To gate", key="m_skip", disabled=(t >= GATE_T or a is not None), help="Fast-forward the simulation to the human approval gate."):
            ss.t = GATE_T; ss.scrub = GATE_T; ss.playing = True; ss.last = None
    with c4:
        btn("↺ Reset", key="m_reset", on_click=reset_cb)

def render_terminal(t, height=342):
    evs = emitted(t)[-70:]
    lines = []
    for e in reversed(evs):
        c = LV_C.get(e["lv"], MUT)
        lines.append(f'<div class="ln" style="border-left-color:{c}55"><span class="ts">[{fmt_t(e["t"])}]</span><span class="ag" style="color:{c}">{e["ag"]}</span><span style="color:{"#d7efe2" if e["lv"] in ("ok","err","warn") else "#a9c9b8"}">{esc(e["msg"])}</span></div>')
    md(f'<div class="term" style="height:{height}px">{"".join(lines)}</div>')

def agent_status(name, windows, t):
    a = ss.approval
    if name == "ARBITER":
        if a and a["decision"] == "approved":
            return ("deploying", CYAN) if t - a["at"] < DEPLOY_DUR else ("done", ACID)
        if a and a["decision"] == "rejected": return ("parked", AMB)
        if t >= GATE_T: return ("human gate", AMB)
    for s, e in windows:
        if s <= t < e: return ("working", ACID)
    if windows and t >= windows[-1][1]: return ("done", CYAN)
    if t >= windows[0][0]: return ("done", CYAN)
    return ("queued", MUT)

def render_agents(t):
    evs = emitted(t)
    cards = []
    for name, role, tool, wins in AGENTS:
        stt, c = agent_status(name, wins, t)
        task = next((e["msg"] for e in reversed(evs) if e["ag"] == name), role)
        toks = 0
        for s, e in wins:
            if t > s: toks += int(min(t, e) - s) * 230 + 400
        live = stt in ("working", "deploying")
        cards.append(f'''<div class="agent" style="border-color:{c}44">
        <div class="nm"><span class="dot {"live" if live else ""}" style="background:{c}"></span>{name}</div>
        <div class="rl">{role} · <span class="mono" style="font-size:10px">{tool}</span></div>
        <div class="tk">{chip(stt, c)} <span style="color:#7f9a8c">{toks:,} tok</span></div>
        <div class="tk" style="margin-top:5px;color:#9db8aa">{esc(task[:72])}</div></div>''')
    md(f'<div class="grid">{"".join(cards)}</div>')

def render_mission():
    t = ss.t
    pi, pp = phase_at(t)
    steps = []
    for i, s in enumerate(PH_SHORT):
        cls = "done" if (i < pi or t >= GATE_T) else ("act" if i == pi else "")
        ic = "✓" if cls == "done" else ("◉" if cls == "act" else "○")
        steps.append(f'<div class="step {cls}"><span class="ic">{ic}</span>{s}</div>')
    md(f'<div class="steps">{"".join(steps)}</div>')
    rk = risk_score(t); n_iss = issue_count(t)
    a2 = t >= 57.0
    tp = len([e for e in tests_done(t, 2 if a2 else 1) if e["data"]["ok"]])
    perf_v = "+9.8%" if t >= 69.4 else "—"
    loc = loc_done(t)
    kpis = [
        ("Risk score", str(rk), "target ≤ 35", ACID if rk <= 35 else RED),
        ("Findings", f"{n_iss}<span style='font-size:16px;color:{MUT}'>/8</span>", "scored by blast radius", AMB),
        ("Tests passing", f"{tp}<span style='font-size:16px;color:{MUT}'>/48</span>", f"attempt {'2 · final' if a2 else '1'}", ACID if tp == 48 else CYAN),
        ("Throughput Δ", perf_v, "same-seed A/B replay", ACID),
        ("Diff footprint", f"{loc}<span style='font-size:16px;color:{MUT}'> LOC</span>", "3 files · AST-verified", MAG),
    ]
    md('<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(160px,1fr))">' + "".join(
        f'<div class="card hov" style="margin-bottom:0"><div class="klabel">{k}</div><div class="kval" style="color:{c}">{v}</div><div class="ksub">{s}</div></div>'
        for k, v, s, c in kpis) + "</div>")
    st.write("")
    left, right = st.columns([7, 5])
    with left:
        md(f'<div class="klabel" style="margin-bottom:6px">▣ live evolution log · autonomous agents · local engine</div>')
        render_terminal(t)
    with right:
        name, owner, s, e, desc = PHASES[pi]
        a = ss.approval
        if a and a["decision"] == "approved":
            d = t - a["at"]
            desc = "Signed approval received. ARBITER merges through the protected-branch policy, tags the release, and CRUCIBLE watches a 5% canary before full promotion."
            name = "Approved deployment"; owner = "ARBITER · CRUCIBLE"; pp = min(d / DEPLOY_DUR, 1)
        elif t >= GATE_T and a is None:
            desc = "All evidence is sealed and every automatic gate is green. The pipeline is intentionally frozen: open the Release Gate tab and sign the approval to deploy. Nothing reaches production without you."
        md(f'''<div class="card"><div style="display:flex;justify-content:space-between;align-items:center">
        <div><div class="klabel">current phase {pi+1}/9</div><div style="font-family:'Space Grotesk';font-weight:700;font-size:17px;color:#eafff3">{esc(name)}</div></div>
        {chip(owner, VIO)}</div>
        <div style="margin:10px 0 6px">{bar(pp*100)}</div>
        <div style="font-size:12.5px;color:#a9c9b8;line-height:1.6">{esc(desc)}</div></div>''')
        render_agents(t)
    st.write("")
    md('<div class="klabel">timeline · drag to scrub the simulation (pauses the run)</div>')
    if ss.approval is None:
        if ss.playing: ss.scrub = round(min(t, GATE_T) * 2) / 2
        st.slider("Timeline", 0.0, GATE_T, step=0.5, key="scrub", on_change=scrub_cb,
                  label_visibility="collapsed", format="%.1fs")
    else:
        md(f'<div class="ksub">timeline locked — approval recorded at T+{fmt_t(ss.approval["at"])} · reset to replay</div>')

def render_architecture():
    t = ss.t
    md(f'<h2>🕸 Dependency intelligence {chip("15 nodes", CYAN)}{chip("24 edges", ACID)}{chip("2 cycles", MAG)}{chip("coupling 0.82", AMB)}{chip("3,436 LOC", VIO)}</h2>')
    c1, c2, c3 = st.columns([3, 2, 3])
    with c1:
        st.radio("State", ["Before · legacy", "After · ev-0042"], horizontal=True, key="arch_mode", label_visibility="collapsed")
    with c2:
        st.toggle("Highlight cycles", value=True, key="cycles")
    with c3:
        opts = ["flaskr/cache.py"] + [n for n in NODES if n != "flaskr/cache.py"]
        st.selectbox("Inspect node", opts, key="node_sel", label_visibility="collapsed")
    mode = ss.get("arch_mode", "Before · legacy"); after = mode.startswith("After")
    left, right = st.columns([8, 4])
    with left:
        if t < 8.2:
            md(f'<div class="card"><div class="klabel">ATLAS · lifting import graph</div>{bar((t-6)/2.2*100 if t>6 else 8)}<div class="shim"></div><div class="shim" style="width:70%"></div><div class="ksub" style="margin-top:6px">graph materializes as architecture discovery completes…</div></div>')
        show_fig(fig_arch(mode, ss.get("cycles", True), ss.get("node_sel", "flaskr/cache.py")), key="archfig")
        md(f'<div>{chip("● module", ACID)}{chip("◆ external", CYAN)}{chip("removed-API edge", RED)}{chip("risk edge", ORG)}{chip("cycle (highlighted)", MAG)}{chip("new in ev-0042", ACID)}<span class="ksub">drag to pan · hover nodes for evidence</span></div>')
    with right:
        sel = ss.get("node_sel", "flaskr/cache.py"); meta = NODES[sel]
        risk = meta["risk"][1 if after else 0]; c = RISK_C[risk]
        fins = sum(1 for s, d, k in EDGES if d == sel and (k != "after" or after) and (k != "removed" or not after))
        fouts = sum(1 for s, d, k in EDGES if s == sel and (k != "after" or after) and (k != "removed" or not after))
        rel = [i for i in ISSUES if sel.split("/")[-1].split(" ")[0] in i["file"]]
        relh = "".join(f'<div style="margin:6px 0">{chip(i["sev"], i["c"])}<span style="font-size:12px;color:#cfe6d8">{esc(i["title"])}</span></div>' for i in rel) or '<div class="ksub">no open findings on this node</div>'
        md(f'''<div class="card"><div class="klabel">node inspector</div>
        <div style="font-family:'Space Grotesk';font-weight:700;font-size:16px;color:#eafff3">{esc(sel)}</div>
        <div style="margin:6px 0">{chip(RISK_L[risk], c)}{chip("module" if meta["kind"]=="int" else "external", VIO)}</div>
        <div class="ksub">fan-in {fins} · fan-out {fouts}{f" · {meta['loc']} LOC · CCN {meta['ccn']}" if meta["kind"]=="int" else ""}</div>
        <div style="font-size:12.5px;color:#a9c9b8;margin-top:8px;line-height:1.6">{esc(meta["note"])}</div></div>
        <div class="card"><div class="klabel">related findings</div>{relh}</div>
        <div class="card"><div class="klabel">structural cycles</div>
        <div style="font-size:12.5px;color:#cfe6d8;margin:4px 0">{dot(MAG)}auth ↔ db <span class="ksub">· break queued #0044</span></div>
        <div style="font-size:12.5px;color:#cfe6d8">{dot(MAG)}flaskr ↔ plugins <span class="ksub">· resolved by #0043 loader rewrite</span></div></div>''')
    rows = "".join(
        f'<tr><td class="mono">{n}</td><td>{NODES[n]["loc"]:,}</td><td>{NODES[n]["ccn"]}</td>'
        f'<td>{sum(1 for s,d,k in EDGES if d==n and k!="after")}</td><td>{sum(1 for s,d,k in EDGES if s==n and k!="after")}</td>'
        f'<td>{chip(RISK_L[NODES[n]["risk"][1 if after else 0]], RISK_C[NODES[n]["risk"][1 if after else 0]])}</td></tr>'
        for n in NODES if NODES[n]["kind"] == "int")
    md(f'<div class="tbl" style="max-height:300px"><table><thead><tr><th>module</th><th>LOC</th><th>CCN</th><th>fan-in</th><th>fan-out</th><th>risk ({("after" if after else "before")})</th></tr></thead><tbody>{rows}</tbody></table></div>')

def render_findings():
    t = ss.t; n = issue_count(t)
    md(f'<h2>🔎 Findings & migration plan {chip(f"{n}/8 detected", AMB)}{chip("branch molt/ev-0042-cachelib", VIO)}</h2>')
    left, right = st.columns([7, 5])
    with left:
        if n == 0:
            md(f'<div class="card"><div class="klabel">pattern detectors warming up</div><div class="shim"></div><div class="shim" style="width:80%"></div><div class="shim" style="width:60%"></div><div class="ksub">findings appear live as ATLAS + SENTRY cross-reference AST facts with the dependency audit…</div></div>')
        for i, iss in enumerate(ISSUES[:n]):
            if iss["fix"] == "ev-0042":
                stt = ("FIXED · ev-0042", ACID) if t >= 61.8 else (("IN FLIGHT", MAG) if t >= 36 else ("OPEN", RED))
            else:
                stt = ("QUEUED " + iss["fix"], CYAN)
            md(f'''<div class="card hov" style="border-left:3px solid {iss['c']}">
            <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap">
              <div>{chip(iss["sev"], iss["c"])}<b style="color:#eafff3;font-size:13.5px">{esc(iss["title"])}</b></div>
              {chip(stt[0], stt[1])}</div>
            <div class="ksub" style="margin-top:4px">{esc(iss["file"])} · detected by {iss["agent"]}</div>
            <div class="ev">{esc(iss["ev"])}</div>
            <div style="font-size:12px;color:#a9c9b8">{esc(iss["note"])}</div></div>''')
        if 0 < n < 8:
            md(f'<div class="card"><div class="klabel">scanning · {n}/8 findings so far</div><div class="shim"></div></div>')
    with right:
        pc = plan_count(t)
        steps = ""
        for i, (title, detail, risk, c, commit) in enumerate(PLAN[:pc]):
            steps += f'''<div style="display:flex;gap:10px;margin:10px 0">
            <div class="mono" style="color:{c};font-weight:600;min-width:24px">{i+1:02d}</div>
            <div><b style="color:#eafff3;font-size:13px">{esc(title)}</b> {chip(risk, c)}{chip(commit, MUT)}
            <div style="font-size:12px;color:#a9c9b8;margin-top:2px">{esc(detail)}</div></div></div>'''
        if pc == 0:
            steps = '<div class="shim"></div><div class="shim" style="width:75%"></div><div class="ksub">PATHFINDER engages after detection…</div>'
        md(f'''<div class="card"><div class="klabel">incremental migration plan · ev-0042</div>{steps}
        <div class="ksub" style="margin-top:6px">{"base main@8f3c21d · every step atomic · rollback = git revert range" if t >= 33.8 else "isolated branch being prepared…"}</div></div>''')
        md(f'''<div class="card"><div class="klabel">bound quality criteria (live policy)</div>
        <div style="font-size:12.5px;color:#cfe6d8;line-height:2">
        {dot(ACID)}coverage ≥ {ss.get("cov_min", 85)}%<br>{dot(CYAN)}perf regression ≤ {ss.get("perf_tol", 2)}%<br>
        {dot(MAG)}diff ≤ {ss.get("diff_max", 150)} LOC<br>{dot(AMB)}0 new CVEs introduced<br>
        {dot(RED)}<b>human approval required — immutable</b></div></div>''')
        q = ""
        for qid, title in QUEUE:
            extra = chip("queued next", ACID) if (qid == "#0043" and ss.queued) else ""
            q += f'<div style="margin:6px 0;font-size:12.5px;color:#cfe6d8">{chip(qid, VIO)} {esc(title)} {extra}</div>'
        md(f'<div class="card"><div class="klabel">evolution queue · the loop never stops</div>{q}</div>')

def render_code_tests():
    t = ss.t
    fd = files_done(t)
    fchips = "".join(chip(f'{e["data"]["path"]} +{e["data"]["loc"]}', MAG) for e in fd) or chip("FORGE loading context…", MUT)
    md(f'<h2>🧬 Generated changes & regression proof {chip("23 LOC · 3 files", MAG)}{chip("network-isolated sandbox", CYAN)}</h2>')
    md(f'<div style="margin-bottom:8px">{fchips}</div>')
    left, right = st.columns([6, 6])
    with left:
        md('<div class="klabel" style="margin-bottom:6px">unified diff · branch molt/ev-0042-cachelib</div>')
        if t >= 43.0:
            st.code(DIFF, language="diff")
        else:
            md(f'<div class="card"><div class="klabel">FORGE · local Qwen2.5-Coder generating</div>{bar(max(0,(t-36)/7*100))}<div class="shim"></div><div class="shim" style="width:85%"></div><div class="shim" style="width:60%"></div><div class="ksub" style="margin-top:6px">context: 8 files · AST anchors locked · diff materializes per file…</div></div>')
        md(f'''<div class="card"><div class="klabel">execution sandbox · CRUCIBLE</div>
        <div style="margin:6px 0">{chip("--network=none", CYAN)}{chip("read-only mount", CYAN)}{chip("512m / 1 cpu", CYAN)}{chip("python:3.11-slim", VIO)}</div></div>''')
        st.code(DOCKER_CMD, language="bash")
    with right:
        md('<div class="klabel" style="margin-bottom:6px">flaskr/cache.py · before</div>')
        st.code(BEFORE_CODE, language="python")
        md('<div class="klabel" style="margin:6px 0">flaskr/cache.py · after (generated)</div>')
        if t >= 40.6:
            st.code(AFTER_CODE, language="python")
        else:
            md('<div class="card"><div class="shim"></div><div class="shim" style="width:70%"></div><div class="ksub">replacement module pending generation…</div></div>')
    st.write("")
    a2avail = t >= 57.0
    c1, c2 = st.columns([4, 8])
    with c1:
        if a2avail:
            st.radio("Test attempt", ["Attempt 1 · 47/48", "Attempt 2 · 48/48"], index=1, key="attempt",
                     horizontal=True, label_visibility="collapsed")
        else:
            md(chip("attempt 1 running" if t >= 47 else "suite scheduled", CYAN))
    attempt = 2 if (a2avail and ss.get("attempt", "").startswith("Attempt 2")) else 1
    rows = tests_done(t, attempt)
    npass = sum(1 for e in rows if e["data"]["ok"]); nfail = len(rows) - npass
    with c2:
        cov = coverage(t)
        md(f'''<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
        {chip(f"pass {npass}", ACID)}{chip(f"fail {nfail}", RED if nfail else MUT)}{chip(f"remaining {48-len(rows)}", MUT)}
        {chip(f"coverage {cov}%" if cov else "coverage pending", VIO)}</div>''')
    if t >= 53.8 and attempt == 1:
        md(f'<div class="card" style="border-left:3px solid {RED}"><b style="color:{RED}">attempt 1 · 47/48</b><span style="font-size:12.5px;color:#cfe6d8"> — cache::test_internal_prune_order asserted Werkzeug private internals. FORGE rewrote it against the public eviction contract (commit 9d41e2a); the full suite reruns. No partial passes accepted.</span></div>')
    if t >= 61.8:
        md(f'<div class="card" style="border-left:3px solid {ACID}"><b style="color:{ACID}">attempt 2 · 48/48 PASS</b><span style="font-size:12.5px;color:#cfe6d8"> — coverage 87.4% → 91.2% · 12/12 API contract probes green · evidence sealed for the release gate.</span></div>')
    if rows:
        trs = "".join(
            f'<tr><td class="mono" style="color:{MUT}">{e["data"]["idx"]+1:02d}</td>'
            f'<td>{chip(e["data"]["suite"], SUITE_C[e["data"]["suite"]])}</td>'
            f'<td class="mono">{esc(e["data"]["name"])}</td><td class="mono">{e["data"]["ms"]} ms</td>'
            f'<td style="color:{ACID if e["data"]["ok"] else RED};font-weight:700">{"✓ PASS" if e["data"]["ok"] else "✗ FAIL"}</td></tr>'
            for e in rows)
        md(f'<div class="tbl" style="max-height:300px"><table><thead><tr><th>#</th><th>suite</th><th>test</th><th>time</th><th>result</th></tr></thead><tbody>{trs}</tbody></table></div>')
        df = pd.DataFrame([{"suite": e["data"]["suite"], "test": e["data"]["name"], "ms": e["data"]["ms"],
                            "attempt": attempt, "result": "pass" if e["data"]["ok"] else "fail"} for e in rows])
        dl("⬇ Export test report (CSV)", df.to_csv(index=False), "molt_ev0042_tests.csv", "text/csv", "dl_tests")
    else:
        md('<div class="card"><div class="klabel">CRUCIBLE · provisioning sandbox</div><div class="shim"></div><div class="ksub">tests stream in live once the container starts…</div></div>')

def render_performance():
    t = ss.t
    md(f'<h2>📈 Before / after performance {chip("same-seed A/B replay", CYAN)}{chip("+9.8% throughput", ACID) if t >= 69.4 else chip("benchmark pending", MUT)}</h2>')
    if t < 62:
        md(f'<div class="card"><div class="klabel">A/B harness · scheduled after regression</div><div class="shim"></div><div class="shim" style="width:70%"></div><div class="ksub">identical 60s load profile replays against both branches once tests are green — no benchmarking on broken code.</div></div>')
        return
    if t < 69.4:
        md(f'<div class="card"><div class="klabel">CRUCIBLE · replaying 60s load @ 1.2k rps</div>{bar((t-62)/7.4*100)}<div class="shim"></div><div class="ksub" style="margin-top:6px">collecting latency percentiles, throughput, RSS, cold-import…</div></div>')
        return
    md(f'<div class="card" style="border-left:3px solid {ACID}"><b style="color:{ACID}">VERDICT · evolution improves the system.</b><span style="font-size:12.5px;color:#cfe6d8"> p95 −26% · throughput +9.8% · RSS −5.5% · cold import −10.7%. Zero metrics regress beyond the −{ss.get("perf_tol", 2)}% guardrail.</span></div>')
    c1, c2 = st.columns(2)
    with c1: show_fig(fig_latency(), key="latfig")
    with c2: show_fig(fig_sys(), key="sysfig")
    show_fig(fig_dist(), key="distfig")
    rows = ""
    for name, unit, b, a, better in PERF:
        delta = (a - b) / b * 100
        good = delta < 0 if better == "lower" else delta > 0
        c = ACID if good else RED
        rows += f'<tr><td>{name}</td><td class="mono">{b} {unit}</td><td class="mono">{a} {unit}</td><td class="mono" style="color:{c};font-weight:700">{delta:+.1f}%</td><td>{chip("improved" if good else "regressed", c)}</td></tr>'
    md(f'<div class="tbl"><table><thead><tr><th>metric</th><th>legacy</th><th>evolved</th><th>Δ</th><th>verdict</th></tr></thead><tbody>{rows}</tbody></table></div>')
    report = "# MOLT · ev-0042 performance report\n\n" + "\n".join(f"- {n}: {b} -> {a} {u}" for n, u, b, a, _ in PERF) + "\n\nVerdict: +9.8% throughput, zero guardrail regressions.\n"
    dl("⬇ Export performance report (MD)", report, "molt_ev0042_perf.md", "text/markdown", "dl_perf")

def render_release():
    t = ss.t; a = ss.approval
    md(f'<h2>🛡 Release gate {chip("production write-lock: ENGAGED", RED)}{chip("policy: human-approval-required · immutable", AMB)}</h2>')
    md(f'''<div class="card" style="border-left:3px solid {RED}"><span class="biglock">🔒</span>
    <b style="color:#eafff3;margin-left:8px">Nothing reaches production without a signed human approval.</b>
    <div style="font-size:12.5px;color:#a9c9b8;margin-top:4px">All agent work happens on isolated branches and sandboxes. The protected main branch rejects every write that lacks an approval token bound to the sealed evidence bundle.</div></div>''')
    gates = a["gates"] if (a and a["decision"] == "approved") else gates_now(t)
    rows = ""
    for name, state, detail in gates:
        ic, c = ("✓", ACID) if state == "pass" else (("✗", RED) if state == "fail" else ("…", MUT))
        rows += f'<div class="gaterow"><span class="mono" style="color:{c};font-weight:700;width:18px">{ic}</span><b style="color:#eafff3;min-width:190px">{name}</b><span style="color:#a9c9b8;font-size:12.5px">{esc(detail)}</span></div>'
    left, right = st.columns([6, 6])
    with left:
        md(f'<div class="card"><div class="klabel" style="margin-bottom:6px">quality gates {"· sealed at approval" if a and a["decision"]=="approved" else "· live evaluation"}</div>{rows}</div>')
        ready = gate_ready(t)
        if a is None:
            fails = [n for n, s, _ in gates if s == "fail"]
            if t < GATE_T:
                hint = f"gate opens after verification · T−{GATE_T - t:.0f}s (use ⏭ To gate to fast-forward)"
            elif fails:
                hint = "blocked by policy: " + ", ".join(fails) + " — adjust nothing in production; relax policy or re-plan"
            else:
                hint = "all automatic gates green — your signature is the last gate"
            md(f'''<div class="card" style="border-left:3px solid {AMB if not ready else ACID}">
            <div class="klabel">human approval · release manager</div>
            <div style="font-family:'Space Grotesk';font-weight:700;font-size:17px;color:{AMB if not ready else ACID};margin:4px 0">
            <span class="dot {"warnp" if not ready else "live"}" style="background:{AMB if not ready else ACID}"></span>
            {"AWAITING HUMAN APPROVAL" if t >= GATE_T else "VERIFICATION IN PROGRESS"}</div>
            <div class="ksub">{esc(hint)}</div></div>''')
            b1, b2 = st.columns(2)
            with b1:
                if btn("✅ Approve & deploy", key="approve", primary=True, disabled=not ready):
                    ss.approval = {"decision": "approved", "at": t, "gates": gates_now(t), "actor": "you · release manager"}
                    ss.extra = deploy_events(t)
                    ss.playing = True; ss.last = None
                    st.toast("Approval signed — deploying through protected policy", icon="🛡")
            with b2:
                if btn("🕓 Request changes", key="reject", disabled=t < GATE_T):
                    ss.approval = {"decision": "rejected", "at": t, "actor": "you · release manager"}
                    ss.extra = [_ev(t, "ARBITER", "warn", "changes requested by human · branch parked · evidence retained", "parked")]
                    ss.playing = False
                    st.toast("Evolution parked — branch and evidence retained", icon="🕓")
        elif a["decision"] == "rejected":
            md(f'''<div class="card" style="border-left:3px solid {AMB}"><b style="color:{AMB}">EVOLUTION PARKED</b>
            <div style="font-size:12.5px;color:#cfe6d8;margin-top:4px">Changes requested at T+{fmt_t(a["at"])}. Branch molt/ev-0042-cachelib and the sealed evidence bundle are retained for review. Production untouched — as always.</div></div>''')
            btn("↺ Start a new evolution run", key="park_reset", on_click=reset_cb)
        else:
            d = t - a["at"]; done = d >= DEPLOY_DUR
            md(f'''<div class="card" style="border-left:3px solid {ACID}"><b style="color:{ACID}">{"EVOLUTION #0042 DEPLOYED" if done else "DEPLOYING · APPROVED"}</b>
            <div class="ksub" style="margin:4px 0">signed by {esc(a["actor"])} at T+{fmt_t(a["at"])} · token bound to sha 4c7f9e2</div>
            {bar(min(d / DEPLOY_DUR, 1) * 100)}
            <div class="ksub" style="margin-top:4px">{"main@v1.4.0 · fleet 12/12 healthy · risk 72 → 31" if done else "merge → tag → canary 5% → promote 100%"}</div></div>''')
            if done:
                if btn("🧬 Queue evolution #0043 · imp → importlib", key="queue_next", primary=True, disabled=ss.queued):
                    ss.queued = True
                    ss.extra.append(_ev(t, "PATHFINDER", "plan", "evolution #0043 queued: imp → importlib (5-step draft prepared)", "audit"))
                    st.toast("Evolution #0043 queued — the loop continues", icon="🧬")
                if ss.queued: md(chip("#0043 queued · draft plan ready", ACID))
    with right:
        md('<div class="klabel" style="margin-bottom:6px">deployment pipeline</div>')
        if a and a["decision"] == "approved":
            dsteps = [("merge --no-ff → main", 0.5), ("tag v1.4.0 · signed", 2.0), ("canary 5%", 3.2),
                      ("health checks", 5.0), ("promote 100%", 6.4), ("ledger updated", 7.4)]
            d = t - a["at"]
            h = ""
            for name, off in dsteps:
                dn = d >= off
                h += f'<div class="gaterow"><span style="color:{ACID if dn else MUT};font-weight:700;width:18px">{"✓" if dn else "○"}</span><span style="color:{"#eafff3" if dn else MUT}">{name}</span><span class="ksub" style="margin-left:auto">T+{fmt_t(a["at"]+off)}</span></div>'
            md(f'<div class="card">{h}</div>')
        else:
            md('<div class="card"><div class="ksub">pipeline arms only after a signed approval — merge, tag, canary, promote.</div><div class="shim" style="opacity:.4"></div></div>')
        md('<div class="klabel" style="margin:8px 0 6px">audit trail · append-only</div>')
        evs = [e for e in emitted(t) if e["kind"] in ("audit", "gate", "deployed", "parked")]
        if a:
            evs = evs + [{"t": a["at"], "ag": "HUMAN", "lv": "ok" if a["decision"] == "approved" else "warn",
                          "msg": f"approval {'GRANTED' if a['decision']=='approved' else 'WITHHELD — changes requested'} · {a['actor']}"}]
            evs.sort(key=lambda e: e["t"])
        h = "".join(f'<tr><td class="mono" style="color:{MUT}">{fmt_t(e["t"])}</td><td class="mono" style="color:{CYAN if e["ag"]=="HUMAN" else VIO}">{e["ag"]}</td><td style="font-size:12px">{esc(e["msg"])}</td></tr>' for e in evs[-14:])
        md(f'<div class="tbl" style="max-height:330px"><table><thead><tr><th>time</th><th>actor</th><th>event</th></tr></thead><tbody>{h or "<tr><td colspan=3 class=ksub>entries appear as gates evaluate…</td></tr>"}</tbody></table></div>')

def render_walkthrough():
    wt = ss.wt
    idx = max(0, min(len(SCENES) - 1, bisect.bisect_right(WT_CUM, wt) - 1))
    title, dur, narr = SCENES[idx]
    elapsed = wt - WT_CUM[idx]
    md(f'<h2>▶ Recorded walkthrough · evolution #0042 {chip(f"scene {idx+1}/8", VIO)}{chip("auto-playing" if ss.wplay else "paused", ACID if ss.wplay else MUT)}</h2>')
    c1, c2, c3, c4, c5, c6 = st.columns([1, 1, 1.3, 1, 1, 2.4])
    with c1:
        if btn("⏮", key="w_restart", help="Restart walkthrough"): ss.wt = 0.0; ss.wplay = True
    with c2:
        if btn("◀", key="w_prev", help="Previous scene"): ss.wt = WT_CUM[max(0, idx - 1)]; ss.wplay = True
    with c3:
        if btn("⏸ Pause" if ss.wplay else "▶ Play", key="w_toggle"): ss.wplay = not ss.wplay
    with c4:
        if btn("▶▶", key="w_next", help="Next scene"):
            ss.wt = WT_CUM[min(len(SCENES) - 1, idx + 1)]; ss.wplay = True
    with c5:
        if btn("↺", key="w_replay", help="Replay from start"): ss.wt = 0.0; ss.wplay = True
    with c6:
        st.radio("Speed", ["1×", "2×"], horizontal=True, key="wspeed", label_visibility="collapsed")
    chips_cols = st.columns(8)
    for i, (stitle, _, _) in enumerate(SCENES):
        with chips_cols[i]:
            if btn(f"{i+1}", key=f"wj{i}", help=stitle, primary=(i == idx)):
                ss.wt = WT_CUM[i]; ss.wplay = True
    md(f'<div style="margin:6px 0">{bar(wt / WT_TOTAL * 100)}<div class="ksub" style="margin-top:4px">walkthrough {fmt_t(wt)} / {fmt_t(WT_TOTAL)} · scene progress {min(elapsed/dur,1)*100:.0f}%</div></div>')
    shown = narr[:int(elapsed * 46)]
    caret = '<span class="caret">&nbsp;</span>' if ss.wplay or len(shown) < len(narr) else ""
    md(f'''<div class="narr"><div class="klabel" style="margin-bottom:6px">scene {idx+1} · {esc(title)}</div>{esc(shown)}{caret}</div>''')
    st.write("")
    if idx == 0:
        show_fig(fig_arch("Before · legacy", True, "flaskr/cache.py", height=330), key="w_arch")
    elif idx == 1:
        h = "".join(f'<div class="gaterow">{chip(i["sev"], i["c"])}<b style="color:#eafff3;font-size:13px">{esc(i["title"])}</b><span class="ksub" style="margin-left:auto">{esc(i["file"])}</span></div>' for i in ISSUES)
        md(f'<div class="card">{h}</div>')
    elif idx == 2:
        h = "".join(f'<div class="gaterow"><span class="mono" style="color:{c};font-weight:700">{i+1:02d}</span><b style="color:#eafff3;font-size:13px">{esc(t)}</b>{chip(r, c)}<span class="ksub" style="margin-left:auto">{esc(cm)}</span></div>' for i, (t, _, r, c, cm) in enumerate(PLAN))
        md(f'<div class="card">{h}</div>')
    elif idx == 3:
        st.code(DIFF, language="diff")
    elif idx == 4:
        n = int(min(elapsed / dur, 1) * 48)
        cells = "".join(f'<span style="display:inline-block;width:17px;height:24px;border-radius:4px;margin:2px;background:{ACID if i < n else "#142219"};{"box-shadow:0 0 8px rgba(52,245,163,.5);" if i == n-1 else ""}"></span>' for i in range(48))
        md(f'<div class="card"><div class="klabel">regression sweep · {n}/48 green</div><div style="margin-top:8px">{cells}</div><div class="ksub" style="margin-top:8px">network-isolated container · full suite · no partial passes</div></div>')
    elif idx == 5:
        show_fig(fig_latency(h=300), key="w_lat")
    elif idx == 6:
        md(f'''<div class="card" style="text-align:center;padding:26px"><div class="biglock">🔒</div>
        <div style="font-family:'Space Grotesk';font-weight:700;font-size:19px;color:{AMB};margin:8px 0"><span class="dot warnp" style="background:{AMB}"></span>AWAITING HUMAN APPROVAL</div>
        <div class="ksub">6/6 automatic gates green · production write-lock engaged · autonomy proposes, humans dispose</div></div>''')
    else:
        md(f'''<div class="card" style="text-align:center;padding:26px">
        <div style="font-family:'Space Grotesk';font-weight:700;font-size:30px;color:#eafff3">risk <span style="color:{RED}">72</span> → <span style="color:{ACID}">31</span></div>
        <div class="ksub" style="margin:8px 0">48/48 tests · +9.8% throughput · 23 LOC · full audit trail · v1.4.0 live</div>
        {chip("next: #0043 imp → importlib", VIO)}{chip("the loop never stops", ACID)}</div>''')
    transcript = "# MOLT · evolution #0042 — walkthrough transcript\n\n" + "\n\n".join(f"## Scene {i+1}: {t}\n{n}" for i, (t, _, n) in enumerate(SCENES))
    dl("⬇ Export walkthrough transcript (MD)", transcript, "molt_ev0042_walkthrough.md", "text/markdown", "dl_walk")
    if wt >= WT_TOTAL:
        md(f'<div class="card" style="border-left:3px solid {ACID}"><b style="color:{ACID}">Walkthrough complete.</b><span style="font-size:12.5px;color:#cfe6d8"> Press ↺ to replay, or open the Release Gate to sign a live approval yourself.</span></div>')

def render_source():
    md(f'<h2>📦 Source & setup {chip("single file", ACID)}{chip("no API key", CYAN)}{chip("runs offline", VIO)}</h2>')
    left, right = st.columns([5, 7])
    with left:
        md('<div class="klabel" style="margin-bottom:6px">1 · requirements.txt — hover the block, click the copy icon 📋</div>')
        st.code(REQ_TEXT, language="text")
        dl("⬇ requirements.txt", REQ_TEXT, "requirements.txt", "text/plain", "dl_req")
        md('<div class="klabel" style="margin:12px 0 6px">2 · run it</div>')
        st.code("pip install -r requirements.txt\nstreamlit run app.py", language="bash")
        md(f'''<div class="card"><div class="klabel">execution engine · production wiring</div>
        <div style="font-size:12.5px;color:#cfe6d8;line-height:2">
        {dot(ACID)}<b>Local LLM</b> — Qwen2.5-Coder via llama.cpp / Ollama · code never leaves the network<br>
        {dot(CYAN)}<b>tree-sitter</b> — structural parsing & AST-anchored edits<br>
        {dot(VIO)}<b>Git</b> — isolated branches, atomic commits, revertible steps<br>
        {dot(MAG)}<b>Containers</b> — docker --network=none test sandboxes<br>
        {dot(AMB)}<b>NetworkX</b> — dependency graph & cycle analysis<br>
        {dot(ORG)}<b>ARBITER</b> — immutable human-approval policy on production</div></div>''')
        md(f'''<div class="card" style="border-left:3px solid {CYAN}"><div class="klabel">demo disclosure</div>
        <div style="font-size:12px;color:#a9c9b8;line-height:1.6">This build replays a recorded, deterministic evolution run (#0042) so the full pipeline is observable instantly with zero setup. Identical inputs → identical results. Point FORGE at a local engine endpoint to run live generations against your own repository — the safety model is unchanged.</div></div>''')
    with right:
        md('<div class="klabel" style="margin-bottom:6px">app.py — complete platform source · copy icon 📋 puts it all on your clipboard</div>')
        if ss.src is None:
            try: ss.src = Path(__file__).read_text(encoding="utf-8")
            except Exception: ss.src = "# source unavailable in this runtime"
        st.code(ss.src, language="python", line_numbers=False)
        dl("⬇ app.py", ss.src, "app.py", "text/x-python", "dl_app")

# ------------------------------------------------------------- chrome ------
LOGO = '''<svg viewBox="0 0 48 48" width="46" height="46" style="flex:none"><defs><linearGradient id="mlg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#34f5a3"/><stop offset="1" stop-color="#29c5ff"/></linearGradient></defs><path d="M24 4a20 20 0 1 0 20 20" fill="none" stroke="url(#mlg)" stroke-width="4" stroke-linecap="round"/><path d="M24 12a12 12 0 1 0 12 12" fill="none" stroke="#ff4fd8" stroke-width="3.5" stroke-linecap="round" opacity="0.9"/><path d="M24 19a5 5 0 1 0 5 5" fill="none" stroke="#ffb020" stroke-width="3" stroke-linecap="round"/></svg>'''

def render_hero():
    md(f'''<div class="hero"><div style="display:flex;gap:16px;align-items:center;flex-wrap:wrap">{LOGO}
    <div style="flex:1;min-width:260px"><div class="brand">MOLT <em>· Autonomous Software Evolution Intelligence</em></div>
    <div class="sub">An autonomous software engineer that continuously studies your system, proposes safe architectural improvements, proves them in isolation — and never touches production without your signature.</div></div>
    <div style="text-align:right">{chip("local engine · no API key", ACID)}<br>{chip("production write-lock", RED)}{chip("ev-0042 · flaskr-legacy", VIO)}</div>
    </div></div>''')

def render_sidebar():
    with st.sidebar:
        md(f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:10px">{LOGO}<div><div style="font-family:Space Grotesk;font-weight:700;font-size:19px;color:#eafff3">MOLT</div><div class="klabel">mission control</div></div></div>')
        md(f'''<div class="card"><div class="klabel">subject repository</div>
        <div style="font-family:'Space Grotesk';font-weight:700;color:#eafff3">flaskr-legacy</div>
        <div class="ksub">fork of pallets/flaskr · 2015 snapshot</div>
        <div class="ksub">base main@8f3c21d · 12 files · 3,436 LOC</div>
        <div style="margin-top:6px">{chip("main · protected", RED)}{chip("molt/ev-0042-cachelib", VIO)}</div></div>''')
        md(f'''<div class="card"><div class="klabel">execution engine</div>
        <div style="font-size:12.5px;color:#cfe6d8">Qwen2.5-Coder-14B · llama.cpp</div>
        <div style="margin-top:5px">{chip("100% local", ACID)}{chip("offline-capable", CYAN)}{chip("no API key", VIO)}</div></div>''')
        md('<div class="klabel" style="margin:10px 0 4px">evolution policy · live</div>')
        st.toggle("Human approval required", value=True, disabled=True, key="policy_lock",
                  help="Immutable safety policy. MOLT never writes to production without a signed human approval.")
        md(f'<div class="ksub" style="margin:-4px 0 8px">🔒 locked by design — cannot be disabled</div>')
        locked = ss.approval is not None
        st.slider("Coverage floor (%)", 80, 95, 85, key="cov_min", disabled=locked)
        st.slider("Max perf regression (%)", 0, 10, 2, key="perf_tol", disabled=locked)
        st.slider("Diff budget (LOC)", 20, 300, 150, step=5, key="diff_max", disabled=locked)
        if locked: md('<div class="ksub">policy sealed at approval · applies to next evolution after reset</div>')
        md('<div class="klabel" style="margin:10px 0 4px">simulation</div>')
        st.select_slider("Speed", options=[0.5, 1.0, 1.5, 2.0, 3.0, 4.0], value=1.5,
                         format_func=lambda v: f"{v:g}×", key="speed")
        b1, b2 = st.columns(2)
        with b1:
            if btn("⏸" if ss.playing else "▶", key="sb_play", help="Pause / resume the live run"):
                ss.playing = not ss.playing; ss.last = None
        with b2:
            btn("↺", key="sb_reset", help="Reset the evolution run", on_click=reset_cb)
        if btn("⏭ Fast-forward to approval gate", key="sb_skip", disabled=(ss.t >= GATE_T or ss.approval is not None)):
            ss.t = GATE_T; ss.scrub = GATE_T; ss.playing = True; ss.last = None
        if ss.queued: md(chip("queue: #0043 drafted", ACID))
        md('<div class="ksub" style="margin-top:12px">Demo mode: deterministic replay of evolution run #0042. Identical inputs → identical results. No external calls, no telemetry.</div>')

# ------------------------------------------------------------- live core ---
def _frag(fn):
    if _HAS_FRAG: return st.fragment(run_every=0.45)(fn)
    return fn

@_frag
def live_main():
    tick()
    a = ss.approval
    if a and a["decision"] == "approved" and ss.t - a["at"] >= DEPLOY_DUR and not ss.celebrated:
        ss.celebrated = True
        try: st.balloons()
        except Exception: pass
        st.toast("Evolution #0042 deployed · risk 72 → 31", icon="🧬")
    render_strip()
    st.write("")
    nav = ss.get("nav", NAV[0])
    if nav == NAV[0]: render_mission()
    elif nav == NAV[1]: render_architecture()
    elif nav == NAV[2]: render_findings()
    elif nav == NAV[3]: render_code_tests()
    elif nav == NAV[4]: render_performance()
    elif nav == NAV[5]: render_release()
    elif nav == NAV[6]: render_walkthrough()
    else: render_source()
    if not _HAS_FRAG and (ss.playing or (nav == NAV[6] and ss.wplay)):
        time.sleep(0.45)
        st.rerun()

def main():
    init()
    md(CSS)
    render_sidebar()
    render_hero()
    st.radio("Section", NAV, horizontal=True, key="nav", label_visibility="collapsed")
    st.write("")
    live_main()

main()