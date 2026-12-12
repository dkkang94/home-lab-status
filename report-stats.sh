#!/bin/bash
# report-stats.sh — run on each Proxmox VE host (e.g. from cron every minute).
# Posts host CPU/RAM, storage usage, and VM list (templates excluded, VM IPs
# via QEMU guest agent with ARP fallback) to the status server.
# Also polls for a pending power-off command for this host.
#
# Edit these two values:
STATUS_URL="http://192.168.1.40:8898"   # status server base URL
COMMAND_ID="host-a"                     # must match poweroff.command_id in config.json

ip=$(ip route get "${STATUS_URL#*://}" | sed -n 's/.* src \([0-9.]*\).*/\1/p' 2>/dev/null)
[ -z "$ip" ] && ip=$(hostname -I | awk '{print $1}')
cpu=$(top -bn1 | awk '/Cpu\(s\)/{printf "%d", 100-$8}')
read mt mu <<< $(free -m | awk '/Mem:/{print $2, $3}')
storages=$(pvesm status 2>/dev/null | awk 'NR>1 && $3=="active"{printf "%s{\"name\":\"%s\",\"pct\":%d,\"used_gb\":%d,\"total_gb\":%d}", (n++?",":""), $1, $5*100/$4, $5/1048576, $4/1048576}')
vms=$(qm list 2>/dev/null | awk 'NR>1{print $1, $2, $3}' | while read id name st; do grep -q '^template: 1' /etc/pve/qemu-server/$id.conf 2>/dev/null && continue; vip=""; if [ "$st" = running ]; then vip=$(qm guest cmd $id network-get-interfaces 2>/dev/null | grep -oE '"ip-address": "[0-9.]+"' | grep -vE '127\.|169\.254\.' | head -1 | grep -oE '[0-9.]+'); if [ -z "$vip" ]; then mac=$(grep -oE '([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}' /etc/pve/qemu-server/$id.conf | head -1 | tr A-F a-f); vip=$(ip -4 neigh show | awk -v m="$mac" 'tolower($5)==m{print $1; exit}'); fi; fi; printf '%s{"id":%s,"name":"%s","status":"%s","ip":"%s"}' "${sep:-}" "$id" "$name" "$st" "$vip"; sep=,; done)
curl -s -m 5 -X POST -H 'Content-Type: application/json' \
 -d "{\"host\":\"$(hostname)\",\"ip\":\"$ip\",\"cpu\":$cpu,\"mem_pct\":$((100*mu/mt)),\"mem_used_gb\":$((mu/1024)),\"mem_total_gb\":$((mt/1024)),\"storages\":[$storages],\"vms\":[$vms]}" \
 "$STATUS_URL/stats" >/dev/null
# Power-off command poll: the status server answers "poweroff" once.
curl -s -m 5 "$STATUS_URL/command/$COMMAND_ID" | grep -q poweroff && shutdown -h now
