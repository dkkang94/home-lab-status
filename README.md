# Home Lab Status

A small, dependency-free status dashboard for a home lab: Proxmox VE hosts,
NAS boxes, a UPS, and the energy they use — on one page, with Wake-on-LAN and
power-off controls and a handy links tab.

It was built for a real two-Proxmox-host + three-NAS home lab and is shared so
you can adapt it to yours. Everything site-specific lives in one
`config.json`; the code itself contains no addresses, MACs, or names.

See the architecture diagram below.

## Features

- **Device status** — every configured device is pinged in parallel; online
  devices show an **On** pill, offline ones **Off — no data** (stale stats are
  never shown for offline devices).
- **Proxmox host + VM stats** — a tiny reporter script on each Proxmox host
  posts CPU, RAM, storage usage, and the VM list (templates excluded, running
  VMs first, VM IPs via QEMU guest agent with ARP fallback) once a minute.
  Click a host name to expand its VMs; filter All / Running / Stopped.
- **NAS stats over SNMP** — CPU load and per-volume usage for
  Synology-style NAS units (standard host-resources MIB + Synology volume MIB).
- **Wake-on-LAN** — magic-packet wake buttons with your own expected boot-time
  labels (e.g. `WOL (~10 min)`).
- **Power off** — two browser confirmations, then either:
  - NAS: SSH with a dedicated key running a single `sudo -n poweroff`
    (passwordless sudo restricted to that one command), or
  - Proxmox host: a one-shot command flag the host's reporter polls and
    consumes before running `shutdown -h now`.
- **UPS panel (NUT)** — model, status, battery, load, estimated current power,
  runtime, input voltage, plus a 24-hour power chart with time-of-use rate
  bands, daily kWh/cost bars, and Today / Week / Month totals. Watts are
  estimated as `load% × nominal_watts` because many UPS units don't report
  real watts over NUT; costs use your configured time-of-use rates.
- **Whole-house comparison (optional)** — if you supply a small JSON file of
  daily whole-house kWh/cost (e.g. exported from your utility's portal), the
  page shows what share of the house's energy the lab used each day.
- **Links tab** — a table of your services with Internal and Tailscale
  addresses side by side, sorted by host group, filterable by host.
- **Server filters** — All / Proxmox / NAS on the Servers tab.
- **Open (local) / Open (Tailscale)** buttons per device when a Tailscale IP
  is configured; the Tailscale address is shown under the LAN address.
- **Boot report** — a host can POST `/boot` when it finishes booting; the
  timestamp shows under that host.
- **Fast page loads** — status is computed in parallel, cached server-side for
  a few seconds, and refreshed by a background thread; the page re-polls every
  15 s. The layout is a desktop-width page that scales down on phones (pinch
  to zoom).

## Architecture

```
                        ┌────────────────────────────────────────────┐
  Browser ──── GET / ──▶│  server.py  (status server, port 8898)     │
           ◀─ /api/status│   · ping devices (parallel)               │
                         │   · SNMP → NAS CPU/volumes                │
                         │   · NUT  → UPS status                     │
                         │   · reads data/stats.json, ups-usage.csv  │
                         │   · WOL magic packets, power-off actions  │
                         └───────▲──────────────────▲────────────────┘
                                 │ POST /stats      │ POST /boot
                                 │ GET /command/<id>│
                    ┌────────────┴───┐      ┌───────┴────────┐
                    │ Proxmox host A │      │ Proxmox host B │   (report-stats.sh
                    │  + its VMs     │      │  + its VMs     │    every minute,
                    └────────────────┘      └────────────────┘    report-boot.sh
  ups-logger.py ── NUT GET VAR ups.load ──▶ data/ups-usage.csv  at boot)
  NAS power-off: server.py ── SSH (dedicated key) ──▶ NAS `sudo -n poweroff`
```

State lives in plain files under `data/` (`stats.json`, `status.json`,
`ups-usage.csv`, one-shot `poweroff-<id>` flags). No database.

## Requirements

- Python 3.9+ (standard library only — nothing to pip install)
- A Linux box/VM to run the server on (any always-on machine on your LAN)
- `ping` and, for NAS stats, `snmpwalk` (net-snmp) on the server machine
- Optional: a NUT server reachable from the status server (for the UPS panel)
- Optional: Proxmox VE hosts with `curl` (for host/VM stats and power-off)
- Optional: SSH access to NAS units (for NAS power-off)
- Optional: Tailscale (only for the Tailscale address column/buttons)

## Install

1. Copy this folder to the machine that will serve the page, e.g.
   `/opt/home-lab-status/`.
2. `cp config.example.json config.json` and edit it (see Configuration).
3. Test run: `python3 server.py`, then open `http://<server-ip>:8898/`.
4. Install the systemd units (adjust `User=` and paths first):

   ```bash
   sudo cp systemd/boot-status.service systemd/ups-logger.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now boot-status ups-logger
   ```

5. Firewall: allow the port **only** from your LAN and/or Tailscale range.
   Example with UFW:

   ```bash
   sudo ufw allow from 192.168.1.0/24 to any port 8898 proto tcp
   sudo ufw allow from 100.64.0.0/10 to any port 8898 proto tcp
   ```

6. On each Proxmox host:
   - Copy `report-stats.sh` to `/usr/local/bin/`, edit `STATUS_URL` and
     `COMMAND_ID`, `chmod +x`, and add a root cron entry:

     ```
     * * * * * /usr/local/bin/report-stats.sh
     ```

   - Optionally install `report-boot.sh` + `systemd/report-boot.service`
     for boot-completion reports.
   - For VM IPs in the list, enable the QEMU guest agent in each VM
     (Proxmox → VM → Options → QEMU Guest Agent) and install
     `qemu-guest-agent` inside the guest. Without it, the reporter falls
     back to ARP-table lookup by MAC.
7. For NAS power-off (optional): create a dedicated SSH key on the status
   server, install the public key on the NAS for a normal user, and allow
   exactly one passwordless sudo command on the NAS:

   ```
   # /etc/sudoers.d/poweroff  (chmod 440)
   nasuser ALL=(root) NOPASSWD: /sbin/poweroff
   ```

   Then set that device's `poweroff` block in `config.json` to
   `{"method": "ssh", "user": "nasuser", "key": "~/.ssh/id_ed25519_nas", "command": "sudo -n poweroff"}`.

### Install checklist

- [ ] `config.json` created from the example; every placeholder replaced
- [ ] Page loads; devices show correct On/Off
- [ ] systemd units enabled; page survives a reboot of the server machine
- [ ] Firewall restricts port 8898 to LAN/Tailscale
- [ ] Reporters installed on Proxmox hosts; VM lists appear
- [ ] UPS panel shows real values (or `ups.host` removed)
- [ ] WOL tested on one device; power-off tested on one device
- [ ] SSH key for NAS power-off is dedicated and sudo is command-restricted

## Configuration reference (`config.json`)

| Key | Meaning |
|---|---|
| `port`, `bind` | Listen port/address (default 8898 / 0.0.0.0) |
| `data_dir` | State directory, relative to the project folder (default `data`) |
| `timezone` | IANA zone for daily/hourly energy buckets |
| `broadcast` | LAN broadcast address for WOL magic packets |
| `snmp_community` | SNMPv2c community for NAS queries |
| `cache_seconds` | How long `/api/status` results are cached (default 5) |
| `ups.host/port/name/nominal_watts` | NUT server and UPS name; watts estimate = load% × nominal |
| `rates.*` | Time-of-use tariff: summer months, peak window, part-peak hours, $/kWh per band, legend text |
| `utility_daily_file` | Optional JSON file (see `utility-daily.example.json`) with `[{date, kwh, cost}]` whole-house daily totals; `null` disables the comparison |
| `lab_start_date` | First date lab energy logging is complete; earlier days show no lab % (avoids partial-day skew). `null` = always show |
| `host_groups` | `[{id, label}]` groups used by the Links filter and host badges |
| `devices[]` | One entry per device (below) |
| `links[]` | `{name, host, internal, tailscale}` rows for the Links tab; sorted by host group then name in the file order you give — keep them grouped |

Device fields: `name`, `type` (`proxmox` | `nas` | `server`), `host_group`
(must match a `host_groups` id), `ip`, `url` (the Open button target),
`tailscale_ip` (optional), `mac` (real MAC enables WOL when `wol: true`),
`wol_time` / `poweroff_time` (button labels), and `poweroff`:
`{"method": "command-file", "command_id": "host-a"}` for Proxmox hosts
(their reporter polls `/command/host-a`) or
`{"method": "ssh", "user": ..., "key": ..., "command": ...}` for NAS units.

## How the reporter works

`report-stats.sh` runs on a Proxmox host every minute. It collects host CPU
(`top`), memory (`free`), active storage pools (`pvesm status`), and VMs
(`qm list`, templates skipped; running-VM IPs from the QEMU guest agent,
falling back to the ARP table). It POSTs one JSON object to `/stats`; the
server stores it keyed by hostname and matches it to a device by IP. After
posting, the script polls `/command/<COMMAND_ID>`: if the server has a
pending power-off flag for that id, it answers `poweroff` exactly once and
the script runs `shutdown -h now`. `report-boot.sh` POSTs `/boot` at boot
(with retries) so the page can show when the host came up.

## Security notes — read this

- **There is no authentication.** Anyone who can reach the page can see your
  topology and press WOL / Power Off. Run it **only** on a trusted LAN
  and/or Tailscale network, and firewall the port accordingly. Never expose
  it to the internet. If you need remote access, use Tailscale or a VPN —
  not a port forward.
- Power-off requires the literal body `confirm` (the page asks twice), but
  that is a guard against accidents, not against attackers. Network
  reachability is the real control.
- The NAS SSH key should be dedicated to this purpose, and the NAS sudoers
  entry must allow only the poweroff command, as shown above.
- SNMPv2c community strings are cleartext; use a read-only community and
  restrict SNMP on the NAS to the status server's address if your NAS
  supports it.
- NUT access is read-only here (`LIST VAR` / `GET VAR`), but restrict the
  NUT port to the status server as well.
- `data/` contains your device inventory and usage history — treat the
  folder as private; don't commit a filled-in `config.json` or `data/` to a
  public repo. (This package ships only placeholders.)

## Customization

- **Devices/links**: edit `config.json` only — the page builds its tables,
  filters, Tailscale buttons, and WOL labels from the API payload.
- **Rates**: set your utility's time-of-use tariff in `rates`; the chart
  bands assume peak 16–21 / part-peak 15–16 & 21–24 — adjust the band logic
  in `page.html` (`drawChart`) if your tariff windows differ.
- **Look**: all styling is in the `<style>` block of `page.html`; the page
  uses a fixed 1200px viewport so phones get a scaled desktop layout.
- **NAS brand**: `nas_stats()` uses the Synology volume MIB; for other
  vendors, replace the volume walk with your vendor's OIDs.
- **Whole-house data**: export daily totals from your utility (many offer a
  "Green Button" CSV download), aggregate to `[{date, kwh, cost}]`, save as
  e.g. `utility-daily.json`, and point `utility_daily_file` at it. Keep only
  the aggregates — utility exports often contain account identifiers.

## Troubleshooting

- **Page slow to first paint** — the server caches status and refreshes in
  the background; if it's still slow, check for a device whose ping/SNMP
  times out (offline NAS units are skipped for SNMP automatically).
- **VM list empty for a host** — is the cron running? `curl` the reporter
  manually on the host and check `/stats` returns `ok`. The device `ip` in
  config must match the source IP the reporter posts.
- **VM IPs blank** — enable QEMU guest agent (see Install step 6); ARP
  fallback needs the VM to have talked to the host recently.
- **UPS panel "Query failed"** — check NUT is reachable:
  `upsc <name>@<host>` from the status server.
- **WOL doesn't wake** — verify the MAC, that WOL is enabled in the target's
  BIOS/NIC settings, and that `broadcast` matches your LAN. WOL generally
  doesn't cross subnets.
- **NAS power-off does nothing** — test the exact SSH command from the
  status server as the service user; check the sudoers file permissions
  (440) and that `sudo -n poweroff` works without a password prompt.
- **Proxmox power-off does nothing** — the host's reporter must be running
  with the same `COMMAND_ID` as config; the flag is consumed on first poll.
- **Energy numbers look low** — watts are an estimate from load%; set
  `nominal_watts` to your UPS's watt rating. The first partial day is
  skewed; set `lab_start_date` to the first full day.

## Files

| File | Purpose |
|---|---|
| `server.py` | Status server (page + API + WOL/power-off) |
| `page.html` | The dashboard page |
| `ups-logger.py` | Minute-by-minute UPS load logger → `data/ups-usage.csv` |
| `report-stats.sh` | Proxmox host reporter (stats + power-off poll) |
| `report-boot.sh` | Boot-completion reporter |
| `config.example.json` | Configuration template — copy to `config.json` |
| `utility-daily.example.json` | Format example for whole-house daily totals |
| `systemd/*.service` | Units for the server, logger, and boot reporter |

## License

MIT — see `LICENSE`. Use it, fork it, adapt it to your lab.
