<!-- TAGNET README HEADER — Catppuccin Mocha — do not edit by hand -->
<div align="center">

[![License](https://img.shields.io/github/license/e404-tagnet/fragment-anchoring?color=313244&labelColor=11111b&label=License&style=flat-square)](https://github.com/e404-tagnet/fragment-anchoring/blob/main/LICENSE)
[![Status](https://img.shields.io/badge/Status-experimental-e0af68?labelColor=11111b&style=flat-square)](https://github.com/e404-tagnet/fragment-anchoring/pulse)
[![Repo](https://img.shields.io/badge/Repo-fragment-anchoring-94e2d5?labelColor=11111b&style=flat-square&logo=github&logoColor=94e2d5)](https://github.com/e404-tagnet/fragment-anchoring)
[![Tagnet](https://img.shields.io/badge/By-Tagnet-89dceb?labelColor=11111b&style=flat-square&logo=tag&logoColor=89dceb)](https://tagnet.dev)

</div>
<!-- TAGNET README HEADER — end -->

# Platonic hypothesis: two experiments

> **Status: archived — documented failure.** See the [top-level README](../README.md) and
> [PRIOR_ART.md](../PRIOR_ART.md). These stages reproduce published results and the generation
> claim failed. Kept as a record.

Three stages, all archived. Stage One asks whether different embedding models share a geometry. Stage Two
asks whether a known fragment steers generation toward the true continuation better than a
control. Stage Three asks whether a fragment retrieves the right document from a pool no
model has ever seen. Headline numbers and the honest verdict live in the
[top-level README](../README.md). This file covers how to run things.

## Install

```bash
python3 -m venv ../.venv && ../.venv/bin/pip install -r ../requirements.txt

# embedding models (Stage One needs at least two)
ollama pull all-minilm
ollama pull nomic-embed-text
ollama pull snowflake-arctic-embed
ollama pull mxbai-embed-large

# generator for Stage Two
ollama pull cogito:8b
```

All commands below assume the repo-root venv: activate it, or replace `python3` with
`../.venv/bin/python`.

## Run

```bash
python3 experiments/stage_runner.py                  # both stages
python3 experiments/stage_runner.py --stage 1        # convergence, ~45s
python3 experiments/stage_runner.py --stage 2        # anchoring, ~9 min
python3 experiments/stage_runner.py --stage 2 --max-passages 2   # quick check

python3 data/fetch_passages.py                       # refresh ground truth
python3 app.py                                       # web front end on :5000
```

Results are written to `experiment_logs/` as JSON and printed as tables. The process
exits non-zero if a stage raises — the previous version caught exceptions and exited 0.

## Stage One: what is measured

For every pair of real models, over the concept list in `config.py`:

* **CKA\*** — unbiased linear CKA on mean-centred representations. Primary metric.
* **CKA raw** — same, uncentred. Reported to show the anisotropy effect: 0.98 raw
  versus 0.55-0.67 centred on the same pairs.
* **RSA** — Spearman correlation of pairwise cosine-distance matrices.

Each has a permutation null (concept labels shuffled, 1,000 draws). Significance comes
from the null, not from a threshold someone picked.

Three controls must pass before the pairs mean anything:

1. a space against a random orthogonal rotation of itself — CKA 1.0, raw cosine ~0;
2. two independent Gaussian spaces — CKA ~0;
3. unbiased versus biased CKA on the same null data — the biased estimator returns
   0.74-0.89 where the unbiased one returns ~0.007.

Why unbiased: the common biased CKA implementation has a large positive floor at small
n / large d. With it, every pair of models looks converged. See the docstrings in
`embeddings/metrics.py`.

## Stage Two: what is measured

Ground truth is fetched, not typed: `data/fetch_passages.py` pulls KJV passages from
bible-api.com and stores reference, translation, source URL and fetch time alongside the
text.

Per passage: anchor = first 8 words, true continuation = the next 40 words (held out).
Three conditions, identical prompt for the first two, only the fragment differs:

| condition | prompt contains |
|---|---|
| `anchored` | this passage's leading fragment |
| `random_anchor` | another passage's leading fragment |
| `topic_only` | no fragment, only the source label |

Scored by embedding cosine to the true continuation, discrimination against a decoy
continuation from a different passage, and content-word F1. Paired sign-flipping
permutation test over passages (7 usable, so the p-value floor is 1/128 = 0.0078, which
is reported rather than hidden).

`topic_only` currently uses the book name as the topic. That is a design flaw: the book
name is itself a retrieval index, and it outperforms the fragment. Replace it with a
neutral topic before comparing.

## Tests

```bash
cd .. && python3 -m unittest discover -s tests -v
```

16 tests, no models required. They cover the Babel round-trip property, address
inversion, out-of-range rejection, and the metric invariants (CKA self/scale/rotation
invariance, zero baseline on random spaces at three dimensionalities, null detection).
Every bug listed below would have been caught by these.

CI (`.github/workflows/tests.yml`) runs them on every push across Python 3.10/3.12/3.13,
and additionally checks that everything compiles, that both Flask apps import and serve,
and that the committed `results/` JSON still has the expected shape with the rotation
control at 1.0. That last check is what stops the artifacts drifting away from the README.

## Layout

```
config.py                    models, concepts, conditions, control settings
app.py                       web front end, inline templates
embeddings/models.py         Ollama embedding client
embeddings/metrics.py        unbiased CKA, RSA, permutation nulls, controls
embeddings/convergence_test.py   Stage One
fragment_anchoring/anchoring.py  Stage Two (generation)
fragment_anchoring/corpus.py     Stage Three synthetic corpus and degraded fragments
fragment_anchoring/retrieval.py  Stage Three (retrieval)
experiments/stage_runner.py  orchestrator, non-zero exit on failure
data/fetch_passages.py       ground-truth fetcher
fragment-search-workbook.md  the manual method, unchanged in spirit
Positioning_*.md             original framing, each with a correction block on top
```

## Positioning documents

Both essays are retained as originally written, each with a correction block at the top.
The Babel essay's central argument is wrong: a uniform string space cannot test a
semantic claim. The Platonic essay's claim survives, its experimental plan did not.

<!-- TAGNET README FOOTER — start -->

<div align="center">

**Like this work? Fuel the next widget / experiment / scaffold.**

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-%23FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/tagnet.net)
[![Patreon](https://img.shields.io/badge/Support-Patreon-ff424d?logo=patreon&logoColor=white&style=for-the-badge)](https://www.patreon.com/VeritasExMachina?utm_campaign=creatorshare_creator)

<small>Crafted with caffeine, curiosity, and a Catppuccin palette · © e404-tagnet</small>

</div>
<!-- TAGNET README FOOTER — end -->
