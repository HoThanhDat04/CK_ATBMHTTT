import argparse
import collections
import json
from pathlib import Path
import statistics
import time
import urllib.request

from run_cases import ROOT, run


def baseline_snapshot(ca_path):
    import ssl

    context = ssl.create_default_context(cafile=ca_path)
    with urllib.request.urlopen(
        "https://localhost:18443/WebGoat/login", context=context, timeout=10
    ) as response:
        return {"https_status": response.status, "certificate_validated": True}


def baseline(cases, snapshot):
    status = "PASS" if snapshot["certificate_validated"] and snapshot["https_status"] == 200 else "FAIL"
    return [{"id": case["id"], "group": case["group"], "status": status,
             "expected": case["expected"]} for case in cases]


def summarize(rows):
    return {
        "violations_detected": sum(r["expected"] == "FAIL" and r["status"] == "FAIL" for r in rows),
        "violations_missed": sum(r["expected"] == "FAIL" and r["status"] == "PASS" for r in rows),
        "false_blocks": sum(r["expected"] == "PASS" and r["status"] == "FAIL" for r in rows),
        "errors": sum(r["status"] == "ERROR" for r in rows),
    }


def main():
    parser = argparse.ArgumentParser(description="Repeat the same offline fixture comparison three times.")
    parser.add_argument("--ca", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    all_cases = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    cases = [case for case in all_cases if case["split"] == "evaluation"]
    if len(cases) != 12 or any(case["mode"] != "fixture" for case in cases):
        raise ValueError("Expected the 12 locked evaluation fixtures")

    snapshot = baseline_snapshot(args.ca)
    methods = {
        "baseline": lambda: baseline(cases, snapshot),
        "full_suite": lambda: run(cases, None),
    }
    trials = []
    for trial in range(1, 4):
        order = list(methods) if trial % 2 else list(reversed(methods))
        for method in order:
            started = time.perf_counter_ns()
            rows = methods[method]()
            elapsed_ms = (time.perf_counter_ns() - started) / 1_000_000
            trials.append({"run": trial, "method": method, "evaluator_ms": elapsed_ms,
                           "metrics": summarize(rows), "cases": rows})

    times = collections.defaultdict(list)
    for trial in trials:
        times[trial["method"]].append(trial["evaluator_ms"])
    timing_summary = {key: {"median_ms": statistics.median(values),
                            "min_ms": min(values), "max_ms": max(values)}
                      for key, values in times.items()}
    result = {
        "evaluation_cases": len(cases),
        "labeled_violations": sum(case["expected"] == "FAIL" for case in cases),
        "baseline_live_snapshot": snapshot,
        "baseline_assumption": "Every offline fixture shares the verified HTTPS endpoint snapshot; only the selected control observation varies.",
        "timing_scope": "In-process evaluator on loaded fixtures; excludes TLS snapshot, process launch and hosted CI.",
        "timing_summary": timing_summary,
        "trials": trials,
    }
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"timing_summary": timing_summary, "metrics": {
        method: next(trial["metrics"] for trial in trials if trial["method"] == method)
        for method in methods
    }}))


if __name__ == "__main__":
    main()
