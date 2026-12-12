#!/usr/bin/env python3
"""Home Lab Status server.

Serves a single-page dashboard showing device online status, Proxmox host/VM
stats (posted by report-stats.sh), NAS stats (SNMP), UPS status (NUT) with
estimated energy usage and cost, Wake-on-LAN, and power-off controls.

All site-specific values live in config.json (copy config.example.json).
Python 3 standard library only.
"""
import json, os, socket, subprocess, pathlib, re, threading, time as _time
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from urllib.parse import unquote

BASE = pathlib.Path(__file__).resolve().parent


def load_config():
    for name in ("config.json", "config.example.json"):
        p = BASE / name
        if p.exists():
            return json.loads(p.read_text())
    raise SystemExit("config.json not found (copy config.example.json)")


CFG = load_config()
DATA_DIR = (BASE / CFG.get("data_dir", "data"))
DATA_DIR.mkdir(exist_ok=True)
STATE = DATA_DIR / "status.json"          # last boot report
STATS_FILE = DATA_DIR / "stats.json"      # host stats posted by reporters
USAGE_CSV = DATA_DIR / "ups-usage.csv"    # written by ups-logger.py
DEVICES = CFG.get("devices", [])
SNMP_COMMUNITY = CFG.get("snmp_community", "public")
BROADCAST = CFG.get("broadcast", "192.168.1.255")
UPS_CFG = CFG.get("ups", {})
RATES = CFG.get("rates", {})
CACHE_SECONDS = CFG.get("cache_seconds", 5)
FEATURE_DEFAULTS = {"proxmox_reporter": True, "nas_snmp": True, "nas_poweroff": True,
                    "ups": True, "cost_estimate": True, "utility_import": True,
                    "links_tab": True, "tailscale_buttons": True}
FEATURES = {**FEATURE_DEFAULTS, **(CFG.get("features") or {})}


def feat(name):
    return bool(FEATURES.get(name, True))


def wol_mac(dev):
    mac = re.sub(r"[^0-9A-Fa-f]", "", dev.get("mac", ""))
    return mac.lower() if len(mac) == 12 else None


def send_wol(mac_hex):
    mac = bytes.fromhex(mac_hex)
    pkt = b"\xff" * 6 + mac * 16
    sk = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sk.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    for _ in range(3):
        sk.sendto(pkt, (BROADCAST, 9))
    sk.close()


def nas_stats(ip):
    """Synology-style NAS stats via SNMP (host CPU + volume usage)."""
    try:
        out = subprocess.run(["snmpwalk", "-v2c", "-c", SNMP_COMMUNITY, "-Oqv", "-t", "2", "-r", "0", ip,
                              ".1.3.6.1.2.1.25.3.3.1.2"], capture_output=True, text=True, timeout=6).stdout
        cpus = [int(x) for x in out.split() if x.strip().isdigit()]
        if not cpus:
            return None
        vols = {}
        out = subprocess.run(["snmpwalk", "-v2c", "-c", SNMP_COMMUNITY, "-t", "2", "-r", "0", ip,
                              ".1.3.6.1.4.1.6574.3.1.1"], capture_output=True, text=True, timeout=6).stdout
        for line in out.splitlines():
            try:
                oid, val = line.split(" = ", 1)
                parts = oid.rsplit(".", 2)
                col, idx = int(parts[-2]), int(parts[-1])
                vols.setdefault(idx, {})[col] = val.split(": ", 1)[-1].strip().strip('"')
            except Exception:
                pass
        volumes = []
        for v in vols.values():
            name = v.get(2, "")
            if name.startswith("Volume"):
                total = int(v.get(5, 0)); used = total - int(v.get(4, 0))
                if total:
                    volumes.append({"name": name, "used_tb": round(used / 1e12, 2),
                                    "total_tb": round(total / 1e12, 2),
                                    "pct": round(used / total * 100, 1)})
        return {"cpu": round(sum(cpus) / len(cpus)), "volumes": sorted(volumes, key=lambda x: x["name"])}
    except Exception:
        return None


def host_stats(ip):
    try:
        if not STATS_FILE.exists():
            return None
        stats = json.loads(STATS_FILE.read_text())
        for v in stats.values():
            if v.get("ip") == ip:
                return v
    except Exception:
        pass
    return None


def ping(ip):
    return subprocess.run(["ping", "-c1", "-W1", ip], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode == 0


def boot_report():
    if STATE.exists():
        try:
            return json.loads(STATE.read_text())
        except Exception:
            return {}
    return {}


def ups_status():
    if not feat("ups"):
        return {"disabled": True}
    if not UPS_CFG.get("host"):
        return {"error": "UPS not configured"}
    try:
        sk = socket.create_connection((UPS_CFG["host"], UPS_CFG.get("port", 3493)), timeout=4)
        f = sk.makefile("rwb", buffering=0)
        f.write(("LIST VAR %s\n" % UPS_CFG.get("name", "ups")).encode())
        out = {}
        while True:
            line = f.readline().decode().strip()
            if line.startswith("END") or not line:
                break
            parts = line.split(" ", 3)
            if len(parts) == 4:
                out[parts[2]] = parts[3].strip('"')
        sk.close()
        load = float(out.get("ups.load", 0) or 0)
        return {"model": out.get("ups.model"), "status": out.get("ups.status"),
                "charge": out.get("battery.charge"), "load": out.get("ups.load"),
                "watts_est": round(load * UPS_CFG.get("nominal_watts", 1000) / 100),
                "runtime_min": round(int(out.get("battery.runtime", 0)) / 60),
                "input_voltage": out.get("input.voltage")}
    except Exception as e:
        return {"error": str(e)}


def tou_rate(t):
    """Time-of-use rate in $/kWh from config (peak / part-peak / off-peak)."""
    summer = t.month in RATES.get("summer_months", [6, 7, 8, 9])
    h = t.hour
    if RATES.get("peak_start", 16) <= h < RATES.get("peak_end", 21):
        return RATES.get("peak_summer", 0.0) if summer else RATES.get("peak_winter", 0.0)
    if h in RATES.get("part_peak_hours", [15, 21, 22, 23]):
        return RATES.get("part_peak_summer", 0.0) if summer else RATES.get("part_peak_winter", 0.0)
    return RATES.get("off_peak", 0.0)


def ups_usage():
    if not feat("ups"):
        return {"disabled": True, "daily": [], "hourly": [], "utility": []}
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(CFG.get("timezone", "UTC"))
    now = datetime.now(tz)
    today = week = month = 0.0
    today_c = week_c = month_c = 0.0
    daily = defaultdict(float)
    daily_c = defaultdict(float)
    hourly = defaultdict(list)
    if USAGE_CSV.exists():
        for line in USAGE_CSV.read_text().splitlines()[1:]:
            try:
                ts, load, watts = line.strip().split(",")[:3]
                t = datetime.fromisoformat(ts).astimezone(tz)
                kwh = float(watts) / 60000.0
                cost = kwh * tou_rate(t)
                if t.date() == now.date():
                    today += kwh; today_c += cost
                if (now.date() - t.date()).days < 7:
                    week += kwh; week_c += cost
                if (t.year, t.month) == (now.year, now.month):
                    month += kwh; month_c += cost
                daily[t.date().isoformat()] += kwh
                daily_c[t.date().isoformat()] += cost
                if (now - t).total_seconds() < 86400:
                    hourly[t.strftime("%m-%d %H:00")].append(float(watts))
            except Exception:
                pass
    days = []
    for i in range(6, -1, -1):
        d = (now.date() - timedelta(days=i)).isoformat()
        days.append({"date": d, "kwh": round(daily.get(d, 0.0), 3), "cost": round(daily_c.get(d, 0.0), 2)})
    hours = [{"hour": k, "watts": round(sum(v) / len(v))} for k, v in sorted(hourly.items())]
    utility = []
    util_file = CFG.get("utility_daily_file") if feat("utility_import") else None
    if util_file:
        try:
            lab_start = CFG.get("lab_start_date")
            for e in json.loads((BASE / util_file).read_text())[-7:]:
                lab = daily.get(e["date"], 0.0)
                show_pct = bool(e["kwh"] and lab and (not lab_start or e["date"] >= lab_start))
                utility.append({"date": e["date"], "kwh": e["kwh"], "cost": e["cost"],
                                "lab_kwh": round(lab, 2),
                                "lab_pct": round(lab / e["kwh"] * 100, 1) if show_pct else None})
        except Exception:
            pass
    show_cost = feat("cost_estimate")
    if not show_cost:
        for d in days:
            d["cost"] = None
    return {"today_kwh": round(today, 3), "week_kwh": round(week, 3),
            "month_kwh": round(month, 3),
            "today_cost": round(today_c, 2) if show_cost else None,
            "week_cost": round(week_c, 2) if show_cost else None,
            "month_cost": round(month_c, 2) if show_cost else None,
            "daily": days, "hourly": hours, "utility": utility,
            "lab_start_date": CFG.get("lab_start_date"),
            "rate_legend": RATES.get("legend", "") if show_cost else ""}


def build_devices():
    def one(dev):
        on = ping(dev["ip"])
        return {"name": dev["name"], "ip": dev["ip"], "url": dev.get("url", ""),
                "type": dev.get("type", "server"), "host_group": dev.get("host_group", ""),
                "tailscale_ip": dev.get("tailscale_ip", "") if feat("tailscale_buttons") else "",
                "poweroff_method": (dev.get("poweroff") or {}).get("method", ""),
                "online": on, "wol": bool(dev.get("wol") and wol_mac(dev)),
                "wol_time": dev.get("wol_time", ""), "poweroff_time": dev.get("poweroff_time", ""),
                "mac": dev.get("mac", ""),
                "nas": nas_stats(dev["ip"]) if (feat("nas_snmp") and dev.get("type") == "nas" and on) else None,
                "stats": host_stats(dev["ip"]) if feat("proxmox_reporter") else None}
    with ThreadPoolExecutor(max_workers=max(len(DEVICES), 1)) as ex:
        return list(ex.map(one, DEVICES))


_cache = {"t": 0, "data": None}


def build_status():
    return {"checked_at": datetime.now(timezone.utc).isoformat(),
            "boot_report": boot_report(), "ups": ups_status(), "usage": ups_usage(),
            "devices": build_devices(),
            "links": ([{**l, "tailscale": l.get("tailscale", "") if feat("tailscale_buttons") else ""}
                       for l in CFG.get("links", [])] if feat("links_tab") else []),
            "host_groups": CFG.get("host_groups", []), "features": FEATURES}


def cached_status():
    now = _time.time()
    if _cache["data"] is None or now - _cache["t"] > CACHE_SECONDS:
        _cache["data"] = build_status()
        _cache["t"] = now
    return _cache["data"]


def find_device(name):
    for d in DEVICES:
        if d["name"] == name:
            return d
    return None


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path == "/stats":
            if not feat("proxmox_reporter"):
                self.send_response(404); self.end_headers(); return
            try:
                data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                stats = {}
                if STATS_FILE.exists():
                    stats = json.loads(STATS_FILE.read_text())
                data["received_at"] = datetime.now(timezone.utc).isoformat()
                stats[data.get("host", "?")] = data
                STATS_FILE.write_text(json.dumps(stats))
                self.send_response(200); self.end_headers(); self.wfile.write(b"ok\n"); return
            except Exception:
                self.send_response(400); self.end_headers(); return
        if self.path.startswith("/poweroff/"):
            dev = find_device(unquote(self.path[10:]))
            if not dev or "poweroff" not in dev:
                self.send_response(404); self.end_headers(); return
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            if b"confirm" not in body:
                self.send_response(400); self.end_headers(); return
            po = dev["poweroff"]
            if po.get("method") == "ssh" and not feat("nas_poweroff"):
                self.send_response(404); self.end_headers(); return
            if po.get("method") == "command-file" and not feat("proxmox_reporter"):
                self.send_response(404); self.end_headers(); return
            if po.get("method") == "command-file":
                (DATA_DIR / ("poweroff-" + po["command_id"])).write_text("1")
            elif po.get("method") == "ssh":
                subprocess.Popen(["ssh", "-i", str(pathlib.Path(po.get("key", "~/.ssh/id_ed25519")).expanduser()),
                                  "-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=accept-new",
                                  "-o", "ConnectTimeout=10",
                                  "%s@%s" % (po.get("user", "root"), dev["ip"]),
                                  po.get("command", "poweroff")])
            self.send_response(200); self.end_headers(); self.wfile.write(b"sent\n"); return
        if self.path.startswith("/wol/"):
            dev = find_device(unquote(self.path[5:]))
            mac = wol_mac(dev) if dev else None
            if dev and dev.get("wol") and mac:
                send_wol(mac)
                self.send_response(200); self.end_headers(); self.wfile.write(b"sent\n"); return
            self.send_response(404); self.end_headers(); return
        if self.path != "/boot":
            self.send_response(404); self.end_headers(); return
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n).decode("utf-8", "replace") if n else ""
        try:
            data = json.loads(body) if body else {}
        except Exception:
            data = {"raw": body}
        data["received_at"] = datetime.now(timezone.utc).isoformat()
        data["from"] = self.client_address[0]
        STATE.write_text(json.dumps(data, indent=2))
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok\n")

    def do_GET(self):
        if self.path == "/report-stats.sh":
            p = BASE / "report-stats.sh"
            if p.exists():
                self.send_response(200); self.send_header("Content-Type", "text/plain")
                self.end_headers(); self.wfile.write(p.read_bytes()); return
            self.send_response(404); self.end_headers(); return
        if self.path.startswith("/command/"):
            cmd_id = unquote(self.path[len("/command/"):])
            f = DATA_DIR / ("poweroff-" + cmd_id)
            if f.exists():
                f.unlink()
                self.send_response(200); self.end_headers(); self.wfile.write(b"poweroff\n"); return
            self.send_response(204); self.end_headers(); return
        if self.path == "/":
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers(); self.wfile.write((BASE / "page.html").read_bytes()); return
        if self.path in ("/api/status", "/status"):
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.end_headers(); self.wfile.write(json.dumps(cached_status()).encode()); return
        self.send_response(404); self.end_headers()

    def log_message(self, *a):
        pass


def _refresher():
    while True:
        try:
            _cache["data"] = build_status()
            _cache["t"] = _time.time()
        except Exception:
            pass
        _time.sleep(CACHE_SECONDS)


if __name__ == "__main__":
    threading.Thread(target=_refresher, daemon=True).start()
    ThreadingHTTPServer((CFG.get("bind", "0.0.0.0"), CFG.get("port", 8898)), H).serve_forever()
