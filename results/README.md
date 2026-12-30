# Run artifacts

The raw JSON behind every number in the top-level README. Committed so the claims can be
audited without pulling four embedding models and spending nine minutes of generation.

| file | what it is |
|---|---|
| `stage_one_convergence.json` | Stage One, 4 models × 132 concepts × 6 pairs, 1000 permutations each, plus controls |
| `stage_two_anchoring.json` | Stage Two, 7 passages × 3 conditions × 3 samples = 63 generations, with every generated text |
| `lever_test_count_based.json` | Lever test: neural vs no-gradient geometry, 10 pairs, 1000 permutations each |
| `stage_three_retrieval.json` | Stage Three, 48 unseen documents × 8 fragment levels = 384 queries, with the retrieved document for each |

## What these show

**Stage One — the premise holds.** All six model pairs agree well above chance:
anisotropy-controlled CKA 0.547–0.668, RSA 0.379–0.537, p = 0.001 on every pair (which is
the floor, not a measured limit). Controls are clean: the same space against a random
orthogonal rotation scores CKA 1.0000 while raw cosine on that identical pair reads
−0.0159, and two independent random spaces score 0.007.

What that does and does not mean. Four models with different architectures, parameter
counts and embedding dimensions arrange these 132 concepts similarly. That is real. It is
*not* evidence that the arrangement is fixed independently of training: shared training
data is a live rival explanation and this design cannot separate the two. The honest
statement is "convergent structure exists", not "attractors are Platonic".

Also note raw CKA in the same file is 0.98. That number is an artefact of anisotropy —
every model's embeddings share one dominant direction, and their mean cosine to their own
centroid is 0.54–0.89. Only `cka_centered` means anything. The raw value is kept visible
so the effect can be seen rather than hidden.

**Stage Two — the claim does not hold.** Anchored minus control fragment on similarity to
the held-out true continuation: **+0.180, p = 0.0622, n = 7.** Right direction, below
significance, and the attainable floor at n=7 is 0.0078, so this is a genuine failure to
reach significance rather than a flooring artefact.

Three things must be read carefully in that file:

1. `random_anchor` discrimination = 0.000 is a **manipulation check, not evidence.** That
   condition is fed a different passage's fragment, so its output is engineered to land
   near the decoy. It proves the prompt does something. Nothing more.
2. `topic_only` scores **higher than anchoring**: 0.824 vs 0.758 similarity, and 0.572 vs
   0.380 F1. That is a design flaw in the control. The topic is the book name (`Genesis`,
   `John`), which is itself a retrieval index into the model's memory — naming John
   retrieves John 1:1 harder than quoting its opening fragment does. The control must use
   a neutral topic before that comparison can be interpreted.
3. The fragment does genuinely shift generation toward its own neighbourhood. That part
   is real and reproducible. It is simply not enough to beat naming the source, and not
   enough to clear significance at this sample size.

**Stage Three — holds, as retrieval.** On 48 documents no model has seen, a fragment finds
the right one 100% of the time at verbatim, paraphrase and scrambled word order, 97.9% with
the proper noun removed, and 72.9% from only scattered content words. Two controls sit
exactly on the 12.5% within-domain chance rate: the bare topic label, and a phrase identical
across the whole domain. That the controls land exactly on chance is the evidence the task
is not trivially solvable — a fragment that only names the subject cannot separate a
document from its near-duplicate twin.

Why this does not contradict Stage Two: Stage Two measured *generation* on a text every
model has memorised; Stage Three measures *retrieval* on text no model has seen. Fragments
carry real identifying information. They do not steer a generator.

Caveat: the documents are synthetic and share a sentence template, so absolute accuracy is
optimistic and the twins are easier than real near-duplicates would be. The ordering between
fragment levels is the trustworthy part.

**Lever test — partly holds, and it narrows the claim.** Stage One's four models are all
similarity-trained embedders on web text, so their agreement is close to expected. Adding a
representation with no neural network and no gradient step (co-occurrence → PPMI → SVD, 1.8M
words of Gutenberg) recovers CKA\* 0.41 against each neural model at p = 0.001, versus 0.61
among the neural models themselves. So: not purely an artefact of similarity objectives, but
the neural models agree with each other noticeably more than with counting. Paradigm and
domain are confounded here — the count model reads nineteenth-century books, the neural
models read the web."

**Bottom line:** the premise holds at the representation level, and the fragment idea holds
as retrieval while failing as generation. Nothing here is a proof of
anything, and the Stage Two result needs more passages and a non-leaking control before it
can be called either way.


## Provenance

| | |
|---|---|
| repo commit | `28409c5` (pre-artifact commit; code unchanged since) |
| generated | 2026-12-28, UTC |
| host | Fedora 45, Ryzen 7 7840HS, CPU inference (no discrete GPU) |
| Stage One models | `all-minilm:latest`, `nomic-embed-text:latest`, `snowflake-arctic-embed:latest`, `mxbai-embed-large:latest` via Ollama |
| Stage Two generator | `cogito:8b`, temperature 0.9, top_p 0.95, num_predict 70 |
| Stage Two scorer | `nomic-embed-text:latest` |
| Stage Two ground truth | KJV via bible-api.com, fetched by `platonic-hypothesis/data/fetch_passages.py` |

## Reproduce

```bash
cd platonic-hypothesis
../.venv/bin/python experiments/stage_runner.py --stage 1      # ~45s
../.venv/bin/python experiments/stage_runner.py --stage 2      # ~9 min
```

Stage One is deterministic up to the permutation seeds, so it reproduces closely.
**Stage Two is sampling: it will not reproduce exactly.** Different seeds give different
generated text, and with n=7 passages the p-value will move. Treat the Stage Two file as
one draw from a noisy procedure, not as a fixed result. To make it tighter, raise
`samples_per_condition` and add passages in `data/passages.json`.

## Reading the files

Stage One: `pairs.<a>~<b>.cka_centered` is the primary metric (`observed`, `p_value`,
`null_mean`, `null_p95`). `cka_raw` is the uncentred version, kept to show the anisotropy
effect. `controls` holds the rotation and random-space checks — if
`controls.rotation_cka` is not 1.0 or `controls.random_cka_centered_max_abs` is not small,
the pairs should not be interpreted.

Stage Two: `conditions` holds the summary per condition; `comparisons` holds the paired
permutation tests; `trials` holds all 63 generations with `sim_true`, `sim_decoy`,
`discrimination` and `f1`, so any scoring choice can be re-derived or challenged.
