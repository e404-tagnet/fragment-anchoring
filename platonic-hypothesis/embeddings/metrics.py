"""Similarity metrics for comparing representation spaces.

Two alignment-free metrics, both standard in the representation-similarity
literature:

* **Unbiased linear CKA** — Hilbert-Schmidt independence criterion between the
  two Gram matrices. Invariant to orthogonal transformation and isotropic
  scaling of each space, and to differing dimensionality. That invariance is
  what the hypothesis needs: the claim is about shared *geometry*, not shared
  coordinates.
* **RSA** — Spearman correlation of the two models' pairwise distance matrices
  (Kriegeskorte et al. 2008). Also alignment-free.

Two traps this module exists to avoid
-------------------------------------
1. *Raw cross-model cosine is the wrong metric.* An arbitrary rotation of one
   space drives cosine between corresponding vectors to ~0 even when the two
   spaces are geometrically identical. ``rotation_control`` demonstrates it:
   CKA = 1.0, raw cosine = 0.0 on the same pair.
2. *The biased CKA estimator has a large positive floor.* It is computed from
   centred Gram matrices, and for isotropic embeddings E[H K H] = d·H, not zero.
   Measured on independent Gaussian spaces it returns 0.74 at n=132/d=384 and
   0.89 at n=132/d=1024 - which would make any pair of real models look like
   they converged. This is the criticism in Davari et al. (2022). The fix used
   here is the unbiased U-statistic estimator from Song et al. (2012), which
   returns ~0 for unrelated spaces at any n/d.

Null distribution: permute the row order of one matrix (scrambling which vector
belongs to which concept) and recompute. Gives an empirical p-value.
"""

from __future__ import annotations

from typing import Callable, Dict

import numpy as np


# --------------------------------------------------------------------------- #
# unbiased HSIC / CKA
# --------------------------------------------------------------------------- #
def _gram_zero_diag(X: np.ndarray) -> np.ndarray:
    K = X @ X.T
    np.fill_diagonal(K, 0.0)
    return K


def _hsic_unbiased(K: np.ndarray, L: np.ndarray) -> float:
    """Unbiased HSIC estimate (Song et al. 2012). K, L must have zero diagonal."""
    n = K.shape[0]
    if n < 4:
        raise ValueError("unbiased HSIC needs at least 4 samples")
    KL = K * L
    t1 = KL.sum()
    t2 = K.sum() * L.sum() / ((n - 1) * (n - 2))
    t3 = 2.0 * KL.sum(axis=1).sum() / (n - 2)
    return float((t1 + t2 - t3) / (n * (n - 3)))


def linear_cka(X: np.ndarray, Y: np.ndarray) -> float:
    """Unbiased linear CKA between two (n_samples, n_features) matrices.

    ~1.0 for identical geometry, ~0.0 for unrelated spaces, negative allowed
    (meaning: less related than chance) and reported as-is.
    """
    if X.shape[0] != Y.shape[0]:
        raise ValueError("CKA needs the same number of samples in both matrices")
    K = _gram_zero_diag(X)
    L = _gram_zero_diag(Y)
    denom = np.sqrt(_hsic_unbiased(K, K) * _hsic_unbiased(L, L))
    if denom <= 0:
        return 0.0
    return _hsic_unbiased(K, L) / denom


# --------------------------------------------------------------------------- #
# RSA
# --------------------------------------------------------------------------- #
def _rankdata(a: np.ndarray) -> np.ndarray:
    """Ranks with ties averaged."""
    a = np.asarray(a, dtype=np.float64)
    order = np.argsort(a, kind="mergesort")
    sorted_a = a[order]
    ranks = np.empty(len(a), dtype=np.float64)
    i = 0
    while i < len(sorted_a):
        j = i
        while j + 1 < len(sorted_a) and sorted_a[j + 1] == sorted_a[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j + 2) / 2.0
        i = j + 1
    return ranks


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    ra, rb = _rankdata(a), _rankdata(b)
    ra = ra - ra.mean()
    rb = rb - rb.mean()
    denom = np.linalg.norm(ra) * np.linalg.norm(rb)
    return 0.0 if denom == 0 else float(ra @ rb / denom)


def _cosine_distance_matrix(X: np.ndarray) -> np.ndarray:
    Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)
    return 1.0 - Xn @ Xn.T


def rsa(X: np.ndarray, Y: np.ndarray) -> float:
    """Spearman correlation of the two models' pairwise cosine-distance matrices."""
    if X.shape[0] != Y.shape[0]:
        raise ValueError("RSA needs the same number of samples in both matrices")
    iu = np.triu_indices(X.shape[0], k=1)
    return spearman(_cosine_distance_matrix(X)[iu], _cosine_distance_matrix(Y)[iu])


# --------------------------------------------------------------------------- #
# nulls and controls
# --------------------------------------------------------------------------- #
def permutation_null(
    X: np.ndarray,
    Y: np.ndarray,
    metric: Callable[[np.ndarray, np.ndarray], float],
    n_permutations: int = 1000,
    seed: int = 0,
) -> Dict[str, float]:
    """Empirical null for a similarity metric by permuting rows of Y."""
    rng = np.random.default_rng(seed)
    observed = metric(X, Y)
    null = np.empty(n_permutations)
    for i in range(n_permutations):
        null[i] = metric(X, Y[rng.permutation(Y.shape[0])])
    p_value = (1.0 + float(np.sum(null >= observed))) / (1.0 + n_permutations)
    return {
        "observed": float(observed),
        "null_mean": float(null.mean()),
        "null_std": float(null.std()),
        "null_p95": float(np.quantile(null, 0.95)),
        "p_value": p_value,
        "n_permutations": n_permutations,
    }


def mean_raw_cosine(X: np.ndarray, Y: np.ndarray) -> float | None:
    """Mean cosine between corresponding rows. Only defined if dims match."""
    if X.shape[1] != Y.shape[1]:
        return None
    Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)
    Yn = Y / (np.linalg.norm(Y, axis=1, keepdims=True) + 1e-12)
    return float(np.mean(np.sum(Xn * Yn, axis=1)))


def center_features(X: np.ndarray) -> np.ndarray:
    """Remove the shared mean direction.

    Text embeddings are strongly anisotropic: the mean cosine between a vector
    and the corpus centroid measured 0.54-0.89 for the models used here. That
    common mode dominates the Gram matrix, so raw CKA compares "both spaces have
    a big shared direction" rather than "both spaces arrange concepts the same
    way" (raw CKA 0.98 vs centred CKA 0.55-0.67 on the same pairs). Centred CKA
    is the primary metric for that reason.
    """
    return X - X.mean(axis=0, keepdims=True)


def anisotropy(X: np.ndarray) -> float:
    """Mean cosine between each vector and the corpus centroid.

    0 = isotropic cloud, 1 = every vector points the same way.
    """
    Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)
    centroid = Xn.mean(axis=0)
    centroid /= np.linalg.norm(centroid) + 1e-12
    return float(np.mean(Xn @ centroid))


def compare(X: np.ndarray, Y: np.ndarray, n_permutations: int = 1000, seed: int = 0) -> Dict:
    """CKA (raw and anisotropy-controlled), RSA, and raw cosine for one model pair."""
    Xc, Yc = center_features(X), center_features(Y)
    return {
        "cka_centered": permutation_null(Xc, Yc, linear_cka, n_permutations, seed),
        "cka_raw": permutation_null(X, Y, linear_cka, n_permutations, seed),
        "rsa": permutation_null(X, Y, rsa, n_permutations, seed),
        "mean_raw_cosine": mean_raw_cosine(X, Y),
        "dims": [int(X.shape[1]), int(Y.shape[1])],
    }



def rotation_control(X: np.ndarray, seed: int = 0) -> Dict[str, float]:
    """A space versus a random orthogonal rotation of itself.

    CKA must be 1.0 and raw cosine must be ~0. The old harness only measured the
    second number and called it "no convergence".
    """
    rng = np.random.default_rng(seed)
    Q, _ = np.linalg.qr(rng.standard_normal((X.shape[1], X.shape[1])))
    rotated = X @ Q
    return {"cka": linear_cka(X, rotated), "raw_cosine": mean_raw_cosine(X, rotated)}


def random_control(n_samples: int, n_features: int, seed: int = 0, repeats: int = 5,
                   centered: bool = False) -> Dict[str, float]:
    """CKA between independent Gaussian spaces. Must sit at ~0 at any n/d."""
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(repeats):
        A = rng.standard_normal((n_samples, n_features))
        B = rng.standard_normal((n_samples, n_features))
        if centered:
            A, B = center_features(A), center_features(B)
        values.append(linear_cka(A, B))
    return {"mean": float(np.mean(values)), "std": float(np.std(values)),
            "max_abs": float(np.max(np.abs(values)))}
