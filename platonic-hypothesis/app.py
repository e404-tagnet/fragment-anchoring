#!/usr/bin/env python3
"""Minimal web front end for the two stages.

Templates are inline on purpose: the previous revision referenced
templates/home.html, stage_one.html, stage_two.html and config.html that did not
exist, so every route 500'd. This app has no template directory to get wrong.

    python3 app.py            -> http://127.0.0.1:5000

Stage runs are synchronous and slow (Stage One ~45s, Stage Two minutes). The web
page limits Stage Two to two passages; use the CLI for a full run.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from flask import Flask, jsonify, request

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE.parent))

from config import FLASK_CONFIG, STAGE_ONE_CONFIG, STAGE_TWO_CONFIG
from embeddings.convergence_test import ConvergenceTest
from fragment_anchoring.anchoring import FragmentAnchoringTest

app = Flask(__name__)
app.secret_key = os.environ.get(FLASK_CONFIG["secret_key_env"], "dev-only-not-for-exposure")

PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>Platonic hypothesis</title>
<style>
 body{{font-family:system-ui,sans-serif;margin:0;background:#11111b;color:#cdd6f4}}
 main{{max-width:960px;margin:0 auto;padding:2rem}}
 h1{{color:#89dceb;font-size:1.4rem}}
 h2{{color:#94e2d5;font-size:1.05rem;margin-top:2rem}}
 pre{{background:#181825;border:1px solid #313244;padding:1rem;border-radius:8px;
      overflow-x:auto;font-size:.82rem;line-height:1.45}}
 button{{background:#89dceb;color:#11111b;border:0;padding:.6rem 1rem;border-radius:6px;
         font-weight:600;cursor:pointer}}
 button[disabled]{{opacity:.5;cursor:wait}}
 a{{color:#89b4fa}}
 .note{{color:#a6adc8;font-size:.85rem}}
</style></head><body><main>
<h1>Platonic representation hypothesis: convergence testbed</h1>
<p class="note">Stage One asks whether four different embedding models share a geometry.
Stage Two asks whether a known fragment steers generation toward the true continuation
better than a control fragment.</p>
<h2>Stage One: cross-model convergence</h2>
<button onclick="run('stage-one',this)">Run Stage One (~45s)</button>
<h2>Stage Two: fragment anchoring vs control</h2>
<button onclick="run('stage-two',this)">Run Stage Two, 2 passages (minutes)</button>
<h2>Output</h2>
<pre id="out">idle</pre>
<p class="note"><a href="/config">config</a></p>
<script>
async function run(route, btn){{
  const out=document.getElementById('out');
  btn.disabled=true; out.textContent='running '+route+'...';
  try{{
    const r=await fetch(route,{{method:'POST'}});
    const d=await r.json();
    out.textContent=d.report || JSON.stringify(d,null,2);
  }}catch(e){{out.textContent='error: '+e;}}
  btn.disabled=false;
}}
</script>
</main></body></html>"""


@app.route("/")
def home():
    return PAGE.format()


@app.route("/config")
def config_view():
    return jsonify({
        "stage_one": {
            "models": {k: v["model"] for k, v in STAGE_ONE_CONFIG["models"].items()},
            "n_concepts": len(STAGE_ONE_CONFIG["concepts"]),
            "n_permutations": STAGE_ONE_CONFIG["n_permutations"],
            "criteria": STAGE_ONE_CONFIG["criteria"],
        },
        "stage_two": {k: v for k, v in STAGE_TWO_CONFIG.items() if k != "passages_file"},
    })


@app.route("/stage-one", methods=["POST"])
def stage_one():
    try:
        test = ConvergenceTest(STAGE_ONE_CONFIG)
        test.run()
        test.save_results()
        return jsonify({"status": "ok", "report": test.report()})
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


@app.route("/stage-two", methods=["POST"])
def stage_two():
    try:
        test = FragmentAnchoringTest(STAGE_TWO_CONFIG)
        test.run(max_passages=2)
        test.save_results()
        return jsonify({"status": "ok", "report": test.report()})
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


if __name__ == "__main__":
    app.run(host=FLASK_CONFIG["host"], port=FLASK_CONFIG["port"], debug=FLASK_CONFIG["debug"])
