# Run artifacts

The raw JSON behind every number in the top-level README. Committed so the claims can be
audited without pulling four embedding models and spending nine minutes of generation.

| file | what it is |
|---|---|
| `stage_one_convergence.json` | Stage One, 4 models × 132 concepts × 6 pairs, 1000 permutations each, plus controls |
| `stage_two_anchoring.json` | Stage Two, 7 passages × 3 conditions × 3 samples = 63 generations, with every generated text |

## Provenance

| | |
|---|---|
| repo commit | `28409c5` (pre-artifact commit; code unchanged since) |
| generated | 2026-12-28, UTC |
| host | Fedora 45, Ryzen 7 7840HS, CPU inference (no discrete GPU) |
| Stage One models | `all-minilm:latest`, `nomic-embed-text:latest`, `snowflake-arctic-embed:latest`, `mxbai-embed-large:latest` via Ollama |
| Stage Two generator | `cogito:8b`, temperature 0.9, top_p 0.95, num_predict 70 |
| Stage Two scorer | `nomic-embed-text:latest` |
| Stage Two ground truth | KJV via bible-api.com, fetched by `platonic-hypothesis/data/fetch_passages.py` |

## Reproduce

```bash
cd platonic-hypothesis
../.venv/bin/python experiments/stage_runner.py --stage 1      # ~45s
../.venv/bin/python experiments/stage_runner.py --stage 2      # ~9 min
```

Stage One is deterministic up to the permutation seeds, so it reproduces closely.
**Stage Two is sampling: it will not reproduce exactly.** Different seeds give different
generated text, and with n=7 passages the p-value will move. Treat the Stage Two file as
one draw from a noisy procedure, not as a fixed result. To make it tighter, raise
`samples_per_condition` and add passages in `data/passages.json`.

## Reading the files

Stage One: `pairs.<a>~<b>.cka_centered` is the primary metric (`observed`, `p_value`,
`null_mean`, `null_p95`). `cka_raw` is the uncentred version, kept to show the anisotropy
effect. `controls` holds the rotation and random-space checks — if
`controls.rotation_cka` is not 1.0 or `controls.random_cka_centered_max_abs` is not small,
the pairs should not be interpreted.

Stage Two: `conditions` holds the summary per condition; `comparisons` holds the paired
permutation tests; `trials` holds all 63 generations with `sim_true`, `sim_decoy`,
`discrimination` and `f1`, so any scoring choice can be re-derived or challenged.
