"""Stage One: do different embedding models share a geometry?

For every pair of real models, measure linear CKA and RSA of their concept
representations, each against a permutation null. Then run two controls that the
experiment is only meaningful in the presence of:

* ``rotation_control`` — a space versus a random orthogonal rotation of itself.
  CKA must be 1.0. Raw cross-model cosine on the same pair is ~0, which is why
  raw cosine is the wrong metric and why the previous harness reported
  "no convergence" as an artifact.
* ``random_control`` — two independent Gaussian spaces. CKA must be near 0.

Output is JSON-serialisable and contains no numpy scalar types.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path
from typing import Dict, List

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import STAGE_ONE_CONFIG
from embeddings import metrics
from embeddings.models import build_models


def _f(x):
    """Convert numpy scalars to plain Python floats."""
    return None if x is None else float(x)


class ConvergenceTest:
    def __init__(self, config: Dict | None = None):
        self.config = config or STAGE_ONE_CONFIG
        self.models = {}
        self.embeddings: Dict[str, np.ndarray] = {}
        self.results: Dict = {}
        self.timestamp = datetime.now(timezone.utc).isoformat()

    # -- data ------------------------------------------------------------- #
    def setup_models(self) -> None:
        print("Building models...")
        self.models = build_models(self.config["models"])
        for label, model in self.models.items():
            print(f"  {label}: {model.model}")

    def embed_concepts(self) -> None:
        concepts = self.config["concepts"]
        print(f"\nEmbedding {len(concepts)} concepts in {len(self.models)} models...")
        for label, model in self.models.items():
            self.embeddings[label] = model.embed_batch(concepts)
            print(f"  {label}: shape {self.embeddings[label].shape}")

    # -- analysis --------------------------------------------------------- #
    def run(self) -> Dict:
        print("\n=== Stage One: cross-model representational convergence ===\n")
        self.setup_models()
        self.embed_concepts()

        n_perm = self.config.get("n_permutations", 1000)
        labels = list(self.embeddings)
        concepts = self.config["concepts"]

        print(f"\nComparing {len(labels)} models pairwise ({n_perm} permutations each)...")
        models_info = {}
        for label in labels:
            models_info[label] = {
                "ollama_model": self.models[label].model,
                "dim": int(self.embeddings[label].shape[1]),
                "anisotropy": metrics.anisotropy(self.embeddings[label]),
            }
            print(f"  {label}: dim={models_info[label]['dim']} "
                  f"anisotropy={models_info[label]['anisotropy']:.3f}")

        print()
        pairs = {}
        for a, b in combinations(labels, 2):
            result = metrics.compare(self.embeddings[a], self.embeddings[b], n_perm)
            pairs[f"{a}~{b}"] = result
            print(f"  {a:8s} ~ {b:8s} CKA*={result['cka_centered']['observed']:.3f} "
                  f"(p={result['cka_centered']['p_value']:.4f})  "
                  f"CKA_raw={result['cka_raw']['observed']:.3f}  "
                  f"RSA={result['rsa']['observed']:.3f} (p={result['rsa']['p_value']:.4f})")
        print("  * CKA* = anisotropy-controlled (primary metric)")

        print("\nControls...")
        first = self.embeddings[labels[0]]
        rot = metrics.rotation_control(first, seed=0)
        rnd = metrics.random_control(len(concepts), first.shape[1], seed=0)
        rnd_centered = metrics.random_control(len(concepts), first.shape[1], seed=0, centered=True)
        print(f"  rotation:        CKA={rot['cka']:.4f} (must be 1.0), "
              f"raw cosine={rot['raw_cosine']:.4f} (the old metric: ~0)")
        print(f"  random raw:      CKA={rnd['mean']:.4f} +/- {rnd['std']:.4f} (must be ~0)")
        print(f"  random centred:  CKA={rnd_centered['mean']:.4f} +/- {rnd_centered['std']:.4f} "
              f"(max |CKA| {rnd_centered['max_abs']:.4f}, must be ~0)")

        cka_values = [p["cka_centered"]["observed"] for p in pairs.values()]
        rsa_values = [p["rsa"]["observed"] for p in pairs.values()]
        p_values = [max(p["cka_centered"]["p_value"], p["rsa"]["p_value"]) for p in pairs.values()]
        crit = self.config["criteria"]

        verdict = {
            "mean_cka_centered": float(np.mean(cka_values)),
            "min_cka_centered": float(np.min(cka_values)),
            "mean_rsa": float(np.mean(rsa_values)),
            "min_rsa": float(np.min(rsa_values)),
            "max_p_value": float(np.max(p_values)),
            "all_pairs_significant": bool(np.max(p_values) < crit["alpha"]),
            "all_pairs_cka_substantial": bool(np.min(cka_values) >= crit["cka_substantial"]),
            "all_pairs_rsa_substantial": bool(np.min(rsa_values) >= crit["rsa_substantial"]),
            "controls_valid": bool(rot["cka"] > 0.999 and rnd_centered["max_abs"] < 0.10),
            "reading": "",
        }


        if not verdict["controls_valid"]:
            verdict["reading"] = "CONTROLS FAILED - do not interpret the pairs above."
        elif verdict["all_pairs_significant"] and verdict["all_pairs_cka_substantial"]:
            verdict["reading"] = ("Shared geometry supported: every model pair is well above "
                                  "chance on both metrics.")
        elif verdict["all_pairs_significant"]:
            verdict["reading"] = ("Weak shared geometry: significantly above chance, but at "
                                  "least one pair falls below the substantial threshold.")
        else:
            verdict["reading"] = "No shared geometry detected at alpha."

        self.results = {
            "timestamp": self.timestamp,
            "n_concepts": len(concepts),
            "models": models_info,

            "pairs": pairs,
            "controls": {
                "rotation_cka": _f(rot["cka"]),
                "rotation_raw_cosine": _f(rot["raw_cosine"]),
                "random_cka_raw": _f(rnd["mean"]),
                "random_cka_centered": _f(rnd_centered["mean"]),
                "random_cka_centered_max_abs": _f(rnd_centered["max_abs"]),
            },


            "verdict": verdict,
            "criteria": crit,
            "n_permutations": n_perm,
        }
        return self.results

    # -- output ----------------------------------------------------------- #
    def save_results(self, output_dir: str = "experiment_logs") -> str:
        path = Path(output_dir)
        path.mkdir(parents=True, exist_ok=True)
        stamp = self.timestamp.replace(":", "-")
        filename = path / f"stage_one_{stamp}.json"
        filename.write_text(json.dumps(self.results, indent=2, default=float))
        return str(filename)

    def report(self) -> str:
        if not self.results:
            return "No results. Run the test first."
        r = self.results
        v = r["verdict"]
        lines = ["=== Stage One: cross-model representational convergence ===", ""]
        lines.append(f"concepts: {r['n_concepts']}   permutations: {r['n_permutations']}")
        for label, info in r["models"].items():
            lines.append(f"  {label:8s} {info['ollama_model']:28s} dim={info['dim']:5d} "
                         f"anisotropy={info['anisotropy']:.3f}")
        lines.append("")
        header = (f"{'pair':22s} {'CKA*':>6s} {'p':>8s} {'CKA_raw':>8s} "
                  f"{'RSA':>6s} {'p':>8s} {'cos':>7s}")
        lines.append(header)
        for name, p in r["pairs"].items():
            cos = p["mean_raw_cosine"]
            cos_s = f"{cos:7.3f}" if cos is not None else "   n/a "
            lines.append(f"{name:22s} {p['cka_centered']['observed']:6.3f} "
                         f"{p['cka_centered']['p_value']:8.4f} "
                         f"{p['cka_raw']['observed']:8.3f} "
                         f"{p['rsa']['observed']:6.3f} {p['rsa']['p_value']:8.4f} {cos_s}")
        lines.append("  CKA* = anisotropy-controlled CKA (primary metric)")
        lines.append("")
        c = r["controls"]
        lines.append(f"controls: rotation CKA={c['rotation_cka']:.4f} (want 1.0) with raw "
                     f"cosine={c['rotation_raw_cosine']:.4f} on the same pair; "
                     f"random CKA={c['random_cka_centered']:.4f} (want ~0)")
        lines.append("")
        lines.append(f"mean CKA* {v['mean_cka_centered']:.3f} (min {v['min_cka_centered']:.3f})   "
                     f"mean RSA {v['mean_rsa']:.3f} (min {v['min_rsa']:.3f})   "
                     f"max p {v['max_p_value']:.5f}")
        lines.append(f"reading: {v['reading']}")
        return "\n".join(lines)

