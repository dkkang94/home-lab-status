# Home Lab Status

한국어: [README.ko.md](README.ko.md)

A small, dependency-free status dashboard for a home lab: Proxmox VE hosts,
NAS boxes, a UPS, and the energy they use — on one page, with Wake-on-LAN and
power-off controls and a handy links tab.

It was built for a real two-Proxmox-host + three-NAS home lab and is shared so
you can adapt it to yours. Everything site-specific lives in one
`config.json`; the code itself contains no addresses, MACs, or names.

See the demo screenshots below.

![Home Lab Status dashboard](docs/screenshot.png)

*Demo screenshot — all names and addresses are fictional.*

![Links tab](docs/screenshot-links.png)

*The Links tab — Internal and Tailscale addresses side by side (fictional data).*

![Projects tab](docs/screenshot-projects.png)

*The Projects tab — checkbox folder tree and owner-grouped Repos
checklist for quick comparison, search, and downloads, with Personal
project (GitLab/GitHub) merged in (fictional data).*

## Features

- **Device status** — every configured device is pinged in parallel; online
  devices show an **On** pill, offline ones **Off — no data** (stale stats are
  never shown for offline devices).
- **Proxmox host + VM stats** — a tiny reporter script on each Proxmox host
  posts CPU, RAM, storage usage, and the VM list (templates excluded, running
  VMs first, VM IPs via QEMU guest agent with ARP fallback) once a minute.
  Click a host name to expand its VMs; filter All / Running / Stopped.
- **NAS stats over SNMP** — CPU load, memory (where the platform reports
  it), and per-volume usage for Synology, QNAP, TrueNAS, Unraid,
  OpenMediaVault, Asustor, and generic Linux NAS units, selected per
  device with `nas_profile` (vendor volume MIBs where they exist, standard
  HOST-RESOURCES/UCD MIBs otherwise).
- **Wake-on-LAN** — magic-packet wake buttons with your own expected boot-time
  labels (e.g. `WOL (~10 min)`).
- **Power off** — two browser confirmations, then either:
  - NAS: SSH with a dedicated key running one restricted power-off command
    (per-platform default, e.g. `sudo -n poweroff`; passwordless sudo
    restricted to that one command where sudo is used), or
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
- **Projects tab** — browse a local collection of source-code projects
  (e.g. GitHub repos you cloned for reference): a checkbox folder tree on
  the left (check folders/projects to compare), search and sorting,
  per-project folder +
  last-fetched date, and one-click
  downloads of dated zip backups plus the collection's README/PDF index.
- **Personal projects** — your own GitLab (self-hosted) and GitHub projects
  merged into the same table under **Personal project**, grouped by
  GitLab/GitHub, with last-activity dates and archive downloads (private
  GitLab archives are proxied by the server, so the browser needs no token).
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
- Optional: a self-hosted GitLab and/or a GitHub account (only for the
  Personal projects list in Step 10)

## Install

### Machine roles used in every command block

Every command block in this README is preceded by a **Run on:** line naming
the machine it belongs to. These are the roles:

| Role label | Meaning |
|---|---|
| **Status server** | The always-on Linux box/VM running `server.py` |
| **Each Proxmox host** | Every Proxmox VE host you monitor (repeat per host) |
| **Each NAS** | Every NAS unit (SSH shell or its web UI, as labeled) |
| **Your browser / utility website** | Your computer/phone browser, including your electricity utility's portal |
| **Inside the VM** | A shell inside a guest VM running on a Proxmox host |

Placeholders look like `<status-server-ip>`; each block lists what to
replace before running it.

### Core install

**Run on: Status server** — replace `<path-to-unpacked-package>` with the
folder you unpacked/cloned this package into:

```bash
sudo mkdir -p /opt/home-lab-status
sudo cp -r <path-to-unpacked-package>/. /opt/home-lab-status/
cd /opt/home-lab-status
cp config.example.json config.json
```

**Run on: Status server** — edit the config, then check it is valid JSON:

```bash
nano config.json
python3 -m json.tool config.json > /dev/null && echo "config.json OK"
```

**Run on: Status server** — test run in the foreground (Ctrl-C stops it):

```bash
cd /opt/home-lab-status
python3 server.py
```

**Run on: Status server** — in a second terminal, verify the API answers:

```bash
curl -s http://127.0.0.1:8898/api/status | python3 -m json.tool | head -40
```

**Run on: Your browser / utility website** — replace `<status-server-ip>`
with the status server's LAN IP:

```text
http://<status-server-ip>:8898/
```

**Run on: Status server** — install the systemd units (first edit
`systemd/boot-status.service` and `systemd/ups-logger.service` if your
install path or service user differs from `/opt/home-lab-status` /
`statususer`; create that user first if needed with
`sudo useradd --system --home /opt/home-lab-status statususer` and
`sudo chown -R statususer /opt/home-lab-status`):

```bash
cd /opt/home-lab-status
sudo cp systemd/boot-status.service systemd/ups-logger.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now boot-status ups-logger
sudo systemctl status boot-status --no-pager
```

**Run on: Status server** — firewall: allow port 8898 **only** from your LAN
and/or Tailscale range. Replace `<lan-subnet>` (e.g. `192.168.1.0/24`):

```bash
sudo ufw allow from <lan-subnet> to any port 8898 proto tcp
sudo ufw allow from 100.64.0.0/10 to any port 8898 proto tcp
sudo ufw status | grep 8898
```

Optional integrations (Proxmox reporters, NAS, UPS, utility data, links,
Tailscale) are installed step by step in the Setup sequence below — each
step says exactly which machine each command runs on.

### Install checklist

- [ ] `config.json` created from the example; every placeholder replaced
- [ ] Page loads; devices show correct On/Off
- [ ] systemd units enabled; page survives a reboot of the status server
- [ ] Firewall restricts port 8898 to LAN/Tailscale
- [ ] Reporters installed on Proxmox hosts; VM lists appear (Step 2)
- [ ] UPS panel shows real values, or `features.ups` set `false` (Step 4)
- [ ] WOL tested on one device; power-off tested on one device
- [ ] SSH key for NAS power-off is dedicated and sudo is command-restricted (Step 3)
- [ ] Projects tab lists your collection, or `features.projects_tab` set `false` (Step 9)
- [ ] GitLab token file is `chmod 600` and scoped read-only (Step 10)

## Setup sequence

Build the page up in this order. Only Step 1 is required; every later step
is optional and independent — skip a step and the related panel, button, or
column simply stays off. `config.example.json` is ordered to match these
steps, and each step below names the exact config keys it uses, how to
verify it, and what happens if you skip it. Every command block is labeled
with the machine it runs on (see the role table under Install).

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
| `projects_tab` | 9 | Projects tab hidden; `/api/projects`, `/api/personal`, `/info/*` return 404 |
| `personal_projects` | 10 | Personal project group omitted; `/api/personal` and the GitLab archive proxy return 404 |

### Step 1 — Core status page (Required)

- **Configure:** `bind`, `port`, `data_dir`, `cache_seconds`, `timezone`,
  `broadcast`, and `devices[]` (one entry per device: `name`, `type`
  (`proxmox` | `nas` | `server`), `host_group`, `ip`, `url`). Add `mac` +
  `wol: true` for Wake-on-LAN buttons (`wol_time` / `poweroff_time` are
  just button labels with your expected boot/shutdown times).
- **If skipped:** this is the page itself — there is nothing to skip.

**Run on: Status server** — check the status server can reach each device.
Replace `<device-ip>` with each configured device IP in turn:

```bash
ping -c 2 <device-ip>
curl -s http://127.0.0.1:8898/api/status | python3 -c "import sys,json; [print(d['name'], 'On' if d['online'] else 'Off') for d in json.load(sys.stdin)['devices']]"
```

**Run on: Your browser / utility website** — open the page and confirm
every device shows On/Off correctly; unplug or ping-fail one device and
watch it flip to Off, then test WOL on one device:

```text
http://<status-server-ip>:8898/
```

### Step 2 — Proxmox hosts + reporter (Optional)

**Feature flag:** `features.proxmox_reporter` (set `false` to disable).

Works with **any number of Proxmox hosts** — two, five, or one. Add one
`host_groups` entry and one `devices[]` entry per host, with per-host
`poweroff: {"method": "command-file", "command_id": "<id>"}`. Then install
the reporter on each host as below; `COMMAND_ID` in the script must equal
that host's `poweroff.command_id`.

**Run on: Status server** — copy the reporter to one Proxmox host. Replace
`<proxmox-host-ip>`; repeat for every host:

```bash
scp /opt/home-lab-status/report-stats.sh root@<proxmox-host-ip>:/usr/local/bin/report-stats.sh
scp /opt/home-lab-status/report-boot.sh root@<proxmox-host-ip>:/usr/local/bin/report-boot.sh
scp /opt/home-lab-status/systemd/report-boot.service root@<proxmox-host-ip>:/etc/systemd/system/report-boot.service
```

**Run on: Each Proxmox host** — set the status server URL and this host's
command ID, make the scripts executable, and verify the values. Replace
`<status-server-ip>`, `<command-id>`, and `<device-name>` (the name from
`config.json`):

```bash
sed -i 's|^STATUS_URL=.*|STATUS_URL="http://<status-server-ip>:8898"|' /usr/local/bin/report-stats.sh /usr/local/bin/report-boot.sh
sed -i 's|^COMMAND_ID=.*|COMMAND_ID="<command-id>"|' /usr/local/bin/report-stats.sh
sed -i 's|^DEVICE_NAME=.*|DEVICE_NAME="<device-name>"|' /usr/local/bin/report-boot.sh
chmod +x /usr/local/bin/report-stats.sh /usr/local/bin/report-boot.sh
grep -E '^(STATUS_URL|COMMAND_ID|DEVICE_NAME)=' /usr/local/bin/report-stats.sh /usr/local/bin/report-boot.sh
```

**Run on: Each Proxmox host** — install the every-minute cron entry:

```bash
(crontab -l 2>/dev/null | grep -v report-stats.sh; echo '* * * * * /usr/local/bin/report-stats.sh') | crontab -
crontab -l | grep report-stats
```

**Run on: Each Proxmox host** — test one manual run (posts stats and polls
for a power-off command; only do this when no power-off is pending):

```bash
/usr/local/bin/report-stats.sh && echo "reporter run OK"
```

**Run on: Each Proxmox host** — enable the boot-completion report:

```bash
systemctl daemon-reload
systemctl enable --now report-boot.service
systemctl status report-boot.service --no-pager
```

**Run on: Each Proxmox host** — enable the QEMU guest agent option for a
VM so its IP appears in the list. Replace `<vmid>`; repeat per VM. (The
VM may need a restart for the option to take effect. Without the agent,
the reporter falls back to ARP-table lookup by MAC.)

```bash
qm set <vmid> --agent 1
qm config <vmid> | grep -i agent
```

**Run on: Inside the VM** — install the guest agent package. Debian/Ubuntu:

```bash
sudo apt update && sudo apt install -y qemu-guest-agent
sudo systemctl enable --now qemu-guest-agent
```

**Run on: Inside the VM** — install the guest agent package. RHEL-family
(Rocky/Alma/Fedora):

```bash
sudo dnf install -y qemu-guest-agent
sudo systemctl enable --now qemu-guest-agent
```

**Run on: Status server** — verify the reporter data arrived (within a
minute the host row shows CPU/RAM/storage bars and "N VMs, M running";
clicking the host name expands the VM list):

```bash
curl -s http://127.0.0.1:8898/api/status | python3 -c "import sys,json; [print(d['name'], (d.get('stats') or {}).get('vms') is not None and len(d['stats']['vms']), 'VMs') for d in json.load(sys.stdin)['devices'] if d['type']=='proxmox']"
```

- **If skipped:** Proxmox devices still show On/Off and WOL, but no VM
  lists, no host stats, and no Proxmox power-off button action.

### Step 3 — NAS monitoring + power-off (Optional)

**Feature flags:** `features.nas_snmp` (monitoring) and
`features.nas_poweroff` (power-off button/endpoint).

Supported NAS platforms, selected per device with `nas_profile`:

| `nas_profile` | Platform | SNMP data used | Default power-off command |
|---|---|---|---|
| `synology` | Synology DSM | Host CPU + Synology volume MIB | `sudo -n poweroff` |
| `qnap` | QNAP QTS / QuTS hero | Host CPU + QNAP volume table (EX bytes, legacy human sizes, hrStorage fallback) | `sudo -n /sbin/poweroff` |
| `truenas` | TrueNAS SCALE / CORE | Host CPU + hrStorage volumes + UCD memory | `sudo -n shutdown -p now` |
| `unraid` | Unraid | Host CPU + hrStorage volumes + UCD memory | `poweroff` (as root) |
| `omv` | OpenMediaVault | Host CPU + hrStorage volumes + UCD memory | `sudo -n poweroff` |
| `asustor` | Asustor ADM | Host CPU + hrStorage volumes + UCD memory | `sudo -n poweroff` |
| `generic` | Any Linux NAS (Debian/Ubuntu/…) | Host CPU + hrStorage volumes + UCD memory | `sudo -n poweroff` |

- **Configure:** `snmp_community` (read-only SNMPv2c community; v2c strings
  are cleartext — use a read-only community and restrict SNMP to the status
  server where the platform allows it), per-device `nas_profile` (default
  `synology`), and the per-device power-off block
  `poweroff: {"method": "ssh", "user": ..., "key": ..., "command": ...}`.
  If `command` is omitted, the profile default above is used; an explicit
  `command` always wins.
- **Memory bar:** when the NAS answers UCD-SNMP memory OIDs (most Linux-based
  platforms) or the QNAP memory scalars, the row also shows a RAM bar. If a
  platform doesn't answer them, the bar is simply omitted.

First create the dedicated key once; every platform subsection below uses it.

**Run on: Status server** — create a dedicated SSH key for NAS power-off
(press Enter for no passphrase; this key must work unattended):

```bash
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_nas -C "home-lab-status-nas-poweroff"
cat ~/.ssh/id_ed25519_nas.pub
```

Then follow the subsection for your platform. Each ends with the same two
tests from the status server: a harmless `sudo -n -l` check (or the
platform equivalent) and, only when ready, one real power-off + WOL wake.

#### Synology DSM (`nas_profile: synology`)

**Run on: Each NAS (web UI)** — enable SNMP, SSH, and Wake on LAN:

```text
DSM → Control Panel → Terminal & SNMP → SNMP: enable SNMP service,
SNMPv2c community = <community> (read-only). Apply.
DSM → Control Panel → Terminal & SNMP → Terminal: enable SSH service (port 22). Apply.
DSM → Control Panel → User & Group: make sure the power-off user (e.g. nasuser) exists,
and user home service is enabled so ~/.ssh works.
DSM → Control Panel → Hardware & Power → Power Recovery: enable Wake on LAN.
```

**Run on: Status server** — verify SNMP answers. Replace `<community>`
and `<nas-ip>`:

```bash
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.4.1.6574.3.1.1.2
```

**Run on: Each NAS (SSH)** — install the public key for the power-off user.
Replace `<public-key-line>` with the full line printed above:

```bash
mkdir -p ~/.ssh
chmod 700 ~/.ssh
echo '<public-key-line>' >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

**Run on: Each NAS (SSH)** — allow exactly one passwordless sudo command.
Replace `<nas-user>`:

```bash
printf '%s ALL=(root) NOPASSWD: /sbin/poweroff\n' '<nas-user>' | sudo tee /etc/sudoers.d/poweroff
sudo chmod 440 /etc/sudoers.d/poweroff
sudo visudo -cf /etc/sudoers.d/poweroff
```

**Run on: Status server** — harmless test: key login works and sudo allows
only the poweroff command (this does **not** shut anything down). Replace
`<nas-user>` and `<nas-ip>`:

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n -l'
```

**Run on: Status server** — only when you are ready for a real test: this
**does** power the NAS off. Wake it again with the WOL button afterward:

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n poweroff'
```

Note: DSM updates can reset `/etc/sudoers.d/`; re-run the sudoers block if
power-off stops working after a DSM update.

#### QNAP QTS (`nas_profile: qnap`)

QTS SSH login is limited to the `admin` account, which is root-equivalent;
the default command `sudo -n /sbin/poweroff` works whether or not `sudo`
is actually required on your firmware. If your QTS build has no `sudo`,
set `poweroff.command` to `/sbin/poweroff`.

**Run on: Each NAS (web UI)** — enable SNMP, SSH, and Wake on LAN:

```text
QTS → Control Panel → System → SNMP: enable SNMP service, SNMPv2c
community = <community>, port 161. Apply.
QTS → Control Panel → Network & File Services → Telnet/SSH: enable SSH
(port 22). Apply.
QTS → Control Panel → System → Power → Power Recovery: enable Wake on LAN
(if present on your model; otherwise enable WOL in the NAS BIOS/UEFI).
```

**Run on: Status server** — verify SNMP answers, including the QNAP volume
table. Replace `<community>` and `<nas-ip>`:

```bash
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.4.1.24681.1.3.17.1.2
```

**Run on: Each NAS (SSH)** — log in as `admin` and install the public key.
Replace `<public-key-line>`:

```bash
mkdir -p ~/.ssh
chmod 700 ~/.ssh
echo '<public-key-line>' >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

**Run on: Status server** — harmless test: key login as admin works (this
does **not** shut anything down). Replace `<nas-ip>`:

```bash
ssh -i ~/.ssh/id_ed25519_nas admin@<nas-ip> 'id; command -v sudo poweroff'
```

**Run on: Status server** — only when ready for a real test: this **does**
power the NAS off. Wake it with the WOL button afterward:

```bash
ssh -i ~/.ssh/id_ed25519_nas admin@<nas-ip> 'sudo -n /sbin/poweroff'
```

Note: if the key stops working after a QTS reboot/update (the admin home
can be reset on some models), copy the same `authorized_keys` content to
`/etc/config/ssh/authorized_keys`, which lives on the persistent config
partition.

#### TrueNAS SCALE / CORE (`nas_profile: truenas`)

TrueNAS manages SSH keys through its middleware: paste the key in the web
UI — do **not** hand-edit `authorized_keys` on the NAS, it will be
overwritten. Use the `admin` user (SCALE) or a user you created (CORE)
with sudo allowed for the shutdown command.

**Run on: Each NAS (web UI)** — enable SNMP, SSH, and the sudo command:

```text
TrueNAS → System Settings → Services: enable SNMP (set community =
<community>) and enable SSH. Set both to start automatically.
TrueNAS → Credentials → Local Users → admin (or your user): paste the
status server's public key line into "SSH Public Key"; enable
"Allow Sudo"; in "Sudo Commands" add: /usr/sbin/shutdown
Wake on LAN: enable it in the machine's BIOS/UEFI NIC settings
(TrueNAS has no WOL toggle in the UI).
```

**Run on: Status server** — verify SNMP answers. Replace `<community>`
and `<nas-ip>`:

```bash
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.2.3.1.3
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.4.1.2021.4.5
```

**Run on: Status server** — harmless test: key login works and sudo lists
the shutdown command (this does **not** shut anything down). Replace
`<nas-user>` and `<nas-ip>`:

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n -l'
```

**Run on: Status server** — only when ready for a real test: this **does**
power the NAS off. Wake it with the WOL button afterward:

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n shutdown -p now'
```

#### Unraid (`nas_profile: unraid`)

Unraid SSH is root login. `/root` is a ramdisk, so keys must live on the
flash drive (`/boot/config/ssh/authorized_keys`) to survive reboots; the
block below installs the key in both places. Unraid does not ship an SNMP
agent in all versions — if there is no SNMP service under Settings,
install the **SNMP** plugin from Community Applications first.

**Run on: Each NAS (web UI)** — enable SSH and SNMP:

```text
Unraid → Settings → Management Access: enable SSH (port 22).
Unraid → Apps (Community Applications): install the SNMP plugin if
Settings has no SNMP service; then enable it and set community = <community>.
Wake on LAN: enable it in the machine's BIOS/UEFI NIC settings.
```

**Run on: Each NAS (SSH)** — log in as `root` and install the public key
persistently. Replace `<public-key-line>`:

```bash
mkdir -p /boot/config/ssh ~/.ssh
echo '<public-key-line>' >> /boot/config/ssh/authorized_keys
cp /boot/config/ssh/authorized_keys ~/.ssh/authorized_keys
chmod 700 ~/.ssh
chmod 600 ~/.ssh/authorized_keys /boot/config/ssh/authorized_keys
```

**Run on: Status server** — verify SNMP answers. Replace `<community>`
and `<nas-ip>`:

```bash
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.2.3.1.3
```

**Run on: Status server** — harmless test: root key login works (this does
**not** shut anything down). Replace `<nas-ip>`:

```bash
ssh -i ~/.ssh/id_ed25519_nas root@<nas-ip> 'id; command -v poweroff powerdown'
```

**Run on: Status server** — only when ready for a real test: this **does**
power the NAS off (Unraid stops the array cleanly on shutdown; if your
build provides `powerdown`, you may set `poweroff.command` to that
instead). Wake it with the WOL button afterward:

```bash
ssh -i ~/.ssh/id_ed25519_nas root@<nas-ip> 'poweroff'
```

#### OpenMediaVault (`nas_profile: omv`)

**Run on: Each NAS (web UI)** — enable SSH, SNMP, and the power-off user:

```text
OMV → Services → SSH: enable SSH (port 22).
OMV → System → Plugins: install openmediavault-snmp if Services has no
SNMP entry; then Services → SNMP: enable, community = <community>.
OMV → System → Users: create/edit the power-off user (e.g. nasuser),
add it to the "ssh" group, and paste the status server's public key line
under SSH public keys (OMV manages authorized_keys for you).
Wake on LAN: enable it in the machine's BIOS/UEFI NIC settings.
```

**Run on: Status server** — verify SNMP answers. Replace `<community>`
and `<nas-ip>`:

```bash
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.2.3.1.3
```

**Run on: Each NAS (SSH)** — log in as `root` (or with sudo) and allow
exactly one passwordless sudo command. Replace `<nas-user>`:

```bash
printf '%s ALL=(root) NOPASSWD: /sbin/poweroff\n' '<nas-user>' | tee /etc/sudoers.d/poweroff
chmod 440 /etc/sudoers.d/poweroff
visudo -cf /etc/sudoers.d/poweroff
```

**Run on: Status server** — harmless test (this does **not** shut anything
down). Replace `<nas-user>` and `<nas-ip>`:

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n -l'
```

**Run on: Status server** — only when ready for a real test: this **does**
power the NAS off. Wake it with the WOL button afterward:

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n poweroff'
```

#### Asustor ADM (`nas_profile: asustor`)

**Run on: Each NAS (web UI)** — enable SSH and SNMP:

```text
ADM → Settings → Services → Terminal: enable SSH service (port 22).
ADM → Settings → Services → SNMP: enable SNMP, community = <community>.
ADM → Settings → Hardware → Power: enable Wake on LAN (if present;
otherwise use the BIOS/UEFI NIC setting).
```

**Run on: Each NAS (SSH)** — log in as `admin` (or `root` on older ADM)
and install the public key. Replace `<public-key-line>`:

```bash
mkdir -p ~/.ssh
chmod 700 ~/.ssh
echo '<public-key-line>' >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

**Run on: Each NAS (SSH)** — allow exactly one passwordless sudo command
(skip if you log in as root and set `poweroff.command` to `poweroff`).
Replace `<nas-user>`:

```bash
printf '%s ALL=(root) NOPASSWD: /sbin/poweroff\n' '<nas-user>' | sudo tee /etc/sudoers.d/poweroff
sudo chmod 440 /etc/sudoers.d/poweroff
sudo visudo -cf /etc/sudoers.d/poweroff
```

**Run on: Status server** — verify SNMP and key login (harmless; this does
**not** shut anything down). Replace `<community>`, `<nas-user>`, `<nas-ip>`:

```bash
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n -l'
```

**Run on: Status server** — only when ready for a real test: this **does**
power the NAS off. Wake it with the WOL button afterward:

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n poweroff'
```

#### Generic Linux NAS (`nas_profile: generic`)

Any Debian/Ubuntu (or similar) box serving files. Commands below use
`apt`; adapt the package names for your distro.

**Run on: Each NAS (SSH)** — install and configure the SNMP agent and SSH
server. Replace `<community>`:

```bash
sudo apt update
sudo apt install -y snmpd openssh-server
sudo sed -i "s/^rocommunity .*/rocommunity <community>/" /etc/snmp/snmpd.conf
grep -E '^rocommunity' /etc/snmp/snmpd.conf
sudo systemctl enable --now snmpd ssh
```

**Run on: Each NAS (SSH)** — create the power-off user (skip if it exists)
and install the public key. Replace `<nas-user>` and `<public-key-line>`:

```bash
sudo useradd -m -s /bin/bash <nas-user> 2>/dev/null || true
sudo -u <nas-user> mkdir -p /home/<nas-user>/.ssh
echo '<public-key-line>' | sudo tee -a /home/<nas-user>/.ssh/authorized_keys > /dev/null
sudo chown -R <nas-user>:<nas-user> /home/<nas-user>/.ssh
sudo chmod 700 /home/<nas-user>/.ssh
sudo chmod 600 /home/<nas-user>/.ssh/authorized_keys
```

**Run on: Each NAS (SSH)** — allow exactly one passwordless sudo command.
Replace `<nas-user>`:

```bash
printf '%s ALL=(root) NOPASSWD: /sbin/poweroff\n' '<nas-user>' | sudo tee /etc/sudoers.d/poweroff
sudo chmod 440 /etc/sudoers.d/poweroff
sudo visudo -cf /etc/sudoers.d/poweroff
```

**Run on: Status server** — verify SNMP and key login (harmless; this does
**not** shut anything down). Replace `<community>`, `<nas-user>`, `<nas-ip>`:

```bash
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.2.3.1.3
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n -l'
```

**Run on: Status server** — only when ready for a real test: this **does**
power the NAS off. Wake it with the WOL button afterward (enable WOL in
the machine's BIOS/UEFI NIC settings first):

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n poweroff'
```

- **Verify (all platforms):** the NAS row shows CPU and per-volume bars
  (plus a RAM bar where the platform answers memory OIDs); the harmless
  test lists only the intended command; then test power-off once from the
  page and wake the NAS with WOL.
- **If skipped:** NAS devices show On/Off only — no volume bars, no
  power-off (WOL still works if Step 1 set it up).

### Step 4 — UPS via NUT (Optional)

**Feature flag:** `features.ups` (set `false` to disable the whole UPS
panel and energy logging display).

UPS hardware differs a lot between labs, so this step adapts to yours:

- **Configure:** `ups.host`, `ups.port` (default 3493), `ups.name` (the
  NUT UPS name, e.g. `ups`), `ups.nominal_watts` (your UPS's watt rating,
  e.g. 1000 for a 1000 W unit). Remove the whole `ups` block to disable
  the panel.
- **How the numbers work:** the server reads `ups.load` (percent) from NUT
  and estimates watts as `load% × nominal_watts`, because many UPS units
  (including popular CyberPower/APC models over USB) don't report real
  watts. If your UPS *does* report `ups.realpower`, the estimate is still
  load-based in this version — treat energy/cost figures as estimates.

**Run on: Status server** — verify NUT answers before enabling the panel.
Replace `<ups-name>` and `<nut-host>`:

```bash
upsc <ups-name>@<nut-host> | grep -E '^(ups\.(load|status|model)|battery\.charge|input\.voltage)'
```

**Run on: Status server** — make sure the usage logger is running so
history accumulates:

```bash
sudo systemctl enable --now ups-logger
sudo journalctl -u ups-logger -n 20 --no-pager
tail -3 /opt/home-lab-status/data/ups-usage.csv
```

**Run on: Status server** — verify the API now carries UPS data:

```bash
curl -s http://127.0.0.1:8898/api/status | python3 -c "import sys,json; u=json.load(sys.stdin)['ups']; print(u.get('model'), u.get('status'), u.get('load'), u.get('charge'))"
```

- **If skipped:** no UPS panel, no energy charts or cost totals; the rest
  of the page is unaffected.

### Step 5 — Electricity cost estimate (Optional)

**Feature flag:** `features.cost_estimate` (set `false` to show kWh only,
no dollars).

- **Configure:** `rates.*` — `summer_months` (months that use the summer
  column), `peak_start`/`peak_end` (peak window, 24 h), `part_peak_hours`
  (list of part-peak hours; all other hours are off-peak), and
  `peak_winter` / `part_peak_winter` / `peak_summer` / `part_peak_summer` /
  `off_peak` in $/kWh, plus `legend` (the text shown under the chart).
  Adapt to any utility tariff: flat-rate plans set all bands equal;
  two-band plans leave `part_peak_hours` empty; seasonal plans adjust
  `summer_months`. If your peak *window* differs from 16–21, also adjust
  the band shading in `page.html` (`drawChart`).

**Run on: Status server** — edit the rates, restart, and verify the legend
the API reports matches your tariff:

```bash
cd /opt/home-lab-status
nano config.json
sudo systemctl restart boot-status
curl -s http://127.0.0.1:8898/api/status | python3 -c "import sys,json; print(json.load(sys.stdin)['usage'].get('legend'))"
```

- **Verify:** the 24-hour chart shows colored rate bands and the legend
  matches your tariff; Today/Week/Month costs appear under the UPS panel
  (needs Step 4 logging to have data).
- **If skipped:** energy still shows in kWh, but costs use the example
  rates — replace them or ignore the dollar figures. (Costs exclude base
  charges and taxes; they are estimates.)

### Step 6 — Whole-house utility data import (Optional)

**Feature flag:** `features.utility_import` (set `false` to ignore the
utility file).

Shows what share of the whole house's energy the lab used each day.

- **Configure:** `utility_daily_file` (path to a JSON file of daily
  aggregates `[{date, kwh, cost}]` — see `utility-daily.example.json`) and
  `lab_start_date` (first date lab logging is complete; earlier days show
  no lab % so partial days don't skew the share).

**Run on: Your browser / utility website** — worked example, PG&E Green
Button (the same shape works for any utility that exports interval CSV):

```text
1. Log in to your PG&E account (myaccount.pge.com).
2. Open "Download My Data" (Green Button) under usage / data downloads.
3. Choose electricity, a date range (e.g. the last 30-90 days; data lags ~2 days).
4. Download the CSV. PG&E's electric export is hourly.
5. Move the CSV to the status server, e.g. ~/utility-hourly.csv.
```

**Run on: Status server** — aggregate the hourly CSV to daily JSON. The
script auto-detects date/kWh/cost columns by header name (PG&E headers
included); if your utility's headers differ, adjust the `find_col`
patterns. Replace `<utility-hourly.csv>` with your downloaded file:

```bash
cd /opt/home-lab-status
cat > aggregate-utility.py <<'EOF'
import csv, json, sys
src, dst = sys.argv[1], sys.argv[2]
def find_col(row, *names):
    for k in row:
        lk = k.strip().lower()
        if any(n in lk for n in names):
            return k
    raise SystemExit(f"column not found: {names} in {list(row)}")
daily = {}
lines = [l for l in open(src) if l.strip()]
# some utilities prepend account/header rows: start at the real column header
start = next(i for i, l in enumerate(lines) if "date" in l.lower() and "," in l)
rows = [r for r in csv.DictReader(lines[start:]) if r and any(v for v in r.values() if v)]
rows = [r for r in rows if r[find_col(r, "date")] and r[find_col(r, "date")][:4].isdigit()]
for r in rows:
    d = r[find_col(r, "date")].strip()[:10]
    try:
        kwh = float(r[find_col(r, "kwh", "usage")].replace("$", "").replace(",", "") or 0)
        cost = float(r[find_col(r, "cost", "charge", "$")].replace("$", "").replace(",", "") or 0)
    except (ValueError, SystemExit):
        continue
    e = daily.setdefault(d, {"date": d, "kwh": 0.0, "cost": 0.0})
    e["kwh"] += kwh; e["cost"] += cost
out = [{"date": d, "kwh": round(v["kwh"], 2), "cost": round(v["cost"], 2)} for d, v in sorted(daily.items())]
json.dump(out, open(dst, "w"), indent=1)
print(len(out), "days ->", dst)
EOF
python3 aggregate-utility.py <utility-hourly.csv> utility-daily.json
head -5 utility-daily.json
```

**Run on: Status server** — point the config at the aggregated file and
restart. Replace `<first-full-lab-date>` (YYYY-MM-DD) with the first date
your lab logging covers completely:

```bash
cd /opt/home-lab-status
python3 - <<'EOF'
import json
c = json.load(open("config.json"))
c["utility_daily_file"] = "utility-daily.json"
c["lab_start_date"] = "<first-full-lab-date>"
json.dump(c, open("config.json", "w"), indent=1)
print("utility_daily_file set")
EOF
sudo systemctl restart boot-status
curl -s http://127.0.0.1:8898/api/status | python3 -c "import sys,json; print(json.load(sys.stdin)['usage'].get('pge'))"
```

- **⚠️ Privacy:** raw utility exports contain your name, service address,
  and account numbers in header rows. **Never commit or share the raw
  export.** Keep only the stripped daily aggregates (`date/kwh/cost`) in
  the file this page reads. Refresh weekly or monthly by repeating the
  download + aggregate steps above.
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

**Run on: Status server** — edit the links, restart, and verify what the
API sends to the page:

```bash
cd /opt/home-lab-status
nano config.json
sudo systemctl restart boot-status
curl -s http://127.0.0.1:8898/api/status | python3 -c "import sys,json; [print(l['host'], l['name'], l['internal']) for l in json.load(sys.stdin)['links']]"
```

**Run on: Your browser / utility website** — open the Links tab; each host
filter button should show only that host's links, and clicking an address
opens it:

```text
http://<status-server-ip>:8898/   →   Links tab
```

- **If skipped:** leave `links` empty — the tab shows an empty table.

### Step 8 — Tailscale addresses (Optional)

**Feature flag:** `features.tailscale_buttons` (set `false` to hide TS
addresses, Open (Tailscale) buttons, and the Links Tailscale column).

- **Configure:** per-device `tailscale_ip` (Step 1) and per-link
  `tailscale` URL (Step 7). Devices with a Tailscale IP show a `TS <ip>`
  line under the LAN address and gain an **Open (Tailscale)** button next
  to **Open (local)**; links fill the Tailscale column.

**Run on: Status server** — find the status server's own Tailscale IP (put
it in `links` and use it from your phone):

```bash
tailscale ip -4
```

**Run on: Each Proxmox host** — find that host's Tailscale IP for its
`devices[].tailscale_ip` entry (repeat per host; skip hosts without
Tailscale — they can still be reached through a LAN subnet route if you
advertise one):

```bash
tailscale ip -4
```

**Run on: Your browser / utility website** — from a Tailscale-connected
phone off your LAN, confirm the page loads via Tailscale and Open
(Tailscale) reaches each device. Replace `<status-server-tailscale-ip>`:

```text
http://<status-server-tailscale-ip>:8898/
```

- **If skipped:** only local addresses and Open (local) buttons appear.

### Step 9 — Projects tab (Optional)

**Feature flag:** `features.projects_tab` (set `false` to hide the Projects
tab and disable its endpoints).

The Projects tab displays a *project info backup*: a folder of dated
snapshots of a source-code collection you keep locally (for example, GitHub
repos cloned for reference). The newest dated folder is used automatically.

- **Configure:** `projects.info_dir` — folder holding dated subfolders
  `YYYY-MM-DD/`, each with `readme.md`, one zip per project, and
  `readme.pdf`. `projects.clones_dir` is optional: when set, each project's
  last-fetched date is read from `<clones_dir>/<path>/.git/FETCH_HEAD`
  (falling back to the `.git` or folder mtime).
- **readme.md format:** one Markdown table with columns
  `Path | Project | Description | Repo | Commit | Zip | Size` and an
  optional 8th column `Fetched` (`YYYY-MM-DD`). `Project` may be a Markdown
  link — it becomes the project's archive URL. A header line like
  `Total: 96M` sets the displayed total size; without it, sizes are summed.
  The bundled demo (`demo/projects-info/2026-01-15/`) is a complete,
  fictional example of the format.
- **Comparing:** tick checkboxes in the folder tree (folder, GitLab/GitHub
  group, or single project) and the table shows only the ticked projects —
  handy for side-by-side comparison. **All Expanded** / **All Collapsed**
  above the tree open or close every folder. Below the tree, a **Repos**
  checklist groups every repo by owner with the same expand/collapse
  controls, **All checked** / **All unchecked** buttons, and a filter
  box; its checkboxes stay in sync with the tree.
  Clicking a repo name shows only that repo, and the **All repos** row at
  the top selects everything again. Search and sorting still apply on top
  of the ticked set.
- **Downloads:** each row's Download button serves that project's zip from
  the dated folder; the README.md / PDF buttons serve the index files.
  Only `.zip`, `.md`, and `.pdf` basenames inside the dated folder are
  served — path traversal is rejected.

**Run on: Status server** — point `projects.info_dir` at your backup
folder (or the demo folder for a first look), restart, and verify the API:

```bash
curl -s http://127.0.0.1:8898/api/projects | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['date'], d['count'], 'projects,', d['total'])"
curl -sI http://127.0.0.1:8898/info/readme.pdf | head -3
```

**Run on: Your browser / utility website** — open the Projects tab,
expand a folder in the tree, search for a project, and download one zip:

```text
http://<status-server-ip>:8898/
```

- **If skipped:** the Projects tab stays empty; set
  `features.projects_tab: false` to hide it entirely.

### Step 10 — Personal projects: GitLab + GitHub (Optional)

**Feature flag:** `features.personal_projects` (set `false` to omit the
Personal project group; requires Step 9's tab).

Your own projects from a self-hosted GitLab and/or GitHub appear in the
Projects table under **Personal project**, grouped by GitLab/GitHub in the
tree, with last-activity dates. Project names link to the project page;
Download fetches a source archive (GitLab archives are proxied by the
server with its token, so private projects work without a browser login).

- **Configure:** `projects.personal.gitlab_url` (your GitLab base URL),
  `projects.personal.gitlab_token_file` (path to a file containing a
  personal access token with `read_api` scope), and/or
  `projects.personal.github_user` (public repos only, no token needed).
  Either source can be used alone. Results are cached for 10 minutes.
- **Demo mode:** `projects.personal.demo_file` serves example items from a
  JSON file instead of calling the APIs (used by the demo config and
  screenshots).

**Run on: Your browser / utility website** — create the GitLab token:
GitLab → your avatar → **Preferences → Access tokens → Add new token**,
scope **`read_api`** only, then copy the token.

**Run on: Status server** — store the token in a file only the server user
can read, then verify both sources:

```bash
umask 077
printf '%s' '<paste-token>' > ~/.gitlab-token
chmod 600 ~/.gitlab-token
curl -s http://127.0.0.1:8898/api/personal | python3 -c "import sys,json; d=json.load(sys.stdin); print(len(d['items']), 'personal projects, errors:', d['errors'])"
```

- **If skipped:** the Projects tab shows only the Step 9 collection.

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
| 3 | `devices[].nas_profile` | NAS platform: `synology` (default) / `qnap` / `truenas` / `unraid` / `omv` / `asustor` / `generic`; picks SNMP tables + default power-off command |
| 4 | `ups.host/port/name/nominal_watts` | NUT server + UPS name; watts estimate = load% × nominal |
| 5 | `rates.*` | Time-of-use tariff: summer months, peak window, part-peak hours, $/kWh per band, legend text |
| 6 | `utility_daily_file` | JSON file (see `utility-daily.example.json`) with `[{date, kwh, cost}]` whole-house daily totals; `null` disables the comparison |
| 6 | `lab_start_date` | First date lab energy logging is complete; earlier days show no lab % (avoids partial-day skew). `null` = always show |
| 7 | `links[]` | `{name, host, internal, tailscale}` rows for the Links tab; sorted by host group then name |
| 8 | `devices[].tailscale_ip`, `links[].tailscale` | Tailscale address/button per device and link; empty/absent hides them |
| 9 | `projects.info_dir` | Folder of dated project info backups (`YYYY-MM-DD/readme.md` + zips + `readme.pdf`); newest is shown |
| 9 | `projects.clones_dir` | Optional local clone root; supplies last-fetched dates from `.git/FETCH_HEAD` |
| 10 | `projects.personal.gitlab_url`, `projects.personal.gitlab_token_file` | Self-hosted GitLab base URL + token file (`read_api`); enables the GitLab group and archive proxy |
| 10 | `projects.personal.github_user` | GitHub username whose public repos join the Personal project group |
| 10 | `projects.personal.demo_file` | JSON file with example personal items; when set, APIs are not called (demo/screenshots) |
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
- **NAS brand**: set each NAS device's `nas_profile` (`synology`, `qnap`,
  `truenas`, `unraid`, `omv`, `asustor`, `generic`) — see Setup sequence
  Step 3 for per-platform setup. Parser unit tests live in
  `tests/test_nas_parsers.py` (`python3 -m unittest discover -s tests`).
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
- **VM IPs blank** — enable QEMU guest agent (see Setup sequence Step 2); ARP
  fallback needs the VM to have talked to the host recently.
- **UPS panel "Query failed"** — check NUT is reachable:
  `upsc <name>@<host>` from the status server.
- **WOL doesn't wake** — verify the MAC, that WOL is enabled in the target's
  BIOS/NIC settings, and that `broadcast` matches your LAN. WOL generally
  doesn't cross subnets.
- **NAS power-off does nothing** — test the exact SSH command from the
  status server as the service user; check the sudoers file permissions
  (440) and that the profile's command (e.g. `sudo -n poweroff`,
  `sudo -n shutdown -p now` on TrueNAS, `poweroff` as root on Unraid)
  works without a password prompt. On TrueNAS/Unraid, confirm the key is
  installed the platform way (UI-pasted key / `/boot/config/ssh/`), not a
  hand-edited `authorized_keys` that gets overwritten.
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
| `demo/projects-info/` | Fictional demo project collection (readme.md, zips, readme.pdf) for the Projects tab |
| `demo/personal-demo.json` | Fictional Personal project examples (GitLab/GitHub) for demos and screenshots |
| `tests/test_projects.py` | Projects-tab parser and demo-data tests |
| `systemd/*.service` | Units for the server, logger, and boot reporter |

## License

MIT — see `LICENSE`. Use it, fork it, adapt it to your lab.
