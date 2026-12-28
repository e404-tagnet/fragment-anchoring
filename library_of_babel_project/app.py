#!/usr/bin/env python3
"""Library of Babel demo web app.

A demo of the deterministic text store in ``babel_core.py``. Not evidence for any
claim about semantic structure: this space is uniform.
"""

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from flask import Flask, flash, redirect, render_template, request, send_file, url_for

import babel_core as C

app = Flask(__name__)
app.secret_key = os.environ.get("BABEL_SECRET_KEY", "dev-only-not-for-exposure")


def _render(title, address, content, extra=None):
    return render_template(
        "result.html",
        title=title,
        address_short=address.short() if hasattr(address, "short") else str(address),
        address_full=str(address),
        content=content,
        extra=extra,
    )


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/search", methods=["POST"])
def search():
    try:
        text = request.form.get("text", "")
        addr, page = C.search_and_browse(text)
        C.save_page(addr, page)
        return _render("Search result", addr, page,
                       extra="Page whose text begins with your input.")
    except Exception as exc:
        flash(str(exc))
        return redirect(url_for("home"))


@app.route("/browse", methods=["POST"])
def browse():
    try:
        addr = C.parse_address(request.form.get("address", ""))
        page = C.browse_by_address(addr)
        C.save_page(addr, page)
        return _render("Browse result", addr, page)
    except Exception as exc:
        flash(str(exc))
        return redirect(url_for("home"))


@app.route("/snippet", methods=["POST"])
def snippet():
    try:
        text = request.form.get("text", "")
        addr, page, offset = C.locate_snippet(text)
        C.save_page(addr, page)
        return _render("Snippet result", addr, page,
                       extra=f"Your snippet starts at character {offset} of this page.")
    except Exception as exc:
        flash(str(exc))
        return redirect(url_for("home"))


@app.route("/random", methods=["POST"])
def random_page():
    seed = request.form.get("seed", "")
    page = C.random_page_from_seed(C.stable_seed("random", seed))
    address = f"seed:{seed or '(empty)'}"
    C.save_page(address, page)
    return _render("Random page", address, page,
                   extra="Seeded and deterministic, but not addressable by text.")


@app.route("/config")
def config_view():
    config = "\n".join([
        f"ALPHABET     = {C.ALPHABET!r}",
        f"BASE         = {C.BASE}",
        f"PAGE_LEN     = {C.PAGE_LEN}",
        f"TOTAL_PAGES  = 29**{C.PAGE_LEN}  (~10**4682 pages)",
        f"HEXAGONS     = {str(C.HEXAGONS)[:24]}... ({len(str(C.HEXAGONS))} digits)",
        f"WALLS        = {C.WALLS}",
        f"SHELVES      = {C.SHELVES}",
        f"VOLUMES      = {C.VOLUMES}",
        f"PAGES        = {C.PAGES}",
        f"PAGES/HEX    = {C.PAGES_PER_HEXAGON}",
    ])
    return render_template("config.html", config=config)


@app.route("/download")
def download_file():
    path = Path("library_page.txt")
    if not path.exists():
        flash("No saved page yet.")
        return redirect(url_for("home"))
    return send_file(path, as_attachment=True, download_name="library_page.txt")


if __name__ == "__main__":
    app.run(debug=os.environ.get("BABEL_DEBUG") == "1")
