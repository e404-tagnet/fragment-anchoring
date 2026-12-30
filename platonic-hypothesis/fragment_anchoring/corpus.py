"""A synthetic corpus of documents no model can have memorised.

Why synthetic: Stage Two failed partly because it tested recall of the King James Bible,
which GPT-class models have read a million times. Any claim about *navigating* a space has
to be tested on text the model has never seen, where the ground truth is exact and known
by construction.

Design: 6 domains x 4 documents = 24 documents. Each document describes one fictional
device, with unique invented names, places, years and numbers. Generated deterministically
from a seed, so runs are reproducible and the pool is auditable.

The domain label is deliberately informative-but-insufficient: it narrows 24 documents to
4. That makes "topic only" a fair control with a known ceiling of 25%, rather than a
strawman that scores zero.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Dict, List

SEED = 20261228

DOMAINS = [
    "hydraulic machinery", "optical instruments", "acoustic devices",
    "thermal systems", "textile apparatus", "ceramic kilns",
]

# Unique, invented, pronounceable-but-unusual names. Nothing here collides with real
# products, so a model cannot have memorised any of this text.
NAMES = [
    ["Velkarth", "Brannock", "Ostrevine", "Hallimund"],
    ["Cindral", "Perrowick", "Aurelith", "Thornsgate"],
    ["Dunmarch", "Ebonvale", "Skarrow", "Wrenfield"],
    ["Marlowe", "Tessaly", "Grimsby", "Oakhurst"],
    ["Pellucid", "Vantarrow", "Ismeral", "Quillbeck"],
    ["Rothersay", "Amberly", "Corthwaite", "Lindisfarne"],
]

# No leading article: the frames supply it, otherwise you get "drive a a ram".
PARTS = [
    ("counter-weighted ram", "the relief valve seizes above 40 bar"),
    ("ground borosilicate prism", "the collimator drifts when the housing warms"),
    ("tuned brass resonator", "the damping felt degrades in humid air"),
    ("helical exchanger coil", "the return line clogs with scale"),
    ("reciprocating dobby", "the warp tensioner slips under load"),
    ("downdraft firebox", "the flue damper sticks after a long firing"),
]

# Each domain also gets 4 near-duplicate "twin" documents: same domain, same sentence
# shape, different name/city/year/cycle count. Twins are hard negatives - a fragment that
# only encodes the subject will not tell a document from its twin.
TWIN_NAMES = [
    ["Velkarne", "Brannoch", "Ostrevale", "Hallimere"],
    ["Cindrale", "Perrowicke", "Aurithane", "Thornsgarth"],
    ["Dunmarsh", "Ebonmoor", "Skarrick", "Wrenfell"],
    ["Marlowen", "Tessalind", "Grimsdale", "Oakenholt"],
    ["Pellucine", "Vantarrowe", "Ismerel", "Quillbec"],
    ["Rothersaye", "Amberleigh", "Corthwaithe", "Lindisfarn"],
]

MATERIALS = ["cast iron", "phosphor bronze", "annealed nickel", "laminated beech",
             "sintered alumina", "galvanised steel"]

CITIES = ["Tarnholt", "Vessmere", "Grimsdale", "Aldermoor", "Caldervale", "Brackenhill",
          "Ostmarsh", "Fenwick Cross", "Marlthorpe", "Ravensdale", "Thistledown", "Cobbleworth"]

FRAMES = [
    "{name} was built at {city} between {y1} and {y2} to drive a {part} made of {material}. "
    "The workshop log recorded {n} completed cycles before the first rebuild. "
    "Operators noted that {fault}. "
    "The unit was retired when a replacement arrived from {city2}.",

    "A {part} of {material} is the working heart of the {name}, assembled at {city} in {y1}. "
    "Its service record lists {n} cycles and one forced stop, because {fault}. "
    "By {y2} the design had been superseded by work at {city2}.",

    "In {y1} the {city} works issued drawings for the {name}, a machine built around "
    "a {part} of {material}. Field reports after {n} cycles describe a single recurring "
    "problem: {fault}. Production ended in {y2}, when {city2} took over the contract.",

    "{name} (built {city}, {y1}-{y2}) couples a {part} of {material} to a flywheel. "
    "The maintenance ledger records {n} cycles and notes that {fault}. "
    "Later units were assembled at {city2} to the same drawings.",
]

QUERY_STOP = set("a an the of to and was were is are in at by for with from its it that this "
                 "on as or be been".split())


def build_corpus(seed: int = SEED) -> List[Dict]:
    """Deterministic corpus of 24 documents."""
    rng = random.Random(seed)
    docs = []
    for d, domain in enumerate(DOMAINS):
        for k in range(4):
            name = NAMES[d][k]
            part, fault = PARTS[d]
            city = CITIES[(d * 4 + k) % len(CITIES)]
            city2 = CITIES[(d * 4 + k + 3) % len(CITIES)]
            if city2 == city:
                city2 = CITIES[(d * 4 + k + 5) % len(CITIES)]
            y1 = 1900 + (d * 4 + k) * 3
            doc = {
                "id": f"d{d}_doc{k}",
                "domain": domain,
                "name": name,
                "fault": fault,
                "text": FRAMES[(d + k) % len(FRAMES)].format(
                    name=name, city=city, city2=city2, part=part, material=MATERIALS[(d + k) % len(MATERIALS)],
                    y1=y1, y2=y1 + 7 + k, n=120 + 17 * (d + k), fault=fault,
                ),
            }
            docs.append(doc)

            # near-duplicate twin: differs in name, city, year, cycles and material
            twin_doc = {
                "id": f"d{d}_doc{k}t",
                "domain": domain,
                "name": TWIN_NAMES[d][k],
                "fault": fault,
                "text": FRAMES[(d + k + 2) % len(FRAMES)].format(
                    name=TWIN_NAMES[d][k], city=city2,
                    city2=CITIES[(d * 4 + k + 6) % len(CITIES)],
                    part=part,
                    material=MATERIALS[(d + k + 3) % len(MATERIALS)],
                    y1=y1 + 2, y2=y1 + 2 + 7 + k, n=120 + 17 * (d + k) + 29, fault=fault,
                ),
            }
            docs.append(twin_doc)

    names = [x["name"] for x in docs]
    assert len(set(names)) == len(names), f"duplicate document names: {sorted({n for n in names if names.count(n) > 1})}"
    return docs


# --------------------------------------------------------------------------- #
# fragments: the query a user would actually have
# --------------------------------------------------------------------------- #
def _content_words(text: str) -> List[str]:
    import re
    return [w for w in re.findall(r"[a-z0-9']+", text.lower()) if w not in QUERY_STOP]


SYNONYMS = {
    "built": "constructed", "machine": "apparatus", "working": "operative",
    "heart": "core", "assembled": "erected", "service": "maintenance",
    "record": "ledger", "forced": "unplanned", "stop": "halt", "design": "scheme",
    "superseded": "replaced", "drawings": "plans", "unit": "example", "problem": "fault",
    "production": "manufacture", "contract": "commission", "couples": "joins",
    "reports": "accounts", "notes": "observes", "issued": "published",
}


def make_fragments(doc: Dict, seed: int = SEED) -> Dict[str, str]:
    """Five degraded fragments of one document, from whole-sentence down to a topic.

    These simulate what a person actually has when they "half remember" something:
    a verbatim line, a line with words missing, a paraphrase, reordered clauses, or
    barely anything at all.
    """
    rng = random.Random(f"{seed}:{doc['id']}")
    first_sentence = doc["text"].split(". ")[0] + "."
    words = first_sentence.split()

    # verbatim: what they copied down
    verbatim = first_sentence

    # light: a couple of words lost
    light_words = [w for i, w in enumerate(words) if rng.random() > 0.18]
    light = " ".join(light_words)

    # paraphrase: synonym swaps, so wording differs but meaning survives
    paraphrase = " ".join(SYNONYMS.get(w.strip(".,"), w) for w in words)

    # reordered: 4-word chunks shuffled. Wording survives, order does not, so
    # exact-substring matching fails while an embedding still has most of the signal.
    chunks = [words[i:i + 4] for i in range(0, len(words), 4)]
    rng.shuffle(chunks)
    reordered = " ".join(" ".join(c) for c in chunks)

    # heavy: most words gone, only scattered content words left
    content = [w for w in words if w.strip(".,").lower() not in QUERY_STOP]
    keep = max(3, int(len(content) * 0.4))
    heavy = " ... ".join(rng.sample(content, keep))

    # no_name: the proper noun removed. Forces reliance on the other facts (city, year,
    # material), which are unique per document. This is the realistic case: people often
    # forget the exact name but remember the details.
    no_name = first_sentence.replace(doc["name"], "it").replace("  ", " ")

    # shared_fact: the bare fault phrase, byte-identical across all 8 documents in the
    # domain. The lower bound of what a fragment can tell you: it identifies the subject
    # and nothing else, so it cannot beat chance within the domain. (Extracting the whole
    # sentence would smuggle in the unique cycle count via its frame - that inflated this
    # level from chance to 25% in an earlier revision.)
    shared_fact = doc["fault"]

    return {
        "verbatim": verbatim,
        "no_name": no_name,
        "light": light,
        "paraphrase": paraphrase,
        "reordered": reordered,
        "heavy": heavy,
        "shared_fact": shared_fact,
        "topic_only": doc["domain"],
    }


FRAGMENT_LEVELS = ["verbatim", "no_name", "light", "paraphrase", "reordered",
                   "heavy", "shared_fact", "topic_only"]


def build_queries(docs: List[Dict], seed: int = SEED) -> List[Dict]:
    """One query per document per fragment level."""
    queries = []
    for doc in docs:
        frags = make_fragments(doc, seed)
        for level in FRAGMENT_LEVELS:
            queries.append({
                "query_id": f"{doc['id']}::{level}",
                "doc_id": doc["id"],
                "domain": doc["domain"],
                "level": level,
                "text": frags[level],
            })
    return queries


if __name__ == "__main__":
    docs = build_corpus()
    qs = build_queries(docs)
    out = Path(__file__).resolve().parent.parent / "data" / "synthetic_corpus.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"docs": docs, "queries": qs}, indent=2))
    print(f"{len(docs)} docs, {len(qs)} queries -> {out}")
    d = docs[0]
    print(f"\nexample doc [{d['id']}] ({d['domain']}):\n  {d['text']}")
    for lvl, txt in make_fragments(d).items():
        print(f"  {lvl:12s} {txt[:110]}")
