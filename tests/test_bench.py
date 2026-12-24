"""RED: pii-bench-zh evaluator contract.

Loads cached dataset JSONL from build/pii-bench-zh/*.jsonl (each line:
{"text": ..., "entities": [{"start": int, "end": int, "label": str}]}),
scores the compiled rules with the simulator and reports found / agreed.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from glyphc.bench import evaluate_bench, load_bench  # type: ignore[import-not-found]  # noqa: E402
from glyphc.rules_p0 import PATTERNS  # type: ignore[import-not-found]  # noqa: E402

CACHE = ROOT / "build" / "pii-bench-zh"


def main() -> int:
    rows = load_bench(CACHE)
    if not rows:
        print(f"FAIL: no cached rows under {CACHE}")
        return 1
    stats = evaluate_bench(rows, PATTERNS)
    for cat, (found, agreed, n) in sorted(stats.items()):
        print(f"{cat:14s} found={found:6.1%} agreed={agreed:6.1%} n={n}")
    gates = {"__all__": (0.90, 0.97), "address": (0.95, 0.99), "person": (0.30, 0.99)}
    failed = 0
    for cat, (min_found, min_agreed) in gates.items():
        found, agreed, _ = stats.get(cat, (0.0, 0.0, 0))
        if found < min_found or agreed < min_agreed:
            failed += 1
            print(f"GATE FAIL {cat}: found={found:.1%} (min {min_found:.0%}) agreed={agreed:.1%} (min {min_agreed:.0%})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
