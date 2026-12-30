# Lessons carried forward

What cost time in this project, in the order it would have saved it. Portable to the next
thing; none of it is specific to fragment anchoring.

## Before writing code

**1. Check novelty first — thirty minutes of reading would have saved six hours of work.**
The whole repo reproduces published results. Levy & Goldberg (2014), Bollegala et al. (2017)
and Huh et al. (2024) cover most of it. A literature pass before the first experiment would
have redirected everything to the one axis that was actually open.

**2. Vary the information source, not the architecture and not the algorithm.**
Architecture was the first mistake (four transformers — no variation at all). The algorithm
was the second (count-based vs neural — different machinery, same co-occurrence statistic).
Both times the answer was positive and both times it meant little, because every model was a
function of the same input statistics. If two conditions share the data-generating process,
agreement is over-determined and the experiment is redundant.

**3. Decide the sample size before running.** Seven paired units gives a p-value floor of
0.0078 and no power to resolve a modest effect. An underpowered run produces "cannot tell",
which is not a result.

**4. Test on material the model has not memorised.** A claim about navigating a space is not
tested by asking a model to recall a text it has read a million times.

## Metric traps — each one would have produced a confident wrong answer

**5. Prove your metric before trusting it.** Two controls, always: a random orthogonal
rotation of one representation must score ~1.0, and two independent random spaces must score
~0. If either fails, the metric is measuring coordinates, not geometry.

**6. Raw cosine between embeddings from different models is not a similarity.** A rotation of
one space drives it to zero while the geometry is untouched. Measured here: cosine −0.016
where CKA is 1.000 on the identical pair.

**7. Anisotropy inflates every similarity measure.** These embeddings share a dominant
direction (mean cosine to own centroid 0.54–0.89), which pushed raw CKA to 0.98. Centre the
representations and report both numbers. The centred figure was 0.55–0.67.

**8. Use the unbiased CKA estimator.** The commonly copied biased implementation scores 0.74
between two *independent* random spaces at n=132/d=384, 0.89 at d=1024, and 0.75 on permuted
labels. With it, anything looks converged. The unbiased U-statistic reads 0.007 on the same
data.

**9. Significance comes from a permutation null, not from a threshold someone liked.** The
0.85 in the original design was uncalibrated and would have gated every conclusion.

## Experimental design

**10. Calibrate controls to chance, not to zero.** A control that cannot score proves nothing.
The strong version is a control designed to land exactly at chance: in Stage Three the topic
label and the domain-shared phrase both scored 12.5% against a 12.5% chance rate, which is
what showed the retrieval task was not trivially solvable. A control at zero would have proved
only that the control was broken.

**11. Report the manipulation check separately from the evidence.** Feeding a control prompt
the decoy's own fragment guarantees the decoy wins. That confirms the prompt did something;
it says nothing about the hypothesis. Conflating the two produced a p=0.0156 that looked like
support and was not.

**12. A negative result with a clean design is worth more than a positive one with a broken
control.** Stage Two failing is the most useful thing this repo produced.

## Engineering — every one of these was a shipped bug

**13. Assert the property the whole thing rests on, first.** `browse(search(x)) == x` was
false for every input over ~7 characters because the address space was capped. One test would
have caught it before it was published.

**14. Assert invariants inside generators.** A uniqueness check on document names caught six
twin names duplicating their originals, which had quietly weakened the hard negatives.

**15. Make failure loud.** Catching an exception, printing a tidy summary and exiting 0 meant
a stage that raised on every single query still reported success.

**16. Serialise deliberately.** `numpy.bool_` crashes `json.dump`, so results never got
saved. Cast at the boundary.

**17. Commit the artifact with the claim, then guard its shape in CI.** A README table with no
reproducible artifact is prose. CI that fails when the artifact drifts is what keeps the two
honest, and it also catches the class of bug where a file does not even parse.

**18. One module, one source of truth.** Three divergent copies of the core with different
alphabets and hexagon counts, one of them syntactically invalid and pushed to a public repo.

## The habit that mattered most

Every time the numbers were checked against what the code actually did, the answer changed.
The first assessment found nine defects; the metric checks found two more that would have
inverted conclusions; the literature check found that the remaining results were already
published. Cheap verification caught all of it, and none of it by writing more code.
