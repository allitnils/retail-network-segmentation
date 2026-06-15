# PCI-DSS v4.0 Control Mapping

Maps each applicable PCI-DSS requirement to the Meraki configuration element that satisfies it.

## Network Segmentation (Req 1)

| Requirement | Description | Implementation |
|-------------|-------------|----------------|
| 1.3.1 | Restrict inbound traffic to the CDE to only that which is necessary | MX firewall: deny all inbound to VLAN 10 except explicit payment processor IPs (see `firewall_rules.json`) |
| 1.3.2 | Restrict outbound traffic from the CDE to only that which is necessary | MX firewall: whitelist outbound from VLAN 10 to acquirer IPs on port 443 only |
| 1.3.4 | No direct connections between the internet and the CDE | VLAN 10 has no default gateway to internet; all internet-bound traffic denied except whitelisted acquirer IPs |
| 1.4.1 | NSCs between trusted and untrusted networks | MX appliance enforces L3 rules at all VLAN boundaries |
| 1.4.2 | Restrict inbound traffic from untrusted networks to trusted networks | Guest VLAN (40) → Corporate VLAN (20): deny; Guest (40) → PCI (10): deny |
| 1.5.1 | Security controls on mobile and employee-owned devices connecting to the network | Corporate VLAN (20) requires 802.1X RADIUS authentication on wired ports |

## Default Security (Req 2)

| Requirement | Description | Implementation |
|-------------|-------------|----------------|
| 2.2.1 | Configuration standards developed for all system components | VLAN templates in `meraki/templates/` define the approved baseline |
| 2.2.7 | All non-console administrative access encrypted | Meraki Dashboard API via HTTPS only; SSH disabled on switches |

## Wireless (Req 4, Req 6)

| Requirement | Description | Implementation |
|-------------|-------------|----------------|
| 4.2.1 | Strong cryptography to protect PAN during transmission | WPA3-Enterprise on SSID serving POS devices; WPA3-Personal on Corporate SSID |
| 6.3.3 | All software components protected from known vulnerabilities | Meraki automatic firmware updates enabled (Management VLAN) |

## Logging and Monitoring (Req 10)

| Requirement | Description | Implementation |
|-------------|-------------|----------------|
| 10.2.1 | Audit logs capture all user access to system components and CDE | MX syslog enabled on all firewall rules touching VLAN 10 (`syslogEnabled: true`) |
| 10.3.1 | Audit logs protected from destruction and modifications | Syslog forwarded to central SIEM (external to Meraki) — not covered by this repo |

## Audit Procedure

Run `audit.py` quarterly (or after any firewall change) to verify live config matches baseline.
Non-compliant findings must be remediated within 30 days (High) or 90 days (Medium).
