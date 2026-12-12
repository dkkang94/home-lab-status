# Home Lab Status

A small, dependency-free status dashboard for a home lab: Proxmox VE hosts,
NAS boxes, a UPS, and the energy they use — on one page, with Wake-on-LAN and
power-off controls and a handy links tab.

It was built for a real two-Proxmox-host + three-NAS home lab and is shared so
you can adapt it to yours. Everything site-specific lives in one
`config.json`; the code itself contains no addresses, MACs, or names.

See the architecture diagram below.

![Home Lab Status dashboard](docs/screenshot.png)

*Demo screenshot — all names and addresses are fictional.*

![Links tab](docs/screenshot-links.png)

*The Links tab — Internal and Tailscale addresses side by side (fictional data).*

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

## Setup sequence

Build the page up in this order. Only Step 1 is required; every later step
is optional and independent — skip a step and the related panel, button, or
column simply stays off. `config.example.json` is ordered to match these
steps, and each step below names the exact config keys it uses, how to
verify it, and what happens if you skip it.

### Feature toggles (`features`)

Every optional subsystem has an ON/OFF switch in the top-level `features`
object. Set one to `false` and the server skips that subsystem entirely
(no queries, endpoints return 404) while the page hides its panel, tab, or
buttons. Missing keys default to `true`, so older configs keep working.
The current flags are reported in `/api/status` as `features`.

| Flag | Step | `false` means |
|---|---|---|
| `proxmox_reporter` | 2 | No host/VM stats or VM lists; `/stats` and Proxmox power-off disabled |
| `nas_snmp` | 3 | No SNMP queries; NAS rows show On/Off only |
| `nas_poweroff` | 3 | NAS power-off endpoint and button disabled (WOL unaffected) |
| `ups` | 4 | No NUT queries; UPS panel, charts, and energy totals hidden |
| `cost_estimate` | 5 | kWh still shown; all dollar figures and rate legend omitted |
| `utility_import` | 6 | Whole-house file ignored; House–Lab table hidden |
| `links_tab` | 7 | Links tab hidden; no links sent to the page |
| `tailscale_buttons` | 8 | TS address lines, Open (Tailscale) buttons, and the Links Tailscale column hidden |

### Step 1 — Core status page (Required)

- **Configure:** `bind`, `port`, `data_dir`, `cache_seconds`, `timezone`,
  `broadcast`, and `devices[]` (one entry per device: `name`, `type`
  (`proxmox` | `nas` | `server`), `host_group`, `ip`, `url`). Add `mac` +
  `wol: true` for Wake-on-LAN buttons (`wol_time` / `poweroff_time` are
  just button labels with your expected boot/shutdown times).
- **Verify:** `python3 server.py`, open `http://<server-ip>:8898/` — every
  device shows On/Off correctly; unplug or ping-fail one device and watch
  it flip to Off. Test WOL on one device.
- **If skipped:** this is the page itself — there is nothing to skip.

### Step 2 — Proxmox hosts + reporter (Optional)

**Feature flag:** `features.proxmox_reporter` (set `false` to disable).

Works with **any number of Proxmox hosts** — two, five, or one. Add one
`host_groups` entry and one `devices[]` entry per host, then install
`report-stats.sh` on each host (Install step 6) with `COMMAND_ID` equal to
that device's `poweroff.command_id`.

- **Configure:** `host_groups[]` (`{id, label}`), per-host device fields
  `poweroff: {"method": "command-file", "command_id": "<id>"}`.
- **Verify:** within a minute the host row shows CPU/RAM/storage bars and
  "N VMs, M running"; clicking the host name expands the VM list. The
  Servers-tab filter (All / Proxmox / NAS) and the Links host filter pick
  up new hosts automatically.
- **If skipped:** Proxmox devices still show On/Off and WOL, but no VM
  lists, no host stats, and no Proxmox power-off button action.

### Step 3 — NAS monitoring + power-off (Optional)

**Feature flags:** `features.nas_snmp` (monitoring) and `features.nas_poweroff` (power-off button/endpoint).

- **Configure:** `snmp_community` (read-only SNMPv2c community; enable SNMP
  on the NAS). For power-off, the per-device block
  `poweroff: {"method": "ssh", "user": ..., "key": ..., "command": "sudo -n poweroff"}`
  plus the dedicated key and one-command sudoers entry on the NAS
  (Install step 7).
- **Verify:** `snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2`
  returns CPU values from the status server; the NAS row then shows CPU and
  per-volume bars. Test the exact SSH command by hand before trusting the
  button; then test power-off once and wake it with WOL.
- **If skipped:** NAS devices show On/Off only — no volume bars, no
  power-off (WOL still works if Step 1 set it up).

### Step 4 — UPS via NUT (Optional)

**Feature flag:** `features.ups` (set `false` to disable the whole UPS panel and energy logging display).

UPS hardware differs a lot between labs, so this step adapts to yours:

- **Configure:** `ups.host`, `ups.port` (default 3493), `ups.name` (the
  NUT UPS name, e.g. `ups`), `ups.nominal_watts` (your UPS's watt rating,
  e.g. 1000 for a 1000 W unit). Also enable `ups-logger.service` so usage
  history accumulates. Remove the whole `ups` block to disable the panel.
- **How the numbers work:** the server reads `ups.load` (percent) from NUT
  and estimates watts as `load% × nominal_watts`, because many UPS units
  (including popular CyberPower/APC models over USB) don't report real
  watts. If your UPS *does* report `ups.realpower`, the estimate is still
  load-based in this version — treat energy/cost figures as estimates.
- **Verify:** from the status server, `upsc <name>@<host>` prints your
  UPS's variables (`ups.load`, `battery.charge`, `ups.status: OL`). The
  panel then shows model/status/battery/load, and after a few minutes the
  24-hour chart starts filling in.
- **If skipped:** no UPS panel, no energy charts or cost totals; the rest
  of the page is unaffected.

### Step 5 — Electricity cost estimate (Optional)

**Feature flag:** `features.cost_estimate` (set `false` to show kWh only, no dollars).

- **Configure:** `rates.*` — `summer_months` (months that use the summer
  column), `peak_start`/`peak_end` (peak window, 24 h), `part_peak_hours`
  (list of part-peak hours; all other hours are off-peak), and
  `peak_winter` / `part_peak_winter` / `peak_summer` / `part_peak_summer` /
  `off_peak` in $/kWh, plus `legend` (the text shown under the chart).
  Adapt to any utility tariff: flat-rate plans set all bands equal;
  two-band plans leave `part_peak_hours` empty; seasonal plans adjust
  `summer_months`. If your peak *window* differs from 16–21, also adjust
  the band shading in `page.html` (`drawChart`).
- **Verify:** the 24-hour chart shows colored rate bands and the legend
  matches your tariff; Today/Week/Month costs appear under the UPS panel
  (needs Step 4 logging to have data).
- **If skipped:** energy still shows in kWh, but costs use the example
  rates — replace them or ignore the dollar figures. (Costs exclude base
  charges and taxes; they are estimates.)

### Step 6 — Whole-house utility data import (Optional)

**Feature flag:** `features.utility_import` (set `false` to ignore the utility file).

Shows what share of the whole house's energy the lab used each day.

- **Configure:** `utility_daily_file` (path to a JSON file of daily
  aggregates `[{date, kwh, cost}]` — see `utility-daily.example.json`) and
  `lab_start_date` (first date lab logging is complete; earlier days show
  no lab % so partial days don't skew the share).
- **Worked example — PG&E Green Button:** PG&E is one of many utilities
  offering a "Green Button" download; the same shape works for any
  utility that exports interval CSV.
  1. Log in to your PG&E account and open **Download My Data** (Green
     Button) under usage/data downloads.
  2. Choose electricity, a date range (e.g. the last 30–90 days; data lags
     ~2 days), and download the CSV. PG&E's electric export is hourly.
  3. Aggregate hourly rows to one row per day: sum kWh, sum cost →
     `[{"date": "2026-01-01", "kwh": 24.0, "cost": 7.50}, ...]`.
     A few lines of Python or a spreadsheet pivot does this.
  4. Save as e.g. `utility-daily.json` next to `config.json` and set
     `utility_daily_file` to it. Refresh weekly or monthly by repeating.
- **⚠️ Privacy:** raw utility exports contain your name, service address,
  and account numbers in header rows. **Never commit or share the raw
  export.** Keep only the stripped daily aggregates (`date/kwh/cost`) in
  the file this page reads.
- **Verify:** the House–Lab table appears under the daily chart with a
  Lab % column; sanity-check one day against your utility portal.
- **If skipped:** no House–Lab comparison table; lab-only energy (Step 4/5)
  still shows.

### Step 7 — Links tab + host groups (Optional)

**Feature flag:** `features.links_tab` (set `false` to hide the Links tab).

- **Configure:** `links[]` rows `{name, host, internal, tailscale}`, where
  `host` matches a `host_groups` id from Step 2. Any number of hosts works:
  filter buttons are generated from the groups actually present, and rows
  are sorted by host group, then name.
- **Verify:** the Links tab shows Name / Internal / Tailscale columns with
  a host badge per row; each host filter button shows only that host's
  links; clicking an address opens it.
- **If skipped:** leave `links` empty — the tab shows an empty table.

### Step 8 — Tailscale addresses (Optional)

**Feature flag:** `features.tailscale_buttons` (set `false` to hide TS addresses, Open (Tailscale) buttons, and the Links Tailscale column).

- **Configure:** per-device `tailscale_ip` (Step 1) and per-link
  `tailscale` URL (Step 7). Devices with a Tailscale IP show a `TS <ip>`
  line under the LAN address and gain an **Open (Tailscale)** button next
  to **Open (local)**; links fill the Tailscale column.
- **Verify:** from a Tailscale-connected phone off your LAN, the status
  page loads via the server's Tailscale IP and Open (Tailscale) reaches
  each device. (Devices without their own Tailscale IP can still be
  reached through a LAN subnet route if you advertise one.)
- **If skipped:** only local addresses and Open (local) buttons appear.

## Configuration reference (`config.json`)

In Setup-sequence order:

| Step | Key | Meaning |
|---|---|---|
| 1 | `bind`, `port` | Listen address/port (default 0.0.0.0 / 8898) |
| 1 | `data_dir` | State directory, relative to the project folder (default `data`) |
| 1 | `cache_seconds` | How long `/api/status` results are cached (default 5) |
| 1 | `timezone` | IANA zone for daily/hourly energy buckets |
| 1 | `broadcast` | LAN broadcast address for WOL magic packets |
| 1 | `devices[]` | One entry per device (fields below) |
| 2 | `host_groups` | `[{id, label}]` — one per Proxmox host (any number) plus e.g. `nas`; drives filters and badges |
| 3 | `snmp_community` | SNMPv2c community for NAS queries |
| 4 | `ups.host/port/name/nominal_watts` | NUT server + UPS name; watts estimate = load% × nominal |
| 5 | `rates.*` | Time-of-use tariff: summer months, peak window, part-peak hours, $/kWh per band, legend text |
| 6 | `utility_daily_file` | JSON file (see `utility-daily.example.json`) with `[{date, kwh, cost}]` whole-house daily totals; `null` disables the comparison |
| 6 | `lab_start_date` | First date lab energy logging is complete; earlier days show no lab % (avoids partial-day skew). `null` = always show |
| 7 | `links[]` | `{name, host, internal, tailscale}` rows for the Links tab; sorted by host group then name |
| 8 | `devices[].tailscale_ip`, `links[].tailscale` | Tailscale address/button per device and link; empty/absent hides them |
| — | `features.*` | ON/OFF toggles per subsystem (see Feature toggles above); missing = `true` |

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
- **Whole-house data**: see Setup sequence Step 6 for the full walkthrough
  (including a PG&E Green Button example). Keep only daily aggregates —
  utility exports often contain account identifiers.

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
| `config.demo.json` | Fictional demo configuration used for the screenshots (Atlas/Bravo hosts, 192.168.7.x) — handy for a first look |
| `utility-daily.demo.json` | Fictional whole-house daily totals matching the demo config |
| `docs/screenshot*.png` | Demo screenshots (all data fictional) |
| `utility-daily.example.json` | Format example for whole-house daily totals |
| `systemd/*.service` | Units for the server, logger, and boot reporter |

## License

MIT — see `LICENSE`. Use it, fork it, adapt it to your lab.
