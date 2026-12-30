# Platonic Representation Hypothesis: Empirical Convergence of Semantic Attractors

> **Correction, added after review. Read this before the essay below.**
>
> The claim survives; the experimental plan in this document did not. What
> changed:
>
> * **The four "radically different models" were one model.** The previous
>   implementation embedded every concept with `nomic-embed-text` and multiplied
>   the result by four different random orthogonal matrices. Cosine between two
>   random rotations of the same vector is noise, so the harness reported
>   "convergence failed" no matter what the truth was. Stage One now uses four
>   genuinely different models: `all-minilm` (22M), `nomic-embed-text` (137M),
>   `snowflake-arctic-embed` (335M), `mxbai-embed-large` (335M).
> * **Raw cross-model cosine is the wrong metric.** It collapses when a space is
>   rotated or reflected, even if the geometry is identical. Measured here: the
>   same space against a random rotation scores cosine -0.016 and CKA 1.000.
>   Stage One now reports anisotropy-controlled linear CKA and RSA instead.
> * **CKA needs the unbiased estimator.** The biased version (the common
>   implementation) scored 0.74 between two *independent* random spaces at
>   n=132/d=384, rising to 0.89 at d=1024. That would have made every real pair
>   look converged. With the unbiased U-statistic the same control reads 0.007.
> * **0.85 was invented.** A raw cosine threshold of 0.85 was never calibrated
>   against anything. Significance is now determined by a permutation null, and
>   effect sizes are reported with their nulls rather than gated on a magic
>   number.
> * **"Proves" is too strong anywhere in this document.** Cross-model geometric
>   agreement is evidence of convergent representational structure. It is not
>   proof of fixed points independent of training, and the current design cannot
>   separate "shared geometry" from "shared training data".
>
> The essay below is retained as the original framing. See
> `embeddings/convergence_test.py` and the results section of the README for what
> is actually measured.


## Thesis

Different training mechanisms converge toward the same semantic attractor regions in embedding space. This is not coincidence or approximate similarity. It is empirical proof that attractors are fixed points in the topology of semantic space, independent of the path taken to reach them. We prove this by demonstrating convergence across radically different embedding models, then validate the principle using the Library of Babel as a text-space analog.

## The Core Claim

Train embedding models with different architectures, different training objectives, different corpora, different initializations. Despite these radical differences, the same semantic concepts will cluster in the same regions of embedding space. This convergence proves that attractors exist as mathematical facts, not emergent properties of specific training schemes. The topology is fixed. Different routes just arrive at the same destination.

If this convergence is real in embedding space, the same principle applies to generative text space. Fragment anchoring in the Library of Babel will show that coherent text clusters deterministically regardless of the generative path. Both phenomena reflect the same underlying mathematical truth: representation space has fixed attractors.

## Why This Matters

Current AI development treats embedding structure as contingent on training. Different models, different objectives, different data produce different representations. This is the working assumption.

If this hypothesis is true, that assumption is backwards. Semantic attractors are fixed. Different training just finds them via different routes. All roads lead to Rome.

This means:
- You can predict where semantic concepts will cluster without training
- You can design more efficient training by pointing toward known attractors
- You can validate new architectures against known regional structure
- You understand the fundamental topology of semantic space itself

This shifts from "build and discover" to "map and verify."

## The Experimental Strategy

### Stage One: Embedding Space Convergence

Train multiple embedding models with deliberately different specifications.

Test matrix:
- Model A: Transformer-based, contrastive loss (SimCLR-style), trained on general corpus
- Model B: CNN-based, triplet loss, trained on specialized corpus
- Model C: Language model embeddings, MLM objective, different data source
- Model D: Dimensional reduction from larger model (different approach entirely)

For each model, compute embeddings for a canonical set of semantic concepts (as implemented: 132 terms, 124 single words plus 8 multi-word phrases, covering objects, actions, relationships and abstractions; see `config.py`).

Measurement: compare whether the same concepts cluster in the same regions across all models.

Success criteria:
- ~~Cosine similarity between corresponding concept vectors across models exceeds 0.85~~
  **Superseded.** Raw cross-model cosine is not a usable criterion: an arbitrary rotation
  of one space drives it to ~0 while the geometry is unchanged. Measured here on the same
  pair: cosine −0.016 where CKA is 1.000. What is actually measured is
  anisotropy-controlled CKA and RSA, each against a permutation null at α = 0.01.
- Relative positioning is preserved (if concept X is close to concept Y in Model A, they
  remain close in Model B) — **this is what RSA tests**, and it is measured.
- This holds across different semantic domains: **not yet measured.** The domain
  breakdown was removed with the old harness and has not been rebuilt.
- **Measured result:** CKA\* 0.547–0.668, RSA 0.379–0.537, all six model pairs p = 0.001.

If this convergence exists empirically, attractors are real and training mechanism is irrelevant.

### Stage Two: Text Space Validation

Use the Library of Babel as a validation mirror.

Known fragments from canonical texts are anchored into the generative space using Fragment Anchoring methodology. The search mechanism queries and returns candidate text. Candidates are scored for coherence correlation with known sources.

Success criteria:
- Multiple independent fragment paths converge on the same source text — **not yet measured.**
- ~~Correlation with known passages exceeds 85% after three iteration cycles~~
  **Superseded.** This cannot be measured in the Library at all: Babel pages are uniform
  strings, and the chance of an 8-word phrase appearing on one page is about 29^-35. The
  test moved to an autoregressive model. Stage Two now measures embedding similarity
  between a generation and a held-out true continuation, with a control fragment and a
  paired permutation test over passages.
- This convergence is reproducible across different fragment sets — **not yet measured.**
- **Measured result:** anchored minus control fragment = +0.180 similarity, p = 0.0622,
  n = 7. Not significant, and a topic-only control scored higher (0.824 vs 0.758). The
  claim is not supported by the current run.

This proves the same attractor principle operates in text space. If Stage One showed embedding convergence, Stage Two shows the principle is substrate-independent.

### Stage Three: Topology Mapping

Once both stages validate convergence, the work shifts to mapping the actual attractor landscape.

You can now:
- Identify which regions cluster which semantic categories
- Specify the topology that determines where attractors sit
- Predict where new concepts will cluster based on their semantic properties
- Establish which information is present and which is structurally impossible

This is not vector prediction. This is regional prediction: where a concept must cluster given its semantic relationships to known attractors.

## The Mathematical Foundation

### Coherence as Determinism

Coherent text occupies a narrow region of possibility space. Not because it is rare, but because coherence is a mathematical constraint. Sequences that satisfy coherence requirements converge toward specific patterns.

This is not randomness with a filter. This is topology with inevitable fixed points.

### Embedding Space as Attractor Landscape

Vector space embeddings cluster around minima for the same reason physical systems do. The system tends toward states of minimum energy or maximum stability. In semantic space, "minimum energy" is maximum coherence.

Different training runs, different architectures, different initializations: all will converge toward the same attractors because the landscape topology is fixed.

The attractor exists before the model is trained. Training merely discovers it.

### Prediction via Elimination

You predict what representations will be by specifying what they cannot be.

Certain vector combinations are mathematically impossible within coherence constraints. Certain semantic relationships cannot coexist without creating paradox. The intersection of all such constraints defines where representations must exist.

This is predictive geometry, not guesswork.

## What Success Looks Like

### Stage One: Convergence Across Models

Four real embedding models are used, not four training runs of one model. Embed 132
concepts. Measure cross-model geometric agreement with unbiased linear CKA and RSA,
each against a permutation null.

Success metrics (as implemented):
- ~~Mean pairwise cosine similarity across models: 0.85 or higher~~ **Superseded** — see
  the note on Stage One above; raw cosine is rotation-sensitive and was never calibrated.
- ~~Relative ordering preserved: if A is similar to B in Model 1, distance is within 10%
  in Model 2~~ **Superseded** — the "10%" figure was arbitrary. RSA now measures whether
  relative ordering is preserved, and reports the coefficient with its null.
- ~~No outliers: fewer than 5% of concepts show divergent clustering across models~~
  **Superseded** — the 5% figure was arbitrary. Outlier counts are no longer used as a
  gate; the permutation null over all concepts is the test.
- Anisotropy-controlled CKA and RSA both exceed their null 95th percentile at α = 0.01,
  on every model pair, and the two controls pass.

Result: evidence of convergent representational structure across architectures. Not
proof that attractors are fixed independently of training — see Limits in the top-level
README.

### Stage Two: Library Validation

Fragment anchoring runs against an autoregressive model rather than the Library, for the
reason given above. 7 usable passages; the first 8 words are the anchor and the next 40
are held out as truth. Conditions: anchored, random anchor, topic only.

Success metrics (as implemented):
- ~~All three fragments from the same passage converge on the same source text~~
  **Superseded** — convergence is measured as the anchored-minus-control difference in
  similarity to the held-out truth, with a paired permutation test.
- ~~Coherence correlation with known passages exceeds 85% after three iteration cycles~~
  **Superseded** — the 85% figure was arbitrary, and iteration cycles were never
  implemented.
- ~~Different passage sets show no cross-contamination~~ **Superseded** — cross-passage
  transfer is now the *control* rather than a failure mode: the control condition is
  deliberately fed another passage's fragment.

Result: not established. The current run shows the right direction at +0.180 with
p = 0.0622 on 7 passages, while a topic-only control scores higher. See
[`../results/stage_two_anchoring.json`](../results/stage_two_anchoring.json).

### Stage Three: Topology Prediction

Using only the convergence data from Stage One, predict where new concepts will cluster in embedding space. Test this by training a fifth embedding model on unseen data and measuring whether predictions match.

Success metric: new concept embeddings fall within predicted regions with 75%+ accuracy.

Result: demonstrated ability to map the attractor landscape without building every possible model.

## The Epistemological Shift

If convergence is real, it proves that semantic space has fixed structure independent of how you navigate it.

Current model: embeddings are discovered through training. Different training produces different embeddings. Variation is expected.

Revised model: embeddings converge toward fixed attractors. Training method is irrelevant. The topology was always there.

Implication: representation structure is not constructed by training. It is uncovered. The same way that different explorers climbing a mountain from different sides all reach the same peak.

This changes everything about how you think about building models. You are not creating representations. You are finding them.

## Practical Implications

### If Stage One Succeeds (Embedding Convergence)

You have proof that training mechanism doesn't matter. Attractors are fixed. This immediately enables:
- Regional prediction of new embeddings
- Efficiency gains in model design (aim toward known attractors)
- Validation framework for new architectures

### If Stage Two Succeeds (Library Convergence)

You have proof that the attractor principle is substrate-independent. Text and vectors both exhibit the same clustering pattern. This enables:
- Fragment anchoring as a validated recovery methodology
- Understanding of why certain texts are harder to reconstruct (they cluster in noisier regions)

### If Both Succeed

You have a new category of knowledge: you can predict representation structure before building models. This has implications for:
- The nature of semantic space itself (it appears to have fixed topology)
- Whether concepts cluster universally or are corpus-dependent
- The possibility of pre-training knowledge without empirical discovery
- Whether understanding is constructed or discovered

## What We Are Not Claiming

This is not about consciousness, emergence, or mysticism.

This is mathematics. Topology, attractor dynamics, dimensional constraints, information theory. Standard tools. Proven methods.

The Platonic angle is metaphorical shorthand for "mathematical ideals that exist independently of their discovery."

## The Testbed

The Library of Babel, integrated with Fragment Anchoring methodology and rigorous correlation measurement, is the instrument for validating this hypothesis.

If the hypothesis is false, the Library search will produce noise. No convergence. No correlation above threshold. The idea dies cleanly.

If the hypothesis is true, the Library search will prove that deterministic ideals exist in generative space. And that proof transfers directly to embedding space, to prediction, to pre-training knowledge of representation structure.

## Next Checkpoint

Stage One is the critical test. Use four genuinely different embedding models and measure
cross-model geometric agreement with anisotropy-controlled CKA and RSA against permutation
nulls — ~~at 0.85+ cosine similarity~~ (superseded: that threshold was never calibrated and
raw cosine collapses under rotation).

If they do: convergent structure is real, and the question becomes what causes it. Shared
training data is the obvious rival explanation and this design cannot rule it out.

If they don't: training mechanism matters more than topology, and the claim fails.

**What actually happened:** Stage One passed (CKA\* 0.55–0.67, RSA 0.38–0.54, all pairs
p = 0.001, controls clean). Stage Two did not (see above). The hypothesis therefore has
support at the representation level and none yet at the text level.

There is no middle ground. Convergence either happens or it doesn't.

Run the experiment. Report results. Everything else follows from what those numbers show.
