#!/bin/bash
# report-boot.sh — run once at boot on a Proxmox host (systemd oneshot).
# Tells the status server this host finished booting. Retries because the
# network may not be up yet when the unit starts.
#
# Edit these two values:
STATUS_URL="http://192.168.1.40:8898"   # status server base URL
DEVICE_NAME="Proxmox Host A"            # must match the device name in config.json

ip=$(hostname -I | awk '{print $1}')
payload="{\"host\":\"$DEVICE_NAME\",\"hostname\":\"$(hostname)\",\"ip\":\"$ip\"}"
for i in $(seq 1 30); do
  curl -s -m 5 -X POST -H 'Content-Type: application/json' -d "$payload" "$STATUS_URL/boot" >/dev/null && exit 0
  sleep 10
done
exit 1
