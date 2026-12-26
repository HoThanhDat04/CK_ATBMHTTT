import json
from pathlib import Path
import sys

from run_cases import CHECKS, ROOT, run
from compare_cases import summarize


def main(destination):
    data = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    cases = [case for case in data if case["split"] == "evaluation"]
    reference = run(cases, None)
    results = []
    for group in CHECKS:
        checker = CHECKS[group]
        try:
            # A skipped control has no veto. This simulates a gate missing that control.
            CHECKS[group] = lambda _: True
            rows = run(cases, None)
        finally:
            CHECKS[group] = checker
        results.append({
            "disabled": group,
            **summarize(rows),
            "newly_missed": [
                row["id"] for before, row in zip(reference, rows)
                if before["status"] == "FAIL" and row["status"] == "PASS"
            ],
        })
    payload = {"evaluation_cases": len(cases), "reference": summarize(reference), "ablations": results}
    serialized = json.dumps(payload, indent=2) + "\n"
    destination.write_text(serialized, encoding="utf-8")
    print(serialized, end="")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -B ablation.py output.json")
    main(Path(sys.argv[1]))
