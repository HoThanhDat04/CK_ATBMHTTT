import argparse
import json
from pathlib import Path
import sys

from run_cases import ROOT, run


def main():
    parser = argparse.ArgumentParser(description="Gate one HTTPS configuration scenario.")
    parser.add_argument("--case", help="Scenario ID for a demo; default: all live checks")
    parser.add_argument("--ca", type=Path, help="Public lab CA for live scenarios")
    args = parser.parse_args()

    cases = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    selected = [
        case for case in cases
        if (case["id"] == args.case if args.case else case["mode"] == "live")
    ]
    if not selected:
        parser.error(f"Unknown case: {args.case}")
    if any(case["mode"] == "live" for case in selected) and args.ca is None:
        parser.error("--ca is required for live checks")

    results = run(selected, args.ca)
    statuses = {result["status"] for result in results}
    if "ERROR" in statuses:
        decision, exit_code = "ERROR", 2
    elif "FAIL" in statuses:
        decision, exit_code = "BLOCK", 1
    else:
        decision, exit_code = "ALLOW", 0

    output = {"decision": decision}
    if args.case:
        output["case"] = results[0]
    else:
        output["cases"] = results
    print(json.dumps(output, ensure_ascii=False))
    return exit_code

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())

