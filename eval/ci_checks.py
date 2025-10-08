from __future__ import annotations
import json
import sys

# Simple CI gate that reads (optional) metrics and enforces thresholds
THRESHOLDS = {
    "faithfulness": 0.7,
    "context_precision": 0.5,
    "context_recall": 0.5,
}


def main():
    # In a real setup load from eval artifacts; here we call the stub
    from eval.ragas_trulens_eval import run_ragas_like
    metrics = run_ragas_like([], [])
    fails = {k: v for k, v in THRESHOLDS.items() if metrics.get(k, 0.0) < v}
    if fails:
        print("Eval gate failed:", json.dumps({"metrics": metrics, "thresholds": THRESHOLDS, "fails": fails}))
        sys.exit(2)
    print("Eval gate passed:", json.dumps(metrics))


if __name__ == "__main__":
    main()
