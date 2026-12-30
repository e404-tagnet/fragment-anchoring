<!-- TAGNET README HEADER — Catppuccin Mocha — do not edit by hand -->
<div align="center">

[![License](https://img.shields.io/github/license/e404-tagnet/fragment-anchoring?color=313244&labelColor=11111b&label=License&style=flat-square)](https://github.com/e404-tagnet/fragment-anchoring/blob/main/LICENSE)
[![Status](https://img.shields.io/badge/Status-experimental-e0af68?labelColor=11111b&style=flat-square)](https://github.com/e404-tagnet/fragment-anchoring/pulse)
[![Version](https://img.shields.io/github/v/release/e404-tagnet/fragment-anchoring?color=313244&labelColor=11111b&label=Version&style=flat-square)](https://github.com/e404-tagnet/fragment-anchoring/releases)
[![Repo](https://img.shields.io/badge/Repo-fragment-anchoring-94e2d5?labelColor=11111b&style=flat-square&logo=github&logoColor=94e2d5)](https://github.com/e404-tagnet/fragment-anchoring)
[![Tagnet](https://img.shields.io/badge/By-Tagnet-89dceb?labelColor=11111b&style=flat-square&logo=tag&logoColor=89dceb)](https://tagnet.dev)

</div>
<!-- TAGNET README HEADER — end -->

# fragment-anchoring

> ## Status: archived — documented failure
>
> This repo was built to test one claim, and it did not establish it. It is kept as a record
> of what was tried, what was measured, and why none of it is novel, so the same ground is
> not walked twice. **Nothing here is a finding.** The code and artifacts remain so the claims
> can be audited rather than believed.
>
> * **Reproduction, not discovery.** Stage One and the lever test re-derive published results
>   — see [PRIOR_ART.md](PRIOR_ART.md).
> * **The positive-looking result is over-determined.** Count-based and neural spaces agree
>   because both factorise the same co-occurrence statistic.
> * **The interesting experiment was never run.** It needs a different *information source*
>   (vision, knowledge graph, human ratings), not a different algorithm.
> * **The transferable output is method, not findings**: [LESSONS.md](LESSONS.md).

A testbed for one claim: **semantic structure is not an artefact of how a model was
trained, so a fragment you already know can act as a coordinate that locates coherent
text you never indexed.**

## TL;DR

**Stage One says: yes, these models think in the same shape.**

Four genuinely different embedding models — a 22M-parameter one, a 137M one, and two
335M ones, built by different teams with different architectures and different embedding
dimensions — were each asked to place the same 132 words (`dog`, `river`, `mother`,
`truth`, `cold war`, …) as points in space.

The surprising part is that they agree. After removing one misleading effect — every one
of these models points its embeddings in roughly the same dominant direction, which fakes
high agreement (raw score 0.98 versus an honest 0.55–0.67) — the agreement is still far
above chance: **p = 0.001 on every pair**, with controls passing. Rotate one model's space
and its similarity to itself stays 1.0, while two unrelated random spaces score about 0.0.
So `dog` really does sit in a similar neighbourhood relative to `cat` and `wolf` in all
four. That is real, and it is the interesting part.

**What it does not say:** that this shape is a fixed fact of the universe. All four models
learned from overlapping web text. They may agree simply because they read the same books,
and this design cannot tell "structure inherent to meaning" apart from "shared diet". The
strong version needs models trained on deliberately disjoint data.

**Stage Two says: no, a remembered fragment is not a reliable search key.**

The idea was: quote `In the beginning was the Word`, and the model should continue into the
verse that actually follows, better than if you quote some other fragment. The fragment
does push it in the right direction — similarity to the real continuation was 0.758 versus
0.577 for a control fragment — but **p = 0.062** on 7 passages. That is not significant, and
with n=7 it is genuinely "cannot tell", not "only just missed".

Worse, it did **better** when given nothing but the book name: `write a passage in the style
of the King James Bible about John` scored 0.824. Naming the book is a stronger key than
quoting its opening words.

So: quoting a fragment works a little, loses to simply naming the source, and this run is
too small to call it either way.

**Stage Three says: yes, but as a retrieval key, not as a generator.**

Stage Two failed partly because it tested a text every model has memorised. Stage Three
asks the version that can actually be true: given 48 documents no model has ever seen, does
a half-remembered fragment find the right one?

It does. 100% when the wording is intact, 100% when the word order is scrambled, and still
72.9% when only scattered content words survive. Two controls pin the floor: the bare topic
label scores 12.5% and a phrase that is identical across the whole subject area also scores
12.5% — both exactly chance. So a fragment genuinely identifies a document, right up to the
point where the bit you remember is the part everything in that subject shares.

That resolves the apparent contradiction with Stage Two: fragments carry real identifying
information, they just do not steer generation.

**A caveat on Stage One that turned into its own experiment.** All four Stage One models are
*embedding* models, trained with an objective that explicitly pushes similar meanings
together, on overlapping web data, inside one architecture family. So their agreement is
partly a restatement of what they were built to do. To widen the gap, Stage One now also
includes a representation with no neural network and no gradient descent at all:
co-occurrence counting, PPMI, SVD, built from 1.8M words of public-domain books.

It recovers a real share of the geometry — CKA\* 0.41 against each neural model, all
p = 0.001, versus 0.61 among the neural models themselves. Roughly two thirds of the level,
from counting alone. So the agreement is not merely an artefact of similarity training, but
it is not the whole story either: the neural models agree with each other substantially more
than any of them agrees with counting.

**Why any of this matters:** the original code could not have told you either answer. Stage
One compared one model against a scrambled copy of itself, so it always reported failure.
Stage Two searched a library of random letters, where the phrase you want physically cannot
be found. Both were guaranteed to produce nothing. They now produce numbers, and the numbers
say the idea holds as retrieval and fails as generation.

### At a glance

Both experiments run with controls and permutation nulls.

| | result |
|---|---|
| **Stage One** — cross-model geometric agreement | **Supported.** All 6 model pairs above chance, p = 0.001. |
| **Stage Two** — fragment steers generation to the true continuation | **Not supported.** Right direction (+0.180), p = 0.0622, and a control beats it. |
| **Stage Three** — fragment retrieves the right *unseen* document | **Supported.** 100% verbatim, 72.9% with most words gone, both controls at chance. |
| **Lever test** — does a *no-gradient* representation share the geometry? | **Partly.** CKA\* 0.41 versus 0.61 neural–neural, all pairs p = 0.001. |

Neither result is a proof. See [Limits](#limits). What is **not** new here — checked against the
literature — is in [PRIOR_ART.md](PRIOR_ART.md), and what is worth carrying forward is in
[LESSONS.md](LESSONS.md).

## Results

Every number below is in [`results/`](results/README.md) as raw JSON, including all 63
generated texts, so the tables can be audited or re-scored without re-running anything.

Rerun with `../.venv/bin/python experiments/stage_runner.py --stage 1`. Stage One is
deterministic up to permutation seeds; **Stage Two is sampling and will not reproduce
exactly** — treat that file as one draw, not a fixed result.

### Stage One: four different models share a geometry

Models: `all-minilm` (22M params, 384d), `nomic-embed-text` (137M, 768d),
`snowflake-arctic-embed` (335M, 1024d), `mxbai-embed-large` (335M, 1024d).
132 concepts, 1,000 permutations per test.

| pair | CKA\* | p | CKA raw | RSA | p |
|---|---|---|---|---|---|
| minilm ~ nomic | 0.605 | 0.001 | 0.988 | 0.468 | 0.001 |
| minilm ~ arctic | 0.550 | 0.001 | 0.984 | 0.379 | 0.001 |
| minilm ~ mxbai | 0.625 | 0.001 | 0.987 | 0.537 | 0.001 |
| nomic ~ arctic | 0.547 | 0.001 | 0.997 | 0.380 | 0.001 |
| nomic ~ mxbai | 0.668 | 0.001 | 0.997 | 0.477 | 0.001 |
| arctic ~ mxbai | 0.617 | 0.001 | 0.998 | 0.505 | 0.001 |

CKA\* is anisotropy-controlled: raw CKA is 0.98 because every model's embeddings share
one dominant direction (mean cosine to centroid 0.54-0.89), which says nothing about
how concepts are arranged. Centred CKA is the number that answers the question.

Controls, which must pass before any pair above is interpretable:

| control | expectation | measured |
|---|---|---|
| same space vs random rotation | CKA = 1.0 | **1.0000** |
| same pair, raw cosine | the old metric: ~0 | **-0.0159** |
| two independent random spaces | CKA ≈ 0 | **0.007** |

### Stage Two: a fragment does not beat its controls

Generator `cogito:8b`, temperature 0.9, scorer `nomic-embed-text`. Eight KJV passages
fetched from bible-api.com, 7 usable (Proverbs 3:5-6 is 27 words, under the 48 needed);
anchor = first 8 words, true continuation = next 40 held out. 3 samples per condition
per passage, so 21 per condition.

| condition | n | similarity to truth | discrimination | lexical F1 |
|---|---|---|---|---|
| anchored | 21 | 0.758 | 0.905 | 0.380 |
| random_anchor (control) | 21 | 0.577 | 0.000 | 0.048 |
| topic_only (control) | 21 | **0.824** | 0.810 | **0.572** |

* **anchored vs control fragment: +0.180, p = 0.0622, n = 7.** Right direction,
  below significance. The attainable floor at n=7 is 0.0078, so this is a real
  failure to reach significance, not a flooring artefact.
* **`random_anchor` discrimination = 0.000 is a manipulation check, not evidence.**
  That condition is fed a different passage's fragment, so its output is engineered
  to land near the decoy. It proves the prompt does something. Nothing more.
* **`topic_only` beats anchoring.** It scores 0.824 to 0.758 on similarity and
  0.572 to 0.380 on F1. The reason is a design flaw: `topic` is the book name
  (`Genesis`, `John`), which is itself an index into the model's memory. Naming John
  retrieves John 1:1 harder than quoting its opening fragment does.

**Verdict: the anchoring claim is not supported by this run.** It needs more passages
for power and a neutral topic label before any comparison with `topic_only` means
anything.

### Lever test: a no-gradient representation shares most of the geometry

The four Stage One models are all similarity-trained embedders, so their agreement is close
to expected. Adding one condition from a different paradigm tests whether the geometry
survives without any optimisation at all: co-occurrence counting → PPMI → truncated SVD,
over 1.8M words of Project Gutenberg text, 121 concepts, no loss function, no gradient step.

| pair | CKA\* | p | RSA | p |
|---|---|---|---|---|
| count ~ minilm | 0.414 | 0.001 | 0.266 | 0.001 |
| count ~ nomic | 0.411 | 0.001 | 0.250 | 0.001 |
| count ~ arctic | 0.390 | 0.001 | 0.221 | 0.001 |
| count ~ mxbai | 0.438 | 0.001 | 0.304 | 0.001 |
| **neural ~ neural (mean of 6)** | **0.607** | 0.001 | **0.364** | 0.001 |
| **count ~ neural (mean of 4)** | **0.413** | 0.001 | **0.260** | 0.001 |

Counting recovers about two thirds of the level of agreement, with no shared tokenizer, no
shared training data and no optimisation. That is evidence the geometry is not purely a
product of similarity objectives. It also shows the neural models agree with each other
considerably more than any agrees with counting, so part of their agreement remains
objective-specific.

Caveats: the count-based model sees nineteenth-century books while the neural models see web
text, so paradigm and domain are confounded here — the honest next step is the same baseline
built on a web-like corpus. And the 8 multi-word concepts are excluded, leaving 121.

### Stage Three: a fragment finds an unseen document

48 synthetic documents, 6 domains × 8, including near-duplicate twins that differ only in
name, city, year and cycle count. Scorer `nomic-embed-text`. Chance is 2.1% over the pool
and 12.5% within a domain.

| fragment level | n | pool@1 | MRR | in-domain@1 | p |
|---|---|---|---|---|---|
| verbatim | 48 | 100.0% | 1.000 | 100.0% | <0.001 |
| no_name (proper noun removed) | 48 | 97.9% | 0.990 | 97.9% | <0.001 |
| light (words missing) | 48 | 91.7% | 0.951 | 91.7% | <0.001 |
| paraphrase (synonyms) | 48 | 100.0% | 1.000 | 100.0% | <0.001 |
| reordered (word order broken) | 48 | 100.0% | 1.000 | 100.0% | <0.001 |
| heavy (only scattered words) | 48 | 64.6% | 0.785 | 72.9% | <0.001 |
| **shared_fact (control)** | 48 | 12.5% | 0.330 | 12.5% | 0.565 |
| **topic_only (control)** | 48 | 6.2% | 0.187 | 12.5% | 0.565 |

Both controls land exactly on chance, which is the check that the task is not trivially
solvable: a fragment that only identifies the subject cannot tell a document from its twin.
The interesting row is `heavy` — 72.9% from a handful of disconnected words.

Caveat: the documents are synthetic and share a template, so absolute accuracy is
optimistic. The comparison between levels is the meaningful part.

## Why this is archived

Three honest reasons, in order of importance.

1. **It is not novel.** Every result here maps onto published work — Huh et al. (2024) for
   cross-model convergence, Levy & Goldberg (2014) and Bollegala et al. (2017) for the
   counting-versus-prediction equivalence, and established IR robustness work for the
   degradation ladder. [PRIOR_ART.md](PRIOR_ART.md) has the line-by-line accounting.
2. **The one positive result is close to a tautology.** Count-based and neural embeddings are
   both functions of word co-occurrence; agreement between them was over-determined before the
   experiment ran. Varying the algorithm while holding the information source fixed cannot
   test whether meaning has intrinsic geometry.
3. **The claim that mattered failed.** Fragments do not steer generation toward the truth
   (Stage Two: +0.180, p = 0.0622, n = 7, with a control scoring higher). They do work as
   retrieval keys, which was already known.

What survives is the harness and the methodological discipline, both catalogued in
[LESSONS.md](LESSONS.md). If this is ever restarted, the starting point is a source-varied
convergence test (text vs vision vs knowledge graph vs human ratings) with the falsifiable
prediction that agreement tracks concreteness — concrete concepts have visual referents,
abstract ones do not.

## Layout

```
babel_core.py                    # invertible 29**3200-page text store (demo, not evidence)
tests/test_core.py               # 16 tests: round-trip + metric invariants
results/                         # the run artifacts behind every number below
PRIOR_ART.md                     # what is already published, by experiment
LESSONS.md                       # methodological lessons carried forward
.github/workflows/tests.yml      # CI: parse, selfcheck, tests, app import, artifact shape
requirements.txt

platonic-hypothesis/
  config.py                      # models, concepts, passages, controls
  app.py                          # minimal web front end (inline templates)
  embeddings/
    models.py                    # real Ollama embedding models
    metrics.py                   # unbiased CKA, RSA, permutation nulls, controls
    convergence_test.py          # Stage One
  fragment_anchoring/
    anchoring.py                 # Stage Two
  experiments/stage_runner.py    # orchestrator
  fragment_anchoring/
    corpus.py                    # Stage Three synthetic corpus + degraded fragments
    retrieval.py                 # Stage Three
  embeddings/count_based.py      # no-gradient baseline: co-occurrence, PPMI, SVD
  experiments/lever_test.py      # neural vs no-gradient geometry
  data/fetch_corpus.sh           # fetches the 1.8M-word public-domain corpus
  data/fetch_passages.py         # ground truth from bible-api.com, with source URLs
  data/passages.json             # fetched KJV text
  data/synthetic_corpus.json     # 48 unseen documents + 384 queries
  fragment-search-workbook.md    # the manual method, still the honest description
  Positioning_*.md               # original framing, with correction blocks

library_of_babel_project/        # Babel demo web app
archived/                        # early sketches, kept for reference
```

## Quick start

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

ollama pull all-minilm && ollama pull nomic-embed-text
ollama pull snowflake-arctic-embed && ollama pull mxbai-embed-large
ollama pull cogito:8b

.venv/bin/python -m unittest discover -s tests -v   # 28 tests, no models needed

cd platonic-hypothesis                              # use ../.venv/bin/python throughout
../.venv/bin/python experiments/stage_runner.py --stage 1      # ~45s
../.venv/bin/python data/fetch_passages.py                     # refresh ground truth
../.venv/bin/python experiments/stage_runner.py --stage 2      # ~9 min
../.venv/bin/python experiments/stage_runner.py --stage 3      # ~15s
../.venv/bin/python app.py                                     # web front end:5000

cd ../library_of_babel_project && ../.venv/bin/python app.py   # Babel demo:5000
```
Two apps both default to port 5000; run one at a time.

## The Babel part, and why it is not the experiment

Babel is a uniform enumeration of strings. On a 3,200-character page the chance of any
phrase of length *k* appearing is 29^-k — about 10^-35 for an 8-word fragment. There is
no signal to find, so no experiment on Babel can confirm or refute anything about
semantics. Once the encoding is fixed so `browse(search(x))` really returns a page
containing *x*, search is arithmetic: text in, text out. That proves the encoder works,
which is worth having (`babel_core.py` does, verified by tests) and is not evidence.

The generative space that can answer the question is an autoregressive model. That is
what Stage Two uses.

## Updates & Changes

The repo was reviewed end to end. Before this pass the code could not produce a valid
result — both harnesses measured nothing, and three of the four entry points crashed or
silently returned empty. Everything below was rebuilt, and every claim was re-derived from
a real run. Grouped by area, before → after.

### Experiments

| | before | after |
|---|---|---|
| Stage One models | one model (`nomic-embed-text`) multiplied by four random orthogonal matrices | four real models: `all-minilm`, `nomic-embed-text`, `snowflake-arctic-embed`, `mxbai-embed-large` |
| Stage One metric | raw cross-model cosine | unbiased linear CKA + RSA, each with a 1000-permutation null |
| Stage One outcome | always "no convergence", whatever the truth | CKA\* 0.547–0.668, RSA 0.379–0.537, all pairs p = 0.001 |
| Stage Two space | the Library of Babel (uniform strings) | an autoregressive model (`cogito:8b`), which is what the workbook actually describes |
| Stage Two design | search, score, no control | anchored vs random-anchor vs topic-only, paired permutation test |
| Stage Two outcome | always 0 candidates | +0.180 similarity to truth, p = 0.0622, n = 7 — **not significant** |
| Ground truth | fragments guessed inside the code | KJV fetched from bible-api.com with source URLs stored |

Two metric traps found and fixed during that work, both of which would have produced false
positives:

* **The common biased CKA estimator has a large positive floor.** It scores 0.74 between
  two *independent* random spaces at n=132/d=384, and 0.89 at d=1024. Permuted labels also
  scored 0.75. With it, any two models would look converged. The unbiased U-statistic
  reads 0.007 on the same control.
* **Anisotropy inflates raw CKA to 0.98.** Every model's embeddings share one dominant
  direction (mean cosine to own centroid 0.54–0.89). Centred CKA is 0.55–0.67 on the same
  pairs. Raw is still printed beside it so the effect is visible.

### Code

* **The text store was not invertible.** The address space was capped at 262 billion
  pages (≈29^7.8), so only about seven characters were encodable and `browse(search(x))`
  never returned `x` — `abc` and `hello world` both failed. Now `29^3200`, bijective, and
  asserted by tests. Two divergent copies of the module were deleted; one core lives at
  the repo root.
* **A `SyntaxError` was committed** in `library_of_babel_project/library_of_babel_core.py`
  (unterminated f-string, line 74), so the "working Flask app" did not parse.
* **Stage Two could never succeed.** `search_by_content()` returned a `str` that
  `search.py` unpacked as a 2-tuple: it always raised, always returned 0 candidates, and
  still exited 0. Failures now propagate and the runner exits non-zero.
* **Results were never saved.** `convergence_passed` held a `numpy.bool_`, so `json.dump`
  raised after the report printed.
* **The web app referenced four templates that never existed** (`stage_one.html`,
  `stage_two.html`, …), so every route returned 500. Rewritten with inline templates.
* **Dependencies were unusable**: `requests` was missing entirely and `numpy==1.24.3` does
  not build past Python 3.11.

### Tests, CI and docs

* **16 tests** added, covering the round-trip property that was broken and the metric
  invariants (self/scale/rotation invariance, zero baseline on random spaces at three
  dimensionalities, null detection). Every bug on this page would have been caught.
* **CI** on Python 3.10 / 3.12 / 3.13: everything must compile, the store must pass its
  selfcheck, tests must pass, both apps must import and serve, and the committed
  `results/` JSON must keep its shape with the rotation control at 1.0.
* **`results/`** now ships both run artifacts with commentary, so the tables can be
  audited or re-scored without re-running anything.
* **Docs corrected**: status badges, the concept count (150 → 132), files that were listed
  but did not exist, an odd code fence that broke rendering, and six invented `0.85` / 85%
  success gates in the positioning essay — each struck through with the criterion actually
  used beside it.
* **Housekeeping**: empty placeholder files, a committed runtime output, a `.bak` and
  stray `__pycache__` removed.


## Limits

* Cross-model agreement cannot be separated from shared training data in this design.
  It needs models trained on disjoint corpora to make the "convergent structure" reading
  stick.
* 132 single-word concepts is a small stimulus set. CKA at n=132 has high variance.
* Stage Two is underpowered (7 passages) and its topic control leaks the source name.
* Stage Two measures recall of a famous text. A model that has memorised the KJV will
  score well here in a way that says nothing about navigating a space it has not seen.
* `cogito:8b` on CPU: ~8s per generation. Larger runs need real hardware.
* **Most of this is reproduction, not discovery.** Stage One re-runs the Platonic
  Representation Hypothesis at small scale with a narrower lever. The count-based lever test
  is close to what Levy & Goldberg (2014) and Bollegala et al. (2017) already establish: both
  spaces factorise the same co-occurrence statistic, so agreement is over-determined. Stage
  Three redoes a known query-robustness ablation. See [PRIOR_ART.md](PRIOR_ART.md) for the
  full accounting, including what would make it novel.

## License

GPL-3.0. See [LICENSE](./LICENSE).

<!-- TAGNET README FOOTER — start -->

<div align="center">

**Like this work? Fuel the next widget / experiment / scaffold.**

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-%23FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/tagnet.net)
[![Patreon](https://img.shields.io/badge/Support-Patreon-ff424d?logo=patreon&logoColor=white&style=for-the-badge)](https://www.patreon.com/VeritasExMachina?utm_campaign=creatorshare_creator)

<small>Crafted with caffeine, curiosity, and a Catppuccin palette · © e404-tagnet</small>

</div>
<!-- TAGNET README FOOTER — end -->
