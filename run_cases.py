import argparse
import collections
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urljoin, urlsplit

from verify_lab import main as verify_lab


ROOT = Path(__file__).resolve().parent


def redirect_passes(data):
    return data["status"] in {301, 302, 307, 308} and data.get("location") == data["expected_location"]


def hsts_passes(data):
    values = [
        value.strip().partition("=")[2].strip()
        for value in (data["sts"] or "").split(";")
        if value.strip().partition("=")[0].strip().lower() == "max-age"
    ]
    return (
        len(values) == 1
        and re.fullmatch(r"[0-9]{1,18}", values[0]) is not None
        and int(values[0]) >= 31536000
    )


def mixed_content_passes(data):
    return all(
        urlsplit(urljoin(data["page_url"], resource["url"])).scheme == "https"
        for resource in data["resources"]
    )


def tls_passes(data):
    return data["min_version"] in {"1.2", "1.3"}


CHECKS = {
    "redirect": redirect_passes,
    "hsts": hsts_passes,
    "mixed_content": mixed_content_passes,
    "tls": tls_passes,
}


def live_inputs(ca_path):
    evidence = verify_lab(ca_path)
    config = subprocess.run(
        ["docker", "compose", "exec", "-T", "proxy", "caddy", "adapt",
         "--config", "/etc/caddy/Caddyfile"],
        cwd=ROOT, capture_output=True, text=True, check=True, timeout=20,
    )
    servers = json.loads(config.stdout)["apps"]["http"]["servers"]
    minimum = [
        policy["protocol_min"]
        for server in servers.values()
        for policy in server.get("tls_connection_policies", [])
        if "localhost" in policy.get("match", {}).get("sni", [])
    ]
    if len(minimum) != 1:
        raise ValueError("Expected one TLS policy matching localhost")
    return {
        "redirect": {**evidence["R01"], "expected_location": "https://localhost:18443/WebGoat?dt032=redirect"},
        "hsts": {"sts": evidence["H01"]["hsts"], "path": evidence["H01"]["path"]},
        "mixed_content": {
            "page_url": "https://localhost:18443/dt032/clean",
            "resources": [{"type": "image", "url": url} for url in evidence["M01"]["image_urls"]],
        },
        "tls": {"min_version": minimum[0].removeprefix("tls"), **evidence["T01"]},
    }


def run(cases, ca_path):
    live = {}
    lab_error = None
    if any(case["mode"] == "live" for case in cases):
        try:
            live = live_inputs(ca_path)
        except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
            lab_error = str(exc)
    rows = []
    for case in cases:
        group = case["group"]
        evidence = case["input"] if case["mode"] == "fixture" else live.get(group)
        if evidence is None:
            status, reason = "ERROR", lab_error
        else:
            status = "PASS" if CHECKS[group](evidence) else "FAIL"
            reason = ("Dat: " if status == "PASS" else "Vi pham: ") + case["rule"]
        rows.append({
            "id": case["id"], "group": group, "split": case["split"], "mode": case["mode"],
            "expected": case["expected"], "status": status, "reason": reason, "evidence": evidence,
        })
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["all", "development", "evaluation"], default="all")
    parser.add_argument("--ca", type=Path, help="public CA certificate exported from the Caddy lab")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    cases = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    selected = [case for case in cases if args.split in {"all", case["split"]}]
    if args.ca is None and any(case["mode"] == "live" for case in selected):
        parser.error("--ca is required for live cases")

    rows = run(selected, args.ca)
    counts = collections.Counter(row["status"] for row in rows)
    mismatches = [row["id"] for row in rows if row["expected"] != row["status"]]
    result = {"split": args.split, "counts": dict(counts), "mismatches": mismatches, "cases": rows}
    if args.out:
        args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("split", "counts", "mismatches")}))
    return bool(mismatches)


if __name__ == "__main__":
    raise SystemExit(main())
