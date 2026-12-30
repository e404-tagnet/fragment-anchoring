"""Main experiment runner.

    python3 experiments/stage_runner.py            # both stages
    python3 experiments/stage_runner.py --stage 1  # convergence only
    python3 experiments/stage_runner.py --stage 2  # anchoring only
    python3 experiments/stage_runner.py --stage 3  # retrieval only

Failures propagate: the process exits non-zero if a stage raises, instead of
printing a tidy summary and exiting 0 the way the previous version did.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import STAGE_ONE_CONFIG, STAGE_THREE_CONFIG, STAGE_TWO_CONFIG
from embeddings.convergence_test import ConvergenceTest
from fragment_anchoring.anchoring import FragmentAnchoringTest
from fragment_anchoring.retrieval import FragmentRetrievalTest


class PlatonicHypothesisRunner:
    def __init__(self, output_dir: str = "experiment_logs"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.results = {}
        self.timestamp = datetime.now(timezone.utc).isoformat()

    def run_stage_one(self) -> dict:
        print("\n" + "=" * 66)
        print("STAGE ONE: cross-model representational convergence")
        print("=" * 66)
        test = ConvergenceTest(STAGE_ONE_CONFIG)
        results = test.run()
        print()
        print(test.report())
        path = test.save_results(str(self.output_dir))
        print(f"\nresults saved: {path}")
        self.results["stage_one"] = results
        self.results["stage_one_file"] = path
        return results

    def run_stage_two(self, max_passages: int | None = None) -> dict:
        print("\n" + "=" * 66)
        print("STAGE TWO: fragment anchoring vs control")
        print("=" * 66)
        test = FragmentAnchoringTest(STAGE_TWO_CONFIG)
        results = test.run(max_passages=max_passages)
        print()
        print(test.report())
        path = test.save_results(str(self.output_dir))
        print(f"\nresults saved: {path}")
        self.results["stage_two"] = results
        self.results["stage_two_file"] = path
        return results

    def run_stage_three(self) -> dict:
        print("\n" + "=" * 66)
        print("STAGE THREE: fragment as a retrieval key on unseen documents")
        print("=" * 66)
        test = FragmentRetrievalTest(STAGE_THREE_CONFIG)
        results = test.run()
        print()
        print(test.report())
        path = test.save_results(str(self.output_dir))
        print(f"\nresults saved: {path}")
        self.results["stage_three"] = results
        self.results["stage_three_file"] = path
        return results

    def run_all(self, max_passages: int | None = None) -> dict:
        self.run_stage_one()
        self.run_stage_two(max_passages=max_passages)
        self.save_summary()
        return self.results

    def save_summary(self) -> str:
        filename = self.output_dir / f"summary_{self.timestamp.replace(':', '-')}.json"
        summary = {
            "timestamp": self.timestamp,
            "stage_one_verdict": self.results.get("stage_one", {}).get("verdict"),
            "stage_two_reading": self.results.get("stage_two", {}).get("reading"),
            "stage_one_file": self.results.get("stage_one_file"),
            "stage_two_file": self.results.get("stage_two_file"),
        }
        filename.write_text(json.dumps(summary, indent=2, default=float))
        print(f"\nsummary saved: {filename}")
        return str(filename)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Run the Platonic-hypothesis experiments")
    parser.add_argument("--stage", type=int, choices=[1, 2, 3], help="run one stage only")
    parser.add_argument("--output-dir", default="experiment_logs")
    parser.add_argument("--max-passages", type=int, default=None,
                        help="limit Stage Two passages (quick runs)")
    args = parser.parse_args(argv)

    runner = PlatonicHypothesisRunner(args.output_dir)
    try:
        if args.stage == 1:
            runner.run_stage_one()
        elif args.stage == 2:
            runner.run_stage_two(max_passages=args.max_passages)
        elif args.stage == 3:
            runner.run_stage_three()
        else:
            runner.run_all(max_passages=args.max_passages)
    except Exception:
        traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
