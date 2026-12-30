<!-- TAGNET README HEADER — Catppuccin Mocha — do not edit by hand -->
<div align="center">

[![License](https://img.shields.io/github/license/e404-tagnet/fragment-anchoring?color=313244&labelColor=11111b&label=License&style=flat-square)](https://github.com/e404-tagnet/fragment-anchoring/blob/main/LICENSE)
[![Status](https://img.shields.io/badge/Status-demo-e0af68?labelColor=11111b&style=flat-square)](https://github.com/e404-tagnet/fragment-anchoring/pulse)
[![Repo](https://img.shields.io/badge/Repo-fragment-anchoring-94e2d5?labelColor=11111b&style=flat-square&logo=github&logoColor=94e2d5)](https://github.com/e404-tagnet/fragment-anchoring)
[![Tagnet](https://img.shields.io/badge/By-Tagnet-89dceb?labelColor=11111b&style=flat-square&logo=tag&logoColor=89dceb)](https://tagnet.dev)

</div>
<!-- TAGNET README HEADER — end -->

# Library of Babel: web demo

A Flask front end for the invertible text store in [`../babel_core.py`](../babel_core.py).

**This is a demo, not an experiment.** The space is a uniform enumeration of strings. It
is a good deterministic store and a good demonstration of a bijection. It is not
evidence for anything about semantic structure — see the
[top-level README](../README.md) for why, and for the experiment that can actually test
a semantic claim.

## Run

```bash
# from the repo root
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

cd library_of_babel_project && ../.venv/bin/python app.py
```

Then open http://127.0.0.1:5000. The platonic-hypothesis app also defaults to port 5000,
so run one at a time.

Optional environment variables: `BABEL_SECRET_KEY` (Flask session key, defaults to a dev
value) and `BABEL_DEBUG=1` (enables the Werkzeug debugger — keep it off on anything but
localhost).

## Routes

| route | what it does |
|---|---|
| `/` | the four forms |
| `/search` | address of the page whose text *begins* with your input |
| `/browse` | full page at an address |
| `/snippet` | address of a page where your snippet appears at a pseudo-random offset |
| `/random` | deterministic page from a seed, not addressable by text |
| `/config` | current constants |
| `/download` | the last page you generated |

## What the address means

`hexagon:wall:shelf:volume:page`, five 1-based parts, validated on input. The page space
is `29**3200`, so `hexagon` is a genuine arbitrary-precision integer of about 4,675
digits and a full address runs to roughly 4,685 characters. That is not a defect: a
Babel coordinate carries as much information as the page it points at. The result page
shows a truncated address and puts the full one in a copyable box.

Earlier revisions capped the space at 262 billion pages (about `29**7.8`), which meant
only around seven characters were encodable and `browse(search(x))` silently returned
something else entirely. `babel_core.py` is now correct for any input up to 3,200
characters, and `tests/test_core.py` checks exactly that property.

Search is arithmetic, not retrieval: the page's text *is* your input, right-padded with
spaces to 3,200 characters. Characters outside `a-z`, space, comma and period are
dropped.

## Files

```
app.py              Flask app, routes above
templates/          base.html, home.html, result.html, config.html
../babel_core.py    the store (single source of truth, used by both projects)
```

<!-- TAGNET README FOOTER — start -->

<div align="center">

**Like this work? Fuel the next widget / experiment / scaffold.**

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-%23FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/tagnet.net)
[![Patreon](https://img.shields.io/badge/Support-Patreon-ff424d?logo=patreon&logoColor=white&style=for-the-badge)](https://www.patreon.com/VeritasExMachina?utm_campaign=creatorshare_creator)

<small>Crafted with caffeine, curiosity, and a Catppuccin palette · © e404-tagnet</small>

</div>
<!-- TAGNET README FOOTER — end -->
