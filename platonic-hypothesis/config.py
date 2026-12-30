"""Configuration for the convergence / fragment-anchoring experiments.

Every model listed here is a real model served by Ollama. Nothing here is a
random projection or a stand-in for a model.
"""

# --------------------------------------------------------------------------- #
# Stage One: cross-model representational convergence
# --------------------------------------------------------------------------- #
STAGE_ONE_CONFIG = {
    "models": {
        # label -> ollama model name. Pull with `ollama pull <name>`.
        "minilm": {"model": "all-minilm:latest"},            # 22M params, 384d
        "nomic": {"model": "nomic-embed-text:latest"},        # 137M params, 768d
        "arctic": {"model": "snowflake-arctic-embed:latest"},  # 335M params, 1024d
        "mxbai": {"model": "mxbai-embed-large:latest"},       # 335M params, 1024d
    },
    "concepts": [
        # animals
        "dog", "cat", "horse", "bird", "fish", "insect", "wolf", "sheep",
        # body
        "hand", "heart", "eye", "blood", "bone", "skin",
        # nature
        "tree", "river", "mountain", "sky", "earth", "sea", "fire", "water",
        "stone", "wind", "rain", "snow",
        # time
        "morning", "evening", "yesterday", "tomorrow", "century", "spring", "winter",
        # people
        "mother", "father", "child", "friend", "enemy", "king", "servant",
        "teacher", "doctor", "soldier", "merchant", "stranger",
        # built world
        "house", "door", "window", "bridge", "road", "wall", "roof", "tower",
        "city", "village", "market", "temple", "prison", "garden",
        # abstraction
        "love", "hate", "fear", "hope", "truth", "lie", "good", "evil",
        "justice", "mercy", "pride", "shame", "grief", "joy", "anger", "patience",
        # quantity and quality
        "big", "small", "hot", "cold", "fast", "slow", "heavy", "light",
        "empty", "full", "clean", "dirty", "old", "new",
        # action
        "run", "walk", "sleep", "eat", "drink", "speak", "listen", "think",
        "remember", "forget", "build", "break", "give", "take", "buy", "sell",
        "begin", "finish", "rise", "fall", "grow", "die",
        # knowledge and art
        "book", "word", "song", "music", "painting", "story", "number",
        "colour", "shape", "sound", "silence", "question", "answer",
        # multi-word concepts (tests phrase handling as well as single tokens)
        "free will", "common sense", "social contract", "natural law",
        "cold war", "middle age", "black market", "public opinion",
    ],
    "n_permutations": 1000,
    # Heuristic reading guide, not a gate. See README: the permutation nulls are
    # the evidence; these numbers only label the output for a human reader.
    "criteria": {"cka_substantial": 0.40, "rsa_substantial": 0.40, "alpha": 0.01},
}

# --------------------------------------------------------------------------- #
# Stage Two: does a known fragment steer generation toward the true continuation?
# --------------------------------------------------------------------------- #
STAGE_TWO_CONFIG = {
    "passages_file": "data/passages.json",
    "generator": {
        "model": "cogito:8b",
        "temperature": 0.9,
        "top_p": 0.95,
        "num_predict": 70,
        "seed": None,
    },
    "samples_per_condition": 3,
    "conditions": ["anchored", "random_anchor", "topic_only"],
    "anchor_words": 8,       # fragment length taken from the start of the passage
    "target_words": 40,      # held-out continuation used as ground truth
    "n_permutations": 5000,
    "scorer_model": "nomic-embed-text:latest",
}

# --------------------------------------------------------------------------- #
# Stage Three: fragment as a retrieval key on unseen documents
# --------------------------------------------------------------------------- #
STAGE_THREE_CONFIG = {
    "corpus": "data/synthetic_corpus.json",
    "scorer_model": "nomic-embed-text:latest",
    "note": ("24 synthetic documents, 6 domains x 4. Topic label narrows to 4, so the "
             "topic-only baseline ceiling is 25% within domain."),
}

# --------------------------------------------------------------------------- #
# Library of Babel demo app
# --------------------------------------------------------------------------- #
BABEL_CONFIG = {
    "alphabet": "abcdefghijklmnopqrstuvwxyz, .",
    "page_length": 3200,
    "note": "space is 29**3200 pages; see babel_core.py. Demo only, not evidence.",
}

FLASK_CONFIG = {
    "host": "127.0.0.1",
    "port": 5000,
    "debug": False,
    "secret_key_env": "PH_SECRET_KEY",
}

LOGGING_CONFIG = {"log_dir": "experiment_logs"}
