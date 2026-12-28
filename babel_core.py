#!/usr/bin/env python3
"""Library of Babel core: a genuinely invertible text space.

Design notes
------------
Borges' library is every possible book. To be faithful, the page space must be
``BASE ** PAGE_LEN`` pages, because every one of the 3200 character positions can
hold any of 29 symbols. Earlier revisions of this module capped the space at
``1_000_000 * 4 * 5 * 32 * 410 = 262,400,000,000`` pages, which is only ~29**7.8
distinct pages. Every text longer than about seven characters therefore wrapped
around and browse(search(text)) did NOT return the text. That is the bug this
module exists to kill.

With ``BASE ** PAGE_LEN`` pages the mapping is a bijection:

    text (normalised, right-padded) <-> integer index <-> address

so ``browse_by_address(search_by_content(t))[:len(t)] == t`` holds for every
input up to PAGE_LEN characters. There is exactly one address per page and one
page per address.

The address keeps the classic five-part shape, but ``hexagon`` is a real
arbitrary-precision integer (as it is on libraryofbabel.info) instead of a
truncated one.

Honest limitation: this space is uniform. It is a deterministic enumeration of
strings, not a probability distribution over meanings. It is a good demo and a
good store; it is NOT evidence for any semantic claim.
"""

from __future__ import annotations

import hashlib
import random
import sys
from dataclasses import dataclass
from pathlib import Path

# A real Babel address carries ~4680 decimal digits (the space is 29**3200), which
# exceeds CPython's default int<->str guard of 4300 digits.
if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)

ALPHABET = "abcdefghijklmnopqrstuvwxyz, ."
BASE = len(ALPHABET)
PAGE_LEN = 3200

WALLS = 4
SHELVES = 5
VOLUMES = 32
PAGES = 410

PAGES_PER_HEXAGON = WALLS * SHELVES * VOLUMES * PAGES  # 262_400
TOTAL_PAGES = BASE**PAGE_LEN
HEXAGONS = -(-TOTAL_PAGES // PAGES_PER_HEXAGON)  # ceil

CHAR_TO_DIGIT = {c: i for i, c in enumerate(ALPHABET)}
DIGIT_TO_CHAR = {i: c for i, c in enumerate(ALPHABET)}
PAD_CHAR = " "


# --------------------------------------------------------------------------- #
# text <-> integer
# --------------------------------------------------------------------------- #
def normalize(text: str) -> str:
    """Lowercase and drop any symbol outside the alphabet."""
    return "".join(c for c in text.lower() if c in ALPHABET)


def pad_text(text: str) -> str:
    """Normalise, truncate to PAGE_LEN, right-pad with spaces."""
    return normalize(text)[:PAGE_LEN].ljust(PAGE_LEN, PAD_CHAR)


def text_to_int(text: str) -> int:
    """Convert padded text to its page index. Not normalising internally."""
    n = 0
    for c in text:
        n = n * BASE + CHAR_TO_DIGIT[c]
    return n


def int_to_text(n: int, length: int = PAGE_LEN) -> str:
    """Convert a page index back to text."""
    if not 0 <= n < TOTAL_PAGES:
        raise ValueError("index out of range for the library")
    chars = [PAD_CHAR] * length
    for i in range(length - 1, -1, -1):
        n, r = divmod(n, BASE)
        chars[i] = DIGIT_TO_CHAR[r]
    return "".join(chars)


# --------------------------------------------------------------------------- #
# address <-> index
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Address:
    hexagon: int
    wall: int
    shelf: int
    volume: int
    page: int

    def __str__(self) -> str:
        return f"{self.hexagon}:{self.wall}:{self.shelf}:{self.volume}:{self.page}"

    def short(self, keep: int = 12) -> str:
        """Display form with a truncated hexagon number."""
        h = str(self.hexagon)
        if len(h) <= keep * 2:
            return str(self)
        return f"{h[:keep]}...{h[-keep:]}:{self.wall}:{self.shelf}:{self.volume}:{self.page}"


def _validate(addr: Address) -> None:
    if not 1 <= addr.hexagon <= HEXAGONS:
        raise ValueError(f"hexagon must be 1..{HEXAGONS}")
    if not 1 <= addr.wall <= WALLS:
        raise ValueError(f"wall must be 1..{WALLS}")
    if not 1 <= addr.shelf <= SHELVES:
        raise ValueError(f"shelf must be 1..{SHELVES}")
    if not 1 <= addr.volume <= VOLUMES:
        raise ValueError(f"volume must be 1..{VOLUMES}")
    if not 1 <= addr.page <= PAGES:
        raise ValueError(f"page must be 1..{PAGES}")


def address_to_index(addr: Address) -> int:
    _validate(addr)
    return (
        ((((addr.hexagon - 1) * WALLS + (addr.wall - 1)) * SHELVES + (addr.shelf - 1))
         * VOLUMES + (addr.volume - 1)) * PAGES + (addr.page - 1)
    )


def index_to_address(index: int) -> Address:
    if not 0 <= index < TOTAL_PAGES:
        raise ValueError("index out of range for the library")
    page, index = (index % PAGES) + 1, index // PAGES
    volume, index = (index % VOLUMES) + 1, index // VOLUMES
    shelf, index = (index % SHELVES) + 1, index // SHELVES
    wall, index = (index % WALLS) + 1, index // WALLS
    return Address(index + 1, wall, shelf, volume, page)


def parse_address(text: str) -> Address:
    parts = text.replace(".", ":").strip().split(":")
    if len(parts) != 5:
        raise ValueError("Address must be hexagon:wall:shelf:volume:page")
    return Address(*(int(p) for p in parts))


# --------------------------------------------------------------------------- #
# operations
# --------------------------------------------------------------------------- #
def search_by_content(text: str) -> Address:
    """Address of the page whose text starts with ``text``."""
    return index_to_address(text_to_int(pad_text(text)))


def browse_by_address(address: str | Address) -> str:
    """Full page at an address."""
    addr = address if isinstance(address, Address) else parse_address(str(address))
    return int_to_text(address_to_index(addr), PAGE_LEN)


def search_and_browse(text: str) -> tuple[Address, str]:
    addr = search_by_content(text)
    return addr, browse_by_address(addr)


def locate_snippet(text: str, seed=None) -> tuple[Address, str, int]:
    """Address and page where ``text`` appears at a pseudo-random offset."""
    snippet = normalize(text)[:PAGE_LEN]
    if not snippet:
        raise ValueError("empty snippet")
    seed_value = stable_seed("snippet", snippet) if seed is None else stable_seed("snippet", snippet, seed)
    rng = random.Random(seed_value)
    offset = rng.randrange(0, PAGE_LEN - len(snippet) + 1)
    filler = lambda n: "".join(rng.choice(ALPHABET) for _ in range(n))
    page = filler(offset) + snippet + filler(PAGE_LEN - offset - len(snippet))
    index = text_to_int(page)
    return index_to_address(index), page, offset


def random_page_from_seed(seed_value) -> str:
    """Deterministic pseudo-random page. Not part of the bijection."""
    rng = random.Random(seed_value)
    return "".join(rng.choice(ALPHABET) for _ in range(PAGE_LEN))


def stable_seed(*parts) -> int:
    h = hashlib.sha256()
    for p in parts:
        h.update(str(p).encode())
        h.update(b"|")
    return int.from_bytes(h.digest(), "big")


def save_page(address, page_text: str, filename: str | Path = "library_page.txt") -> Path:
    path = Path(filename)
    path.write_text(f"Address: {address}\n\n{page_text}", encoding="utf-8")
    return path


# --------------------------------------------------------------------------- #
# self-check
# --------------------------------------------------------------------------- #
def _selfcheck() -> None:
    samples = ["", "a", "abc", "abcdefgh", "in the beginning was the word",
               "Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
               "x" * PAGE_LEN, "Mixed CASE with punctuation, and a full stop."]
    for s in samples:
        addr, page = search_and_browse(s)
        expected = pad_text(s)
        assert page == expected, f"round trip failed for {s[:40]!r}"
        assert browse_by_address(str(addr)) == page
        assert address_to_index(parse_address(str(addr))) == text_to_int(expected)
    assert int_to_text(text_to_int(pad_text("abc"))).startswith("abc")
    print(f"selfcheck ok: {len(samples)} inputs round trip, space=29^{PAGE_LEN} pages")


if __name__ == "__main__":
    _selfcheck()
