#!/usr/bin/env python3
"""
bulk_deploy.py — provision multiple stores from a CSV inventory.

CSV format:
    store_id,network_name,state
    042,Store 042 - Chadstone,VIC
    017,Store 017 - Pitt Street,NSW

Usage:
    python bulk_deploy.py --inventory stores.csv [--dry-run] [--filter-state VIC]
"""

import argparse
import csv
import sys
import time
from pathlib import Path

from deploy_store import find_or_create_network, apply_vlans, apply_firewall, apply_ssids
import os
from dotenv import load_dotenv

load_dotenv()


def main() -> None:
    parser = argparse.ArgumentParser(description="Bulk-deploy store network segments from CSV")
    parser.add_argument("--inventory", required=True, help="Path to stores CSV file")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--filter-state", help="Only deploy stores in this state (e.g. VIC)")
    args = parser.parse_args()

    org_id = os.environ.get("MERAKI_ORG_ID")
    if not org_id:
        sys.exit("MERAKI_ORG_ID not set")

    inventory = list(csv.DictReader(Path(args.inventory).open()))
    if args.filter_state:
        inventory = [r for r in inventory if r.get("state", "").upper() == args.filter_state.upper()]

    print(f"Deploying {len(inventory)} stores (dry-run={args.dry_run})")

    results = {"ok": [], "failed": []}

    for row in inventory:
        store_id = row["store_id"]
        name = row["network_name"]
        print(f"\n--- {name} ---")
        try:
            network_id = find_or_create_network(org_id, name, args.dry_run)
            apply_vlans(network_id, store_id, args.dry_run)
            apply_firewall(network_id, args.dry_run)
            apply_ssids(network_id, args.dry_run)
            results["ok"].append(name)
        except Exception as e:
            print(f"  ERROR: {e}")
            results["failed"].append({"name": name, "error": str(e)})

        time.sleep(1)  # brief pause between stores

    print(f"\n{'='*60}")
    print(f"Complete: {len(results['ok'])} ok, {len(results['failed'])} failed")
    if results["failed"]:
        print("Failures:")
        for f in results["failed"]:
            print(f"  {f['name']}: {f['error']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
