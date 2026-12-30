"""Widen the lever: does a no-gradient representation share the neural geometry?

Stage One compared four embedding models, all trained with an objective that explicitly
pushes similar meanings together, on overlapping web text, inside one architecture family.
That is a like-for-like check and its result is close to expected.

This script adds a condition from a different paradigm entirely - co-occurrence counting plus
PPMI plus SVD, with no loss function and no gradient step - and measures geometric agreement
among all five representations of the same concepts.

    python3 experiments/lever_test.py

Reading the output
------------------
* If count-based agreement with the neural models sits well above its permutation null, then
  the geometry is not merely an artefact of similarity-training: a completely different
  procedure recovers it.
* If it sits at the null while neural-neural agreement stays high, then cross-model agreement
  is a property of similarity objectives, and the claim narrows to that.
* Both outcomes are informative. The point of the exercise is that the second was never
  possible to obtain from the original four models.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import STAGE_ONE_CONFIG
from embeddings import metrics
from embeddings.count_based import build_count_embeddings
from embeddings.models import build_models

N_PERMUTATIONS = 1000


def main() -> int:
    print("=== Lever test: neural vs no-gradient representation ===\n")

    corpus_dir = Path(__file__).resolve().parent.parent / "data" / "corpus"
    paths = sorted(corpus_dir.glob("*.txt"))
    if not paths:
        print(f"no corpus in {corpus_dir}; run the fetch step first", file=sys.stderr)
        return 1

    concepts = STAGE_ONE_CONFIG["concepts"]
    count_emb, info = build_count_embeddings(paths, concepts)
    print(f"count-based: {info['n_tokens']:,} tokens, vocab {info['vocab_size']}, "
          f"window {info['window']}, dim {info['dim']}")
    print(f"  covers {info['n_concepts_covered']}/{info['n_concepts_requested']} concepts\n")

    neural = build_models(STAGE_ONE_CONFIG["models"])
    print("neural models:")
    for label, model in neural.items():
        print(f"  {label}: {model.model}")

    # compare on the intersection so every pair sees identical rows
    shared = [c for c in concepts if c in count_emb]
    for label, model in neural.items():
        vecs = model.embed_batch(shared)
        neural[label] = vecs
    count_matrix = np.vstack([count_emb[c] for c in shared])
    reps = {"count_ppmi_svd": count_matrix, **neural}
    print(f"\nshared concepts: {len(shared)}\n")

    labels = list(reps)
    print(f"pairwise agreement ({N_PERMUTATIONS} permutations each)")
    print(f"{'pair':34s} {'CKA*':>6s} {'p':>7s} {'RSA':>6s} {'p':>7s}  {'kind':>16s}")
    rows = {}
    for a, b in combinations(labels, 2):
        result = metrics.compare(reps[a], reps[b], n_permutations=N_PERMUTATIONS)
        kind = "neural~neural" if (a != "count_ppmi_svd" and b != "count_ppmi_svd") else "count~neural"
        rows[f"{a}~{b}"] = {"cka": result["cka_centered"], "rsa": result["rsa"], "kind": kind}
        print(f"{a + ' ~ ' + b:34s} {result['cka_centered']['observed']:6.3f} "
              f"{result['cka_centered']['p_value']:7.4f} "
              f"{result['rsa']['observed']:6.3f} {result['rsa']['p_value']:7.4f}  {kind:>16s}")

    nn = [v for v in rows.values() if v["kind"] == "neural~neural"]
    cn = [v for v in rows.values() if v["kind"] == "count~neural"]
    summary = {
        "neural_neural_mean_cka": float(np.mean([v["cka"]["observed"] for v in nn])),
        "count_neural_mean_cka": float(np.mean([v["cka"]["observed"] for v in cn])),
        "neural_neural_mean_rsa": float(np.mean([v["rsa"]["observed"] for v in nn])),
        "count_neural_mean_rsa": float(np.mean([v["rsa"]["observed"] for v in cn])),
        "count_neural_all_significant": bool(all(v["cka"]["p_value"] < 0.01 for v in cn)),
    }
    print()
    print(f"neural~neural  mean CKA* {summary['neural_neural_mean_cka']:.3f}   "
          f"mean RSA {summary['neural_neural_mean_rsa']:.3f}")
    print(f"count~neural   mean CKA* {summary['count_neural_mean_cka']:.3f}   "
          f"mean RSA {summary['count_neural_mean_rsa']:.3f}")
    print(f"count~neural all significant at 0.01: {summary['count_neural_all_significant']}")

    if summary["count_neural_all_significant"] and summary["count_neural_mean_cka"] > 0.25:
        reading = ("The no-gradient representation recovers a substantial part of the neural geometry. "
                   "Cross-model agreement is not only an artefact of similarity training; "
                   "counting co-occurrences and factoring recovers it too.")
    elif summary["count_neural_all_significant"]:
        reading = ("The no-gradient representation shares geometry with the neural models above chance, "
                   "but weakly. Counting recovers the coarse structure and little of the fine structure.")
    else:
        reading = ("The no-gradient representation does NOT share the neural geometry. Agreement among the "
                   "neural models is therefore specific to similarity-trained objectives rather than "
                   "intrinsic to meaning, and the project's claim narrows to that.")
    print(f"\nreading: {reading}")

    stamp = datetime.now(timezone.utc).isoformat()
    out = {
        "timestamp": stamp,
        "n_concepts": len(shared),
        "n_permutations": N_PERMUTATIONS,
        "count_based": info,
        "pairs": rows,
        "summary": summary,
        "reading": reading,
    }
    path = Path("experiment_logs") / f"lever_test_{stamp.replace(':', '-')}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2, default=float))
    print(f"\nsaved: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
