#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 && $# == 1 ]] || { echo 'Usage: sudo pyraclaw-setup 192.168.1.0/24'; exit 2; }
python3 - "$1" <<'PY'
import ipaddress, sys
n = ipaddress.IPv4Network(sys.argv[1])
if not any(n.subnet_of(ipaddress.IPv4Network(b)) for b in
           ('10.0.0.0/8', '192.168.0.0/16', '172.16.0.0/12')):
    sys.exit("Select your trusted private IPv4 subnet")
PY
bash /opt/pyraclaw-source/hub/install.sh --allow-from "$1"
systemctl is-active pyra-hub mosquitto
systemctl is-active --quiet pyra-hub
systemctl is-active --quiet mosquitto
