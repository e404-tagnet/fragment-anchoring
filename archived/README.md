<!-- TAGNET README HEADER — Catppuccin Mocha — do not edit by hand -->
<div align="center">

[![License](https://img.shields.io/github/license/e404-tagnet/fragment-anchoring?color=313244&labelColor=11111b&label=License&style=flat-square)](https://github.com/e404-tagnet/fragment-anchoring/blob/main/LICENSE)
[![Status](https://img.shields.io/badge/Status-archived-6c7086?labelColor=11111b&style=flat-square)](https://github.com/e404-tagnet/fragment-anchoring/pulse)
[![Repo](https://img.shields.io/badge/Repo-fragment-anchoring-94e2d5?labelColor=11111b&style=flat-square&logo=github&logoColor=94e2d5)](https://github.com/e404-tagnet/fragment-anchoring)
[![Tagnet](https://img.shields.io/badge/By-Tagnet-89dceb?labelColor=11111b&style=flat-square&logo=tag&logoColor=89dceb)](https://tagnet.dev)

</div>
<!-- TAGNET README HEADER — end -->

# archived: early Babel sketches

Unmaintained. Kept for reference only. **Do not expect these to run.**

This directory holds the first attempts at a Library of Babel, written before the
encoding was understood:

* `library-babel-v1.py`, `library-babel-v2.py`, `library-babel-v3.py` — successive
  sketches, each a rewrite of the last.
* `library_of_babel_full_clone.py` — a larger single-file attempt.
* `lib-bab-program/` — a core-plus-two-front-ends split (`library_of_babel_core.py`,
  `library_of_babel_gui.py`, `library_of_babel_webapp.py`) with its own README. This one
  is self-contained and internally consistent, but it predates the fix described below.

## Why they are archived

All of these shared the same defect: the address space was capped at a fixed number of
hexagons (`1,000,000` here, `1,312,000` in a later revision) instead of the real
`29**3200` pages a faithful Babel requires. With roughly 262 billion pages there are only
about seven characters' worth of distinct addresses, so encoding any longer text wrapped
around and `browse(search(x))` did not return `x`.

The working implementation now lives at [`../babel_core.py`](../babel_core.py) and is used
by both [`../library_of_babel_project`](../library_of_babel_project) and
[`../platonic-hypothesis`](../platonic-hypothesis). It is checked by
[`../tests/test_core.py`](../tests/test_core.py).

Two empty placeholder files were deleted as part of that cleanup.

<!-- TAGNET README FOOTER — start -->

<div align="center">

**Like this work? Fuel the next widget / experiment / scaffold.**

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-%23FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/tagnet.net)
[![Patreon](https://img.shields.io/badge/Support-Patreon-ff424d?logo=patreon&logoColor=white&style=for-the-badge)](https://www.patreon.com/VeritasExMachina?utm_campaign=creatorshare_creator)

<small>Crafted with caffeine, curiosity, and a Catppuccin palette · © e404-tagnet</small>

</div>
<!-- TAGNET README FOOTER — end -->
