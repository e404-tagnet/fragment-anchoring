"""A count-based representation with no gradient descent anywhere.

Why this exists
---------------
Stage One compared four embedding models. All four are trained with an objective that
explicitly pushes semantically similar text close together, on overlapping web data, inside
one architecture family. Finding that they agree is close to restating their objective. It is
a like-for-like check of purpose-built tools, not a test of whether meaning has intrinsic
geometry.

This module builds the widest available alternative: co-occurrence counting, positive
pointwise mutual information, truncated SVD. Nothing here is optimised toward a similarity
target. There is no loss function, no gradient, no epoch, no tokenizer shared with the neural
models. If this lands in the same geometry as a trained transformer, "path independence"
starts to mean something. If it does not, then cross-model agreement is a property of
similarity-trained objectives and the claim narrows to that.

Method (Levy & Goldberg 2014, "Neural word embedding as implicit matrix factorization"):
count co-occurrences in a window, weight by PPMI with context-distribution smoothing,
factorise. The resulting vectors are the classic count-based baseline.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import numpy as np

TOKEN_RE = re.compile(r"[a-z']+")
PG_START = "*** START OF"
PG_END = "*** END OF"


def read_corpus(paths: Iterable[Path]) -> str:
    """Concatenate files, dropping Project Gutenberg boilerplate."""
    chunks = []
    for path in paths:
        text = Path(path).read_text(encoding="utf-8", errors="ignore")
        start = text.find(PG_START)
        if start != -1:
            text = text[text.find("\n", start) + 1:]
        end = text.find(PG_END)
        if end != -1:
            text = text[:end]
        chunks.append(text)
    return "\n".join(chunks)


def tokenise(text: str) -> List[str]:
    return TOKEN_RE.findall(text.lower())


def cooccurrence(ids: np.ndarray, vocab_size: int, window: int = 5) -> np.ndarray:
    """Symmetric window co-occurrence counts over vocabulary indices."""
    C = np.zeros((vocab_size, vocab_size), dtype=np.float64)
    for offset in range(1, window + 1):
        if len(ids) <= offset:
            break
        np.add.at(C, (ids[:-offset], ids[offset:]), 1.0)
        np.add.at(C, (ids[offset:], ids[:-offset]), 1.0)
    return C


def ppmi(C: np.ndarray, smoothing: float = 0.75, shift: float = 1.0) -> np.ndarray:
    """Positive PMI with context-distribution smoothing, negatives clipped to zero."""
    total = C.sum()
    if total == 0:
        raise ValueError("empty co-occurrence matrix")
    row = C.sum(axis=1)
    col = C.sum(axis=0) ** smoothing
    col = col / col.sum()
    with np.errstate(divide="ignore", invalid="ignore"):
        pmi = np.log((C / total) / (np.outer(row / total, col)))
    pmi[~np.isfinite(pmi)] = 0.0
    return np.maximum(pmi - np.log(shift), 0.0)


def build_count_embeddings(
    paths: Iterable[Path],
    concepts: List[str],
    vocab_size: int = 5000,
    window: int = 5,
    dim: int = 300,
    seed: int = 0,
) -> Tuple[Dict[str, np.ndarray], Dict]:
    """Return concept -> vector, plus diagnostics about vocabulary coverage."""
    text = read_corpus(paths)
    tokens = tokenise(text)
    freq = Counter(tokens)

    single_word = [c for c in dict.fromkeys(concepts) if " " not in c]
    present = [c for c in single_word if freq.get(c, 0) >= 20]
    missing = [c for c in single_word if c not in present]

    # vocabulary: the most frequent words, plus any concept that was cut
    top = [w for w, _ in freq.most_common(vocab_size) if len(w) > 1]
    vocab = list(dict.fromkeys(present + top))[: max(vocab_size, len(present))]
    index = {w: i for i, w in enumerate(vocab)}

    ids = np.array([index.get(t, -1) for t in tokens], dtype=np.int64)
    ids = ids[ids >= 0]

    C = cooccurrence(ids, len(vocab), window)
    M = ppmi(C)
    keep = M.sum(axis=1) > 0
    available = int(keep.sum())
    if available < 2:
        raise RuntimeError("no rows survive PPMI; corpus too small or too uniform")
    if available < dim:
        # small corpora simply have lower rank; degrade rather than fail
        dim = available

    U, S, _ = np.linalg.svd(M, full_matrices=False)
    vectors = U[:, :dim] * np.sqrt(S[:dim])

    embeddings = {
        c: vectors[index[c]] / (np.linalg.norm(vectors[index[c]]) + 1e-12)
        for c in present
    }
    info = {
        "n_tokens": len(tokens),
        "vocab_size": len(vocab),
        "window": window,
        "dim": dim,
        "n_concepts_requested": len(single_word),
        "n_concepts_covered": len(present),
        "missing_concepts": missing,
        "n_cooccurrence_pairs": float(C.sum()),
    }
    return embeddings, info


if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from config import STAGE_ONE_CONFIG

    corpus_dir = Path(__file__).resolve().parent.parent / "data" / "corpus"
    paths = sorted(corpus_dir.glob("*.txt"))
    print(f"{len(paths)} corpus files, "
          f"{sum(len(p.read_text(errors='ignore').split()) for p in paths):,} raw words")
    emb, info = build_count_embeddings(paths, STAGE_ONE_CONFIG["concepts"])
    print(f"tokens {info['n_tokens']:,}  vocab {info['vocab_size']}  dim {info['dim']}")
    print(f"concepts covered {info['n_concepts_covered']}/{info['n_concepts_requested']}")
    if info["missing_concepts"]:
        print(f"missing: {', '.join(info['missing_concepts'])}")
    for probe in ("dog", "king", "river"):
        if probe in emb:
            sims = sorted(((float(emb[probe] @ v), k) for k, v in emb.items() if k != probe),
                          reverse=True)[:5]
            print(f"  nearest to {probe}: " + ", ".join(f"{k} {s:.2f}" for s, k in sims))
