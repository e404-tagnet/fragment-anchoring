#!/usr/bin/env bash
# Fetch the public-domain corpus used by the no-gradient baseline (Stage One lever test).
# Roughly 1.8M words of Project Gutenberg text. Not committed: ~10 MB of third-party text.
set -euo pipefail
cd "$(dirname "$0")" && mkdir -p corpus && cd corpus
for id in 1342 2701 1661 98 345 2600 74 76 5200 174 1400 25328; do
  [ -s "gutenberg_$id.txt" ] || curl -sS -L -o "gutenberg_$id.txt" "https://www.gutenberg.org/cache/epub/$id/pg$id.txt"
done
echo "corpus ready: $(cat *.txt | wc -w) words in $(ls *.txt | wc -l) files"
