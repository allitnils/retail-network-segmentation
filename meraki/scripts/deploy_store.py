#!/usr/bin/env python3
"""
deploy_store.py — provision a complete store network from VLAN and firewall templates.

Usage:
    python deploy_store.py --store-id 042 --network-name "Store 042 - Chadstone" [--dry-run]
"""

import argparse
import json
import os
import sys
import re
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.meraki.com/api/v1"
TEMPLATES_DIR = Path(__file__).parent.parent / "templates"


def meraki_headers() -> dict:
    api_key = os.environ["MERAKI_API_KEY"]
    return {"X-Cisco-Meraki-API-Key": api_key, "Content-Type": "application/json"}


def get(path: str) -> dict | list:
    r = requests.get(f"{BASE_URL}{path}", headers=meraki_headers(), timeout=30)
    r.raise_for_status()
    return r.json()


def put(path: str, payload: dict, dry_run: bool) -> dict | None:
    if dry_run:
        print(f"  [DRY-RUN] PUT {path}")
        print(f"  Payload: {json.dumps(payload, indent=2)}")
        return None
    r = requests.put(f"{BASE_URL}{path}", headers=meraki_headers(), json=payload, timeout=30)
    r.raise_for_status()
    time.sleep(0.5)  # Meraki rate limit: 10 req/s
    return r.json()


def post(path: str, payload: dict, dry_run: bool) -> dict | None:
    if dry_run:
        print(f"  [DRY-RUN] POST {path}")
        print(f"  Payload: {json.dumps(payload, indent=2)}")
        return None
    r = requests.post(f"{BASE_URL}{path}", headers=meraki_headers(), json=payload, timeout=30)
    r.raise_for_status()
    time.sleep(0.5)
    return r.json()


def load_template(filename: str, store_id: str) -> list | dict:
    raw = (TEMPLATES_DIR / filename).read_text()
    # Replace {{store_id}} placeholder with zero-padded store number
    expanded = raw.replace("{{store_id}}", store_id.zfill(3))
    return json.loads(expanded)


def find_or_create_network(org_id: str, network_name: str, dry_run: bool) -> str:
    networks = get(f"/organizations/{org_id}/networks")
    for net in networks:
        if net["name"] == network_name:
            print(f"  Network exists: {net['id']}")
            return net["id"]

    print(f"  Creating network: {network_name}")
    result = post(f"/organizations/{org_id}/networks", {
        "name": network_name,
        "productTypes": ["appliance", "switch", "wireless"],
        "timeZone": "Australia/Melbourne",
        "tags": ["retail", "auto-provisioned"],
    }, dry_run)
    return result["id"] if result else "dry-run-network-id"


def apply_vlans(network_id: str, store_id: str, dry_run: bool) -> None:
    vlans = load_template("vlans.json", store_id)
    for vlan in vlans:
        vlan_id = vlan.pop("_comment", None) and vlan.get("id")
        vlan.pop("_comment", None)
        vlan_id = vlan["id"]
        print(f"  Configuring VLAN {vlan_id} ({vlan['name']})...")
        put(f"/networks/{network_id}/appliance/vlans/{vlan_id}", vlan, dry_run)


def apply_firewall(network_id: str, dry_run: bool) -> None:
    rules = load_template("firewall_rules.json", "000")  # store_id not needed for L3 rules
    print(f"  Applying {len(rules['rules'])} firewall rules...")
    put(f"/networks/{network_id}/appliance/firewall/l3FirewallRules", rules, dry_run)


def apply_ssids(network_id: str, dry_run: bool) -> None:
    ssid_config = load_template("ssids.json", "000") if (TEMPLATES_DIR / "ssids.json").exists() else []
    for ssid in ssid_config:
        num = ssid.pop("number")
        print(f"  Configuring SSID {num} ({ssid.get('name', '')})...")
        put(f"/networks/{network_id}/wireless/ssids/{num}", ssid, dry_run)


def main() -> None:
    parser = argparse.ArgumentParser(description="Deploy a complete store network segment")
    parser.add_argument("--store-id", required=True, help="Store number, e.g. 042")
    parser.add_argument("--network-name", required=True, help="Meraki network name")
    parser.add_argument("--dry-run", action="store_true", help="Show planned changes, apply nothing")
    args = parser.parse_args()

    org_id = os.environ.get("MERAKI_ORG_ID")
    if not org_id:
        sys.exit("MERAKI_ORG_ID not set in environment")

    print(f"\n{'='*60}")
    print(f"Store deployment: {args.network_name} (ID: {args.store_id})")
    print(f"Dry-run: {args.dry_run}")
    print(f"{'='*60}\n")

    network_id = find_or_create_network(org_id, args.network_name, args.dry_run)
    apply_vlans(network_id, args.store_id, args.dry_run)
    apply_firewall(network_id, args.dry_run)
    apply_ssids(network_id, args.dry_run)

    print(f"\nDone. Network: {network_id}")
    if args.dry_run:
        print("Re-run without --dry-run to apply.")


if __name__ == "__main__":
    main()
