#!/usr/bin/env python3
"""
audit.py — compare live Meraki config against the baseline templates and report drift.

Usage:
    python audit.py --org-id <ORG_ID> --output-dir reports/
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.meraki.com/api/v1"
TEMPLATES_DIR = Path(__file__).parent.parent / "templates"

REQUIRED_VLAN_IDS = {10, 20, 30, 40, 50}

# Firewall rules that must exist (src/dest pattern matching)
REQUIRED_FW_PATTERNS = [
    {"comment_contains": "PCI", "policy": "deny"},
    {"comment_contains": "Guest → Corporate", "policy": "deny"},
    {"comment_contains": "Guest → PCI", "policy": "deny"},
    {"comment_contains": "IoT → PCI", "policy": "deny"},
]


def headers() -> dict:
    return {"X-Cisco-Meraki-API-Key": os.environ["MERAKI_API_KEY"]}


def get(path: str) -> list | dict:
    r = requests.get(f"{BASE_URL}{path}", headers=headers(), timeout=30)
    r.raise_for_status()
    return r.json()


def audit_network(network: dict) -> dict:
    nid = network["id"]
    name = network["name"]
    findings = []

    # Check VLANs
    try:
        vlans = get(f"/networks/{nid}/appliance/vlans")
        present_ids = {v["id"] for v in vlans}
        missing = REQUIRED_VLAN_IDS - present_ids
        if missing:
            findings.append({"severity": "HIGH", "control": "VLAN segmentation",
                              "detail": f"Missing VLANs: {sorted(missing)}"})
    except Exception as e:
        findings.append({"severity": "ERROR", "control": "VLAN query", "detail": str(e)})

    # Check firewall rules
    try:
        fw = get(f"/networks/{nid}/appliance/firewall/l3FirewallRules")
        rules = fw.get("rules", [])
        for pattern in REQUIRED_FW_PATTERNS:
            matched = any(
                pattern["comment_contains"].lower() in r.get("comment", "").lower()
                and r.get("policy") == pattern["policy"]
                for r in rules
            )
            if not matched:
                findings.append({
                    "severity": "HIGH",
                    "control": "Firewall rule",
                    "detail": f"Missing rule matching: {pattern}",
                })
    except Exception as e:
        findings.append({"severity": "ERROR", "control": "Firewall query", "detail": str(e)})

    return {
        "network_id": nid,
        "network_name": name,
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "findings_count": len(findings),
        "findings": findings,
        "compliant": len(findings) == 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit Meraki networks against baseline")
    parser.add_argument("--org-id", default=os.environ.get("MERAKI_ORG_ID"), required=False)
    parser.add_argument("--output-dir", default="reports")
    parser.add_argument("--network-filter", help="Only audit networks whose name contains this string")
    args = parser.parse_args()

    if not args.org_id:
        sys.exit("Provide --org-id or set MERAKI_ORG_ID")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    networks = get(f"/organizations/{args.org_id}/networks")
    if args.network_filter:
        networks = [n for n in networks if args.network_filter.lower() in n["name"].lower()]

    print(f"Auditing {len(networks)} networks...")
    summary = []

    for net in networks:
        print(f"  {net['name']}...", end=" ", flush=True)
        result = audit_network(net)
        status = "COMPLIANT" if result["compliant"] else f"{result['findings_count']} FINDING(S)"
        print(status)

        out_file = output_dir / f"{net['id']}.json"
        out_file.write_text(json.dumps(result, indent=2))
        summary.append({
            "network": net["name"],
            "compliant": result["compliant"],
            "findings": result["findings_count"],
        })

    summary_file = output_dir / "summary.json"
    summary_file.write_text(json.dumps(summary, indent=2))

    non_compliant = [s for s in summary if not s["compliant"]]
    print(f"\nSummary: {len(summary) - len(non_compliant)}/{len(summary)} compliant")
    if non_compliant:
        print("Non-compliant:")
        for n in non_compliant:
            print(f"  {n['network']}: {n['findings']} finding(s)")
        sys.exit(1)


if __name__ == "__main__":
    main()
