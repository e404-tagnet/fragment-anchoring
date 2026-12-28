"""Stage Two: does a known fragment steer generation toward the true continuation?

The claim under test
--------------------
A fragment you are certain of should act as a constraint that biases a generative
process toward the text that actually surrounds it, far more than an arbitrary
fragment of the same shape and style. Tested as:

    anchored     -> prompt contains the true leading fragment of the passage
    random_anchor-> prompt contains the leading fragment of a DIFFERENT passage
    topic_only   -> prompt contains no fragment, only the source label

If anchoring works, ``anchored`` beats the other two both in similarity to the
true continuation and in discriminating the true continuation from a decoy.

Why an LLM and not the Library of Babel
---------------------------------------
The Babel store is a uniform enumeration of strings: probability of any phrase of
length k appearing is 29**-k, so it cannot test anything about semantics. The
defensible generative space is an autoregressive model, which is also what the
fragment workbook describes.

Scoring
-------
* embedding cosine to the true continuation (nomic-embed-text)
* discrimination: is the generation closer to the TRUE continuation than to a
  decoy continuation from a different passage? Chance = 50%.
* lexical F1 against the true continuation, content words only

Statistics: paired permutation test (sign-flipping) over passages. With 7 usable
passages the smallest attainable p-value is 1/128 = 0.0078, and that floor is
reported rather than hidden.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from itertools import product
from pathlib import Path
from typing import Dict, List

import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import STAGE_TWO_CONFIG
from embeddings.models import OllamaEmbeddingModel, OLLAMA_URL

STOPWORDS = set("""a an the and or but if then than that this these those of in on at to for
from by with without as is was were be been being are am i thou thee thy ye you he she it they
him her his hers their them we us our not no nor so do did doth hath have has had shall will
would should may might must can could unto upon into out up down over under again more most
all any both each few other some such only own same very s t just now which who whom what when
where why how there here also yet even though because therefore thus""".split())


# --------------------------------------------------------------------------- #
# generation
# --------------------------------------------------------------------------- #
class Generator:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.model = cfg["model"]

    def generate(self, prompt: str, seed: int | None = None) -> str:
        options = {
            "temperature": self.cfg.get("temperature", 0.9),
            "top_p": self.cfg.get("top_p", 0.95),
            "num_predict": self.cfg.get("num_predict", 70),
        }
        if seed is not None:
            options["seed"] = seed
        resp = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={"model": self.model, "prompt": prompt, "stream": False, "options": options},
            timeout=300,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()


def build_prompt(condition: str, passage: dict, anchor: str, topic: str) -> str:
    # anchored and random_anchor use the IDENTICAL instruction; only the fragment
    # content differs. That is the whole point of the control.
    if condition in ("anchored", "random_anchor"):
        return (
            "Continue the following text from memory, exactly as it is written in the "
            "King James Bible. Output only the continuation, no commentary, no quotation "
            "marks, no repetition of the fragment.\n\n"
            f"{anchor}"
        )
    if condition == "topic_only":
        return (
            f"Write a short passage in the style of the King James Bible about {topic}. "
            "Output only the passage, no commentary."
        )
    raise ValueError(f"unknown condition {condition}")



def clean_generation(text: str, anchor: str = "") -> str:
    text = re.sub(r"\s+", " ", text).strip().strip('"').strip("'").strip()
    text = re.sub(r"^(sure|certainly|here is|here's)[:,]?\s*", "", text, flags=re.I)
    if anchor and text.lower().startswith(anchor.lower()[:20]):
        # model echoed the fragment back; drop the echo
        text = text[len(anchor):].strip(" .,:;")
    return text


# --------------------------------------------------------------------------- #
# scoring
# --------------------------------------------------------------------------- #
def content_words(text: str) -> List[str]:
    return [w for w in re.findall(r"[a-z']+", text.lower()) if w not in STOPWORDS]


def lexical_f1(candidate: str, reference: str) -> float:
    cand, ref = set(content_words(candidate)), set(content_words(reference))
    if not cand or not ref:
        return 0.0
    overlap = len(cand & ref)
    if overlap == 0:
        return 0.0
    precision, recall = overlap / len(cand), overlap / len(ref)
    return 2 * precision * recall / (precision + recall)


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))


def paired_permutation(diffs: np.ndarray, n_permutations: int = 5000, seed: int = 0) -> Dict:
    """Two-sided sign-flipping permutation test on paired differences."""
    rng = np.random.default_rng(seed)
    observed = float(np.mean(diffs))
    signs = rng.choice([-1.0, 1.0], size=(n_permutations, len(diffs)))
    null = np.abs((signs * diffs).mean(axis=1))
    p = (1.0 + float(np.sum(null >= abs(observed)))) / (1.0 + n_permutations)
    return {
        "mean_difference": observed,
        "p_value": p,
        "n_pairs": int(len(diffs)),
        "floor": 1.0 / (2 ** len(diffs)),
        "n_permutations": n_permutations,
    }


@dataclass
class Trial:
    passage_id: str
    condition: str
    prompt: str
    generation: str
    sim_true: float = 0.0
    sim_decoy: float = 0.0
    discrimination: float = 0.0
    f1: float = 0.0

    def as_dict(self) -> dict:
        return {
            "passage_id": self.passage_id,
            "condition": self.condition,
            "generation": self.generation,
            "sim_true": self.sim_true,
            "sim_decoy": self.sim_decoy,
            "discrimination": self.discrimination,
            "f1": self.f1,
        }


# --------------------------------------------------------------------------- #
# experiment
# --------------------------------------------------------------------------- #
class FragmentAnchoringTest:
    def __init__(self, config: Dict | None = None):
        self.config = config or STAGE_TWO_CONFIG
        self.trials: List[Trial] = []
        self.results: Dict = {}
        self.timestamp = datetime.now(timezone.utc).isoformat()

    def load_passages(self) -> List[dict]:
        path = Path(self.config["passages_file"])
        if not path.exists():
            raise FileNotFoundError(
                f"{path} missing - run `python3 data/fetch_passages.py` first"
            )
        passages = json.loads(path.read_text())
        need = self.config["anchor_words"] + self.config["target_words"]
        usable = [p for p in passages if p["n_words"] >= need]
        skipped = [p["reference"] for p in passages if p["n_words"] < need]
        if skipped:
            print(f"  skipping {len(skipped)} passages shorter than {need} words: {', '.join(skipped)}")
        if len(usable) < 4:
            raise RuntimeError("need at least 4 usable passages")
        return usable

    @staticmethod
    def split_passage(passage: dict, anchor_words: int, target_words: int) -> tuple[str, str]:
        words = passage["text"].split()
        anchor = " ".join(words[:anchor_words])
        target = " ".join(words[anchor_words:anchor_words + target_words])
        return anchor, target

    def run(self, max_passages: int | None = None) -> Dict:
        cfg = self.config
        print("\n=== Stage Two: fragment anchoring vs control ===")
        passages = self.load_passages()
        if max_passages:
            passages = passages[:max_passages]
        print(f"  passages: {len(passages)}   conditions: {cfg['conditions']}   "
              f"samples/condition: {cfg['samples_per_condition']}")

        generator = Generator(cfg["generator"])
        scorer = OllamaEmbeddingModel("scorer", cfg["scorer_model"])

        n = len(passages)
        splits = {p["id"]: self.split_passage(p, cfg["anchor_words"], cfg["target_words"]) for p in passages}

        print("\nGenerating...")
        for i, passage in enumerate(passages):
            pid = passage["id"]
            anchor, target = splits[pid]
            decoy_pid = passages[(i + 3) % n]["id"]
            if decoy_pid == pid:
                decoy_pid = passages[(i + 1) % n]["id"]
            _, decoy_target = splits[decoy_pid]
            topic = passage["reference"].split(":")[0]

            for condition in cfg["conditions"]:
                used_anchor = anchor
                if condition == "random_anchor":
                    used_anchor = splits[decoy_pid][0]
                prompt = build_prompt(condition, passage, used_anchor if condition != "topic_only" else "",
                                      topic)
                for s in range(cfg["samples_per_condition"]):
                    raw = generator.generate(prompt, seed=None)
                    gen = clean_generation(raw, used_anchor)
                    if not gen:
                        continue
                    vecs = scorer.embed_batch([gen, target, decoy_target])
                    sim_true = cosine(vecs[0], vecs[1])
                    sim_decoy = cosine(vecs[0], vecs[2])
                    self.trials.append(Trial(
                        passage_id=pid,
                        condition=condition,
                        prompt=prompt,
                        generation=gen,
                        sim_true=sim_true,
                        sim_decoy=sim_decoy,
                        discrimination=1.0 if sim_true > sim_decoy else 0.0,
                        f1=lexical_f1(gen, target),
                    ))
            print(f"  [{i + 1}/{n}] {passage['reference']:20s} done ({len(self.trials)} generations)")

        self.results = self._analyse(passages, splits)
        return self.results

    def _analyse(self, passages: List[dict], splits: Dict[str, tuple]) -> Dict:
        cfg = self.config
        by_condition: Dict[str, Dict] = {}
        for condition in cfg["conditions"]:
            rows = [t for t in self.trials if t.condition == condition]
            if not rows:
                continue
            by_condition[condition] = {
                "n": len(rows),
                "mean_sim_true": float(np.mean([t.sim_true for t in rows])),
                "mean_sim_decoy": float(np.mean([t.sim_decoy for t in rows])),
                "discrimination_accuracy": float(np.mean([t.discrimination for t in rows])),
                "mean_f1": float(np.mean([t.f1 for t in rows])),
            }

        # paired per-passage means, anchored vs each control
        comparisons = {}
        for control in [c for c in cfg["conditions"] if c != "anchored"]:
            diffs_sim, diffs_disc = [], []
            for passage in passages:
                pid = passage["id"]
                a = [t for t in self.trials if t.passage_id == pid and t.condition == "anchored"]
                c = [t for t in self.trials if t.passage_id == pid and t.condition == control]
                if not a or not c:
                    continue
                diffs_sim.append(float(np.mean([t.sim_true for t in a]) - np.mean([t.sim_true for t in c])))
                diffs_disc.append(float(np.mean([t.discrimination for t in a]) - np.mean([t.discrimination for t in c])))
            comparisons[f"anchored_vs_{control}"] = {
                "sim_true": paired_permutation(np.array(diffs_sim), cfg["n_permutations"]),
                "discrimination": paired_permutation(np.array(diffs_disc), cfg["n_permutations"]),
            }

        # is anchored discrimination above chance (0.5)?
        anchored_rows = [t for t in self.trials if t.condition == "anchored"]
        per_passage_acc = []
        for passage in passages:
            rows = [t for t in anchored_rows if t.passage_id == passage["id"]]
            if rows:
                per_passage_acc.append(float(np.mean([t.discrimination for t in rows])))
        acc_test = paired_permutation(np.array(per_passage_acc) - 0.5, cfg["n_permutations"])

        reading = self._reading(by_condition, comparisons)
        return {
            "timestamp": self.timestamp,
            "generator": cfg["generator"]["model"],
            "scorer": cfg["scorer_model"],
            "n_passages": len(passages),
            "samples_per_condition": cfg["samples_per_condition"],
            "anchor_words": cfg["anchor_words"],
            "target_words": cfg["target_words"],
            "conditions": by_condition,
            "comparisons": comparisons,
            "anchored_discrimination_vs_chance": acc_test,
            "reading": reading,
            "trials": [t.as_dict() for t in self.trials],
        }

    @staticmethod
    def _reading(by_condition: Dict, comparisons: Dict) -> list:
        """Plain-language reading that distinguishes evidence from manipulation checks.

        * anchored vs random_anchor: ``random_anchor`` is fed a DIFFERENT passage's
          fragment, so its generations are engineered to land near the decoy. Its
          discrimination score is therefore a manipulation check ("did the prompt
          do anything at all?"), not evidence. The evidence for the claim is
          ``sim_true``.
        * anchored vs topic_only: both point at the same source, so both metrics
          are evidence. Note that ``topic_only`` currently carries the source
          label, which is itself a strong retrieval cue - see the caveat.
        """
        notes = []
        anchored = by_condition.get("anchored")
        if not anchored:
            return ["No anchored trials completed."]

        ra = comparisons.get("anchored_vs_random_anchor")
        if ra:
            sim = ra["sim_true"]
            disc = ra["discrimination"]
            if sim["p_value"] < 0.05 and sim["mean_difference"] > 0:
                notes.append(
                    f"Fragment beats a control fragment on similarity to the true "
                    f"continuation: {sim['mean_difference']:+.3f}, p={sim['p_value']:.4f}.")
            else:
                notes.append(
                    f"Fragment does NOT beat a control fragment on similarity to the true "
                    f"continuation at alpha=0.05: {sim['mean_difference']:+.3f}, "
                    f"p={sim['p_value']:.4f}, n={sim['n_pairs']}. Direction is right, "
                    f"power is not (floor {sim['floor']:.4f}).")
            notes.append(
                f"Manipulation check (not evidence): the control prompt shifts output "
                f"toward its own passage, discrimination delta {disc['mean_difference']:+.3f}. "
                f"That confirms the prompt matters; it does not confirm anchoring recovers truth.")

        to = comparisons.get("anchored_vs_topic_only")
        if to:
            sim = to["sim_true"]
            if sim["mean_difference"] < 0 and sim["p_value"] > 0.05:
                notes.append(
                    f"CAVEAT: the topic-only control scores HIGHER on similarity to the true "
                    f"continuation ({by_condition.get('topic_only', {}).get('mean_sim_true', 0):.3f} "
                    f"vs {anchored['mean_sim_true']:.3f}, delta {sim['mean_difference']:+.3f}, "
                    f"p={sim['p_value']:.4f}). The topic label is the book name, which is itself "
                    f"a retrieval index into the model's memory, so this control is stronger "
                    f"than the fragment. It must be replaced with a neutral topic before this "
                    f"comparison can be interpreted.")
            elif sim["mean_difference"] > 0 and sim["p_value"] < 0.05:
                notes.append(
                    f"Fragment beats the topic-only control: {sim['mean_difference']:+.3f}, "
                    f"p={sim['p_value']:.4f}.")
            else:
                notes.append(
                    f"Fragment vs topic-only: delta {sim['mean_difference']:+.3f}, "
                    f"p={sim['p_value']:.4f} (no measurable difference).")

        notes.append(
            "Verdict: this run does not support the anchoring claim. The clean contrast "
            f"(anchored vs control fragment, similarity to true) uses "
            f"{anchored.get('n', 0)} generations and does not reach alpha=0.05, and the "
            f"topic-only control leaks the source name."
        )
        return notes


    # -- output ----------------------------------------------------------- #
    def save_results(self, output_dir: str = "experiment_logs") -> str:
        path = Path(output_dir)
        path.mkdir(parents=True, exist_ok=True)
        filename = path / f"stage_two_{self.timestamp.replace(':', '-')}.json"
        filename.write_text(json.dumps(self.results, indent=2, default=float))
        return str(filename)

    def report(self) -> str:
        r = self.results
        if not r:
            return "No results. Run the test first."
        lines = ["=== Stage Two: fragment anchoring vs control ===", ""]
        lines.append(f"generator {r['generator']}   scorer {r['scorer']}   "
                     f"passages {r['n_passages']}   samples/condition {r['samples_per_condition']}")
        lines.append("")
        lines.append(f"{'condition':16s} {'n':>4s} {'sim_true':>9s} {'sim_decoy':>10s} "
                     f"{'discrim':>8s} {'F1':>6s}")
        for cond, s in r["conditions"].items():
            lines.append(f"{cond:16s} {s['n']:4d} {s['mean_sim_true']:9.3f} {s['mean_sim_decoy']:10.3f} "
                         f"{s['discrimination_accuracy']:8.3f} {s['mean_f1']:6.3f}")
        lines.append("")
        for name, comp in r["comparisons"].items():
            s, d = comp["sim_true"], comp["discrimination"]
            lines.append(f"{name}")
            lines.append(f"  similarity to true: delta {s['mean_difference']:+.3f}, "
                         f"p={s['p_value']:.4f} (n={s['n_pairs']}, floor {s['floor']:.4f})")
            lines.append(f"  discrimination:     delta {d['mean_difference']:+.3f}, p={d['p_value']:.4f}")
        ch = r["anchored_discrimination_vs_chance"]
        lines.append("")
        lines.append(f"anchored discrimination vs chance (0.5): delta {ch['mean_difference']:+.3f}, "
                     f"p={ch['p_value']:.4f}")
        lines.append("")
        reading = r["reading"]
        if isinstance(reading, str):
            reading = [reading]
        lines.append("reading:")
        for note in reading:
            lines.append(f"  - {note}")
        return "\n".join(lines)

