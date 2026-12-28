#!/usr/bin/env python3
"""Fetch ground-truth passages for Stage Two.

Passages are fetched from bible-api.com (KJV, public domain) and stored with their
source URL so the ground truth is verifiable rather than typed from memory.

    python3 data/fetch_passages.py
"""

import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REFERENCES = [
    "genesis 1:1-4",
    "john 1:1-5",
    "psalms 23:1-4",
    "ecclesiastes 3:1-4",
    "isaiah 40:28-31",
    "luke 2:8-11",
    "revelation 21:1-4",
    "proverbs 3:5-6",
]

OUT = Path(__file__).parent / "passages.json"


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def fetch(reference: str) -> dict:
    url = f"https://bible-api.com/{reference.replace(' ', '+')}?translation=kjv"
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = json.load(resp)
    text = clean(data.get("text", ""))
    if not text:
        raise RuntimeError(f"empty text for {reference}")
    return {
        "id": reference.replace(" ", "_"),
        "reference": data["reference"],
        "translation": data.get("translation_name", "King James Version"),
        "source_url": url,
        "text": text,
        "n_words": len(text.split()),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


def main() -> int:
    passages = []
    for ref in REFERENCES:
        try:
            p = fetch(ref)
            passages.append(p)
            print(f"  {p['reference']:22s} {p['n_words']:4d} words")
        except Exception as exc:
            print(f"  FAILED {ref}: {exc}", file=sys.stderr)
    if not passages:
        print("no passages fetched", file=sys.stderr)
        return 1
    OUT.write_text(json.dumps(passages, indent=2, ensure_ascii=False))
    print(f"\nwrote {len(passages)} passages to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
