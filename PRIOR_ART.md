# Prior art and what is actually new here

A double-check of the whole repo against the literature, because a repo that overclaims is
the exact failure this one was repaired from. Short version: **most of this is reproduction,
and one result is close to a theoretical prediction rather than a test.** The useful
contribution is the harness and the honesty of the controls, not a discovery.

## Verdict by experiment

| what this repo shows | prior art | verdict |
|---|---|---|
| Four embedding models agree geometrically (Stage One) | Huh et al. 2024, *The Platonic Representation Hypothesis* — convergence measured by kernel alignment across architectures and **modalities** | **Reproduction, at much smaller scale and with a narrower lever.** All four are similarity-trained transformers on web text. |
| A count-based space (PPMI + SVD) agrees with neural spaces at CKA\* 0.41 (lever test) | Levy & Goldberg 2014 — skip-gram with negative sampling *implicitly factorises shifted PMI*. Bollegala et al. 2017 — counting-based embeddings can be **linearly transformed** into prediction-based ones. Huh et al. 2024 Prop. F.1 — contrastive learners can represent the PMI kernel exactly under smoothness conditions | **Near-tautological.** Both are factorisations of the same co-occurrence statistic. Agreement is over-determined by construction, not evidence of intrinsic geometry. |
| A remembered fragment beats a random fragment but loses to the book name (Stage Two) | Long-standing results on topic/metadata priors in retrieval, and on memorisation in LLM prompting | **Anecdotal.** Not framed against a specific published baseline. |
| Degraded fragments retrieve unseen documents; topic and shared-phrase controls sit at chance (Stage Three) | Query-robustness literature: noise-robust dense retrieval (arXiv:2304.03401), QUARK (query-anchored aggregation for non-faithful queries), typo/OCR robustness studies | **Task is not new.** The clean part is the ablation: a within-domain chance baseline with near-duplicate twins. That is good experimental hygiene, not a new finding. |
| Term "fragment anchoring" | No established method by that name in retrieval or text reconstruction. The textual-criticism hits (Dead Sea Scrolls, cuneiform) concern *physical* fragment reconstruction and are unrelated. | **Name is unclaimed, concept overlaps partial/fuzzy query retrieval.** |

## The part that is genuinely reusable

Not a result — a method. Every experiment here ships with:

* a **permutation null** per comparison, so significance is measured rather than thresholded;
* a **rotation control** (CKA 1.0 where raw cosine reads 0.0) that catches measuring in
  coordinates instead of geometry;
* **anisotropy control**, because raw CKA reads 0.98 on real embeddings purely from a shared
  mean direction;
* the **unbiased CKA estimator**, since the common biased one scores 0.74 on independent
  random data and 0.75 on permuted labels;
* **chance-calibrated floor controls** in Stage Three, where two different weak queries both
  land exactly on the 12.5% within-domain chance rate — the check that the task is not
  trivially solvable;
* committed **artifacts** and CI that fails if they drift.

That collection is worth keeping and worth reusing. It is not a contribution to science.

## What would make this novel

The mistake in the first version was varying the *architecture*. The mistake in the lever
test was varying the *algorithm*. Neither changes the **information source** — every model in
this repo sees words in human text, so every pair of them is a function of the same
co-occurrence statistic. That is why agreement keeps coming out positive and why it keeps
being uninteresting.

A real test varies the source. Same concepts, four independent information channels:

1. **text co-occurrence** — done here;
2. **vision** — CLIP or DINOv2 image features for the same concepts. Huh et al. did this and
   it is where the claim actually bites;
3. **knowledge-graph structure** — ConceptNet or WordNet, whose edges are *human-authored*,
   not statistical;
4. **human similarity ratings** — SimLex-999, WordSim-353, MEN.

And then a prediction that is falsifiable and, as far as this check found, not already
settled: **convergence should be strong for concrete concepts and weak for abstract ones.**
`dog`, `river`, `hand` have visual referents that an image model can see; `truth`, `mercy`,
`justice`, `free will` have none, so a vision channel has nothing to align with. If agreement
across sources tracks concreteness, that supports the shared-reality story. If abstract
concepts converge just as strongly, the story is about language statistics, not reality.

That is the experiment worth running. It is not this repo's current experiments restated; it
is a different input.

## Sources

* Levy & Goldberg, *Neural Word Embedding as Implicit Matrix Factorization*, NeurIPS 2014.
* Baroni, Dinu & Kruszewski, *Don't count, predict!*, ACL 2014.
* Bollegala, Hayashi & Kawarabayashi, *Learning linear transformations between counting-based
  and prediction-based word embeddings*, PLOS ONE 2017.
* Huh, Cheung, Wang & Isola, *The Platonic Representation Hypothesis*, 2024 — arXiv:2405.07987.
* *Noise-Robust Dense Retrieval via Contrastive Alignment Post Training*, arXiv:2304.03401.
* *QUARK: Robust Retrieval under Non-Faithful Queries*, arXiv:2601.21049.
