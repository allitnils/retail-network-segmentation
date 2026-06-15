# Retail Network Segmentation Model

Production-ready network segmentation framework for multi-site retail environments using Cisco Meraki. Implements PCI-DSS zone isolation, guest Wi-Fi separation, store-to-DC VLAN design, and automated per-store template deployment.

## Architecture

```
Internet
    │
[MX Firewall / SD-WAN]
    │
    ├── VLAN 10 — POS / PCI (isolated, encrypted)
    ├── VLAN 20 — Corporate (staff devices, RADIUS auth)
    ├── VLAN 30 — IoT (cameras, printers, scanners)
    ├── VLAN 40 — Guest Wi-Fi (captive portal, internet-only)
    └── VLAN 50 — Management (network devices only)
```

Each VLAN enforces L3 ACLs. PCI zone (VLAN 10) has outbound-only rules to payment processor IPs; all other inter-VLAN traffic is denied.

## Features

- **Per-store deployment** via Meraki Dashboard API — single command provisions a complete store
- **Bulk rollout** across a fleet with CSV-driven store inventory
- **PCI-DSS compliance mapping** — each control mapped to a Meraki config element
- **Automated audit** — compares live config against baseline, reports drift
- **VLAN templates** as code — version-controlled, peer-reviewable

## Quick Start

```bash
pip install -r requirements.txt
cp .env.example .env  # add your Meraki API key and org ID
python scripts/deploy_store.py --store-id <STORE_ID> --network-name "Store 042 - Chadstone"
```

## Bulk Deployment

```bash
python scripts/bulk_deploy.py --inventory stores.csv --dry-run
python scripts/bulk_deploy.py --inventory stores.csv
```

## Compliance Audit

```bash
python scripts/audit.py --org-id <ORG_ID> --output-dir reports/
```

Generates per-network JSON drift reports and a consolidated CSV summary.

## Repository Layout

```
meraki/
  templates/     VLAN, firewall, and SSID JSON templates
  scripts/       Deployment and audit scripts
compliance/      PCI-DSS control mapping
architecture/    Reference diagrams and topology docs
docs/            Runbooks and operational procedures
```

## Requirements

- Python 3.11+
- Cisco Meraki organisation with Dashboard API enabled
- API key with full read/write org access

## PCI-DSS Coverage

| Requirement | Control | Implementation |
|-------------|---------|----------------|
| 1.3.1 | Inbound traffic restriction | MX L3 firewall — deny all inbound to VLAN 10 except allowed payment processor IPs |
| 1.3.2 | Outbound traffic restriction | MX L3 firewall — whitelist to acquirer IPs only |
| 1.3.4 | No direct connectivity between internet and CDE | VLAN 10 has no default gateway to internet |
| 2.2.1 | Single primary function per server | IoT VLAN (30) isolated from POS VLAN (10) |
| 6.4 | Network segmentation | Dedicated PCI VLAN, verified by quarterly audit script |

## License

MIT
