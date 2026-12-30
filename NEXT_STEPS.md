# Next steps

One page. Where the work stands, the three things worth doing next, and what each costs.

**Done:** Stage One (cross-model geometry, supported), Stage Two (generation, not supported),
Stage Three (retrieval, supported). All with controls, permutation nulls, artifacts in
`results/`, 24 tests, CI.

**Open:** every result rests on either synthetic text or models that share training data.
That is what the next three tasks buy down.

| # | task | estimate | what it decides |
|---|---|---|---|
| 1 | Stage Three on real documents | **1 day** | whether the retrieval result survives real text |
| 2 | Embedders trained on disjoint corpora | **3 days** (2 optimistic, 4 if models need to be bigger) | whether Stage One's shared geometry is real or just shared training data |
| 2b | Count-based baseline on a *web-like* corpus | **½ day** | separates paradigm from domain in the lever test |
| 3 | Fragment completion in weight space | **3–4 days** for the small version, **2 weeks** to scale | whether the idea transfers from text to weights |

Roughly one week for 1 + 2, then 2–3 weeks for 3.

---

## 1. Stage Three on real documents — 1 day

The current pool is synthetic and shares a sentence template, so 100% is optimistic. Re-run
the same eight-level ladder on 48 real documents with near-duplicate pairs.

| step | estimate |
|---|---|
| assemble 48 real docs with licensing that permits redistribution (public domain, CC-BY with attribution, arXiv abstracts) | 2 h |
| build the near-duplicate pairs (sibling sections of one page, versions of one paper) | 2 h |
| reuse `retrieval.py` unchanged, run, check controls still land at chance | 1 h |
| refresh artifact, tests, docs | 2 h |

**Done when:** the same table exists for real text and both floor controls are still at
chance. **Risk:** real documents have no natural twins. If they turn out too easy to tell
apart, the control weakens and this needs siblings or revisions instead of unrelated docs.

## 2. Embedders on disjoint corpora — 3 days

Stage One shows four models agree. It cannot tell "structure inherent to meaning" from
"same internet". Train four small embedders on deliberately disjoint data, identical
architecture and hyperparameters, and re-run the Stage One machinery.

| step | estimate |
|---|---|
| assemble four disjoint corpora (KJV, Python stdlib source, UK legislation, arXiv maths) | 4 h |
| training harness: one architecture, four datasets, nothing else varying | 1 day |
| re-run CKA/RSA with nulls and controls on the new models | 2 h |
| 2×2 extension (same data / different architecture) to separate the two causes | 4 h |
| write-up, artifact, CI guard | 4 h |

**Done when:** CKA\* between disjoint-data models is reported against its null and you can
say "structure survives" or "it was shared diet" with a number. **Risk:** small models on
small corpora may be too noisy to show anything, which pushes this to 4 days and possibly
GPU hours. That risk is the reason to do it early rather than late.

**Update:** the paradigm half of this is now done — the lever test added a no-gradient
co-occurrence representation and it recovers about two thirds of the neural agreement
(CKA\* 0.41 vs 0.61). What remains is the data half, and one confound: the count model reads
Gutenberg books while the neural models read the web. Task 2b is the cheap fix — rebuild the
count baseline on a web-like corpus (a web sample, or the same text the embedders saw) so
paradigm and domain stop being entangled.

## 3. Fragment completion in weight space — 3–4 days, then 2 weeks

The version of your idea that can be tested. A "fragment" is a known-good sub-network; the
question is whether it constrains the rest. Measure in **function, never in weight
distance** — permutation symmetry means two functionally identical networks sit enormous
distances apart, which is the rotation trap from Stage One repeating.

| step | estimate |
|---|---|
| MNIST MLP harness: freeze layer 1 from a trained net, re-init and retrain the rest | 1 day |
| controls: layer 1 from a different net, and from an untrained net | 4 h |
| 50+ runs, permutation test over models | 1 day |
| write-up and artifact | 4 h |
| *scale:* transformers, multi-layer fragments, partial-parameter fragments | *+2 weeks* |

**Done when:** the true-fragment condition beats both controls on accuracy with a p-value,
or decisively does not. **Risk:** it may be a known result — layer transplantation and model
stitching are established, so check that literature before writing code, not after.

---

## Not doing

**Neutral-topic rerun of Stage Two** (~½ day). Stage Three makes the same point on text that
cannot be solved by recall, so the rerun would tidy a result that no longer matters.

**Literal "Library of Babel for weights"** (enumeration of parameter vectors). Random weights
give random functions, so it dies the way the text version did. Weight space is not uniform
but it is symmetry-riddled, and the useful frame is a landmark in a landscape, not a catalogue.

## Order

1 → 2 → 3. Task 1 is a day and closes the loop on the newest result. Task 2 is the one that
decides whether the project has a thesis. Task 2 is independent of 1, so it can run in the
background while 1 is being finished.
