"""Tests for babel_core and the similarity metrics.

Run with either:
    python3 -m unittest discover -s tests -v
    python3 -m pytest tests -q
"""

import sys
import unittest
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "platonic-hypothesis"))

import babel_core as C
from embeddings import metrics


class TestBabelRoundTrip(unittest.TestCase):
    """The property the old implementation violated: search must be invertible."""

    SAMPLES = [
        "",
        "a",
        "ab",
        "abc",
        "abcdefg",
        "abcdefgh",
        "in the beginning was the word",
        "Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
        "Mixed CASE, with punctuation. And a full stop.",
        "x" * C.PAGE_LEN,
    ]

    def test_browse_of_search_returns_the_text(self):
        for text in self.SAMPLES:
            with self.subTest(text=text[:32]):
                addr, page = C.search_and_browse(text)
                self.assertEqual(page, C.pad_text(text))

    def test_address_parses_back_to_the_same_index(self):
        for text in self.SAMPLES:
            addr = C.search_by_content(text)
            index = C.address_to_index(C.parse_address(str(addr)))
            self.assertEqual(index, C.text_to_int(C.pad_text(text)))

    def test_browse_is_deterministic(self):
        addr = C.search_by_content("deterministic")
        self.assertEqual(C.browse_by_address(addr), C.browse_by_address(str(addr)))

    def test_distinct_texts_get_distinct_addresses(self):
        a = C.search_by_content("hello world")
        b = C.search_by_content("hello worlds")
        self.assertNotEqual(str(a), str(b))

    def test_page_length_always(self):
        for text in ("", "short", "y" * 5000):
            self.assertEqual(len(C.browse_by_address(C.search_by_content(text))), C.PAGE_LEN)

    def test_out_of_range_address_rejected(self):
        with self.assertRaises(ValueError):
            C.parse_address("1:1:1:1")
        with self.assertRaises(ValueError):
            C.browse_by_address("1:99:1:1:1")

    def test_space_is_full_size(self):
        self.assertEqual(C.TOTAL_PAGES, C.BASE ** C.PAGE_LEN)

    def test_snippet_is_present_in_its_page(self):
        snippet = "the quick brown fox"
        addr, page, offset = C.locate_snippet(snippet)
        self.assertTrue(page.startswith(page[:offset]))
        self.assertEqual(page[offset:offset + len(snippet)], snippet)
        self.assertEqual(C.browse_by_address(addr), page)


class TestMetrics(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(0)
        self.X = self.rng.standard_normal((60, 48))

    def test_cka_self_is_one(self):
        self.assertAlmostEqual(metrics.linear_cka(self.X, self.X), 1.0, places=8)

    def test_cka_scale_invariant(self):
        self.assertAlmostEqual(metrics.linear_cka(self.X, 3.0 * self.X), 1.0, places=8)

    def test_cka_rotation_invariant(self):
        control = metrics.rotation_control(self.X)
        self.assertAlmostEqual(control["cka"], 1.0, places=8)
        # the metric the old harness used collapses on the same pair
        self.assertLess(abs(control["raw_cosine"]), 0.2)

    def test_cka_random_baseline_is_zero(self):
        for d in (48, 384, 1024):
            control = metrics.random_control(60, d, seed=1)
            self.assertLess(control["max_abs"], 0.10, f"baseline too high at d={d}")

    def test_shuffled_labels_destroy_the_correlation(self):
        shuffled = self.X[self.rng.permutation(self.X.shape[0])]
        self.assertLess(abs(metrics.linear_cka(self.X, shuffled)), 0.10)

    def test_rsa_self_is_one(self):
        self.assertAlmostEqual(metrics.rsa(self.X, self.X), 1.0, places=6)

    def test_rsa_shuffled_is_near_zero(self):
        shuffled = self.X[self.rng.permutation(self.X.shape[0])]
        self.assertLess(abs(metrics.rsa(self.X, shuffled)), 0.15)

    def test_permutation_null_detects_real_agreement(self):
        Y = self.X @ np.eye(self.X.shape[1]) + 0.05 * self.rng.standard_normal(self.X.shape)
        result = metrics.permutation_null(self.X, Y, metrics.linear_cka, n_permutations=200)
        self.assertGreater(result["observed"], 0.9)
        self.assertLess(result["p_value"], 0.05)


class TestStageThreeCorpus(unittest.TestCase):
    """The synthetic corpus and its query levels, which Stage Three depends on."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(REPO_ROOT / "platonic-hypothesis"))
        from fragment_anchoring import corpus
        cls.corpus = corpus
        cls.docs = corpus.build_corpus()
        cls.queries = corpus.build_queries(cls.docs)

    def test_corpus_is_deterministic(self):
        again = self.corpus.build_corpus()
        self.assertEqual([d["text"] for d in self.docs], [d["text"] for d in again])

    def test_shape(self):
        self.assertEqual(len(self.docs), 48)
        self.assertEqual(len({d["domain"] for d in self.docs}), 6)
        counts = {}
        for d in self.docs:
            counts[d["domain"]] = counts.get(d["domain"], 0) + 1
        self.assertEqual(set(counts.values()), {8})
        self.assertEqual(len(self.queries), 48 * len(self.corpus.FRAGMENT_LEVELS))

    def test_twins_are_near_duplicates_not_copies(self):
        by_id = {d["id"]: d for d in self.docs}
        for doc in self.docs:
            if not doc["id"].endswith("t"):
                twin = by_id[doc["id"] + "t"]
                self.assertEqual(twin["domain"], doc["domain"])
                self.assertNotEqual(twin["text"], doc["text"])
                self.assertNotEqual(twin["name"], doc["name"])

    def test_no_doubled_articles(self):
        # regression: frames supplied "a" and PARTS also began with "a"
        for doc in self.docs:
            self.assertNotIn(" a a ", doc["text"], doc["id"])

    def test_shared_fact_is_identical_within_domain_and_unique_across(self):
        fracs = {}
        for doc in self.docs:
            frags = self.corpus.make_fragments(doc)
            fracs.setdefault(doc["domain"], set()).add(frags["shared_fact"])
        for domain, values in fracs.items():
            self.assertEqual(len(values), 1, f"{domain} shared_fact not constant")
        self.assertEqual(len({next(iter(v)) for v in fracs.values()}), 6)

    def test_reordering_actually_reorders(self):
        for doc in self.docs[:8]:
            frags = self.corpus.make_fragments(doc)
            self.assertNotEqual(frags["reordered"], frags["verbatim"], doc["id"])

    def test_no_name_level_drops_the_name(self):
        for doc in self.docs[:8]:
            frags = self.corpus.make_fragments(doc)
            self.assertNotIn(doc["name"], frags["no_name"], doc["id"])


class TestCountBased(unittest.TestCase):
    """The no-gradient baseline used to widen the Stage One lever."""

    def setUp(self):
        sys.path.insert(0, str(REPO_ROOT / "platonic-hypothesis"))
        from embeddings import count_based
        self.cb = count_based

    def test_tokenise_lowercases_and_splits(self):
        self.assertEqual(self.cb.tokenise("Dog, CAT! 3 river's"), ["dog", "cat", "river's"])

    def test_cooccurrence_is_symmetric(self):
        ids = np.array([0, 1, 2, 3, 4, 0, 1])
        C = self.cb.cooccurrence(ids, 5, window=2)
        self.assertTrue(np.allclose(C, C.T))

    def test_ppmi_is_non_negative_and_zero_where_independent(self):
        C = np.array([[0.0, 0.0], [0.0, 0.0]])
        self.assertTrue(np.all(self.cb.ppmi(np.array([[5.0, 5.0], [5.0, 5.0]])) >= 0))
        # a diagonal co-occurrence matrix: same-word pairs get positive PMI, cross pairs none
        M = self.cb.ppmi(np.array([[9.0, 0.0], [0.0, 9.0]]))
        self.assertTrue(np.all(np.diag(M) > 0))
        self.assertAlmostEqual(float(M[0, 1]), 0.0)
        self.assertAlmostEqual(float(M[1, 0]), 0.0)

    def test_embeddings_are_unit_norm_and_deterministic(self):
        import tempfile, pathlib
        text = (" ".join(["the river ran to the sea and the sea was cold"] * 60) + " " +
                " ".join(["a dog barked at the wolf near the river bank"] * 60))
        with tempfile.TemporaryDirectory() as td:
            f = pathlib.Path(td) / "c.txt"; f.write_text(text)
            a, info_a = self.cb.build_count_embeddings(
                [f], ["river", "sea", "dog", "wolf"], vocab_size=200, dim=10)
            b, _ = self.cb.build_count_embeddings(
                [f], ["river", "sea", "dog", "wolf"], vocab_size=200, dim=10)
        self.assertEqual(sorted(a), sorted(b))
        for v in a.values():
            self.assertAlmostEqual(float(np.linalg.norm(v)), 1.0, places=6)
        for k in a:
            self.assertTrue(np.allclose(a[k], b[k]))
        self.assertGreater(info_a["n_cooccurrence_pairs"], 0)
        self.assertLessEqual(info_a["dim"], 10)


class TestBinomialTail(unittest.TestCase):
    def test_edges(self):
        sys.path.insert(0, str(REPO_ROOT / "platonic-hypothesis"))
        from fragment_anchoring.retrieval import binomial_tail
        self.assertEqual(binomial_tail(0, 10, 0.5), 1.0)
        self.assertAlmostEqual(binomial_tail(10, 10, 0.5), 0.5 ** 10, places=12)
        self.assertAlmostEqual(binomial_tail(5, 10, 0.5), 0.623046875, places=9)
        # all successes at chance level is maximally surprising
        self.assertLess(binomial_tail(48, 48, 0.125), 1e-40)


if __name__ == "__main__":
    unittest.main(verbosity=2)
