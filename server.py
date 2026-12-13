#!/usr/bin/env python3
"""Home Lab Status server.

Serves a single-page dashboard showing device online status, Proxmox host/VM
stats (posted by report-stats.sh), NAS stats (SNMP), UPS status (NUT) with
estimated energy usage and cost, Wake-on-LAN, and power-off controls.

All site-specific values live in config.json (copy config.example.json).
Python 3 standard library only.
"""
import json, os, socket, subprocess, pathlib, re, shutil, threading, time as _time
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
                    "links_tab": True, "tailscale_buttons": True,
                    "projects_tab": True, "personal_projects": True}
PROJECTS_CFG = CFG.get("projects", {}) or {}
PERSONAL_CFG = PROJECTS_CFG.get("personal", {}) or {}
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


# ---- NAS SNMP profiles -----------------------------------------------------
# Per-device "nas_profile": synology | qnap | truenas | unraid | omv |
# asustor | generic. Default "synology" (backward compatible). The parsers
# below are pure functions over snmpwalk text so they can be unit-tested
# (see tests/test_nas_parsers.py).

OID_HR_CPU = ".1.3.6.1.2.1.25.3.3.1.2"            # HOST-RESOURCES hrProcessorLoad
OID_HR_STORAGE = ".1.3.6.1.2.1.25.2.3.1"          # HOST-RESOURCES hrStorageTable
OID_UCD_MEM = ".1.3.6.1.4.1.2021.4"               # UCD-SNMP memory (.5 total KB, .6 avail KB)
OID_SYNOLOGY_VOL = ".1.3.6.1.4.1.6574.3.1.1"      # Synology volume table
OID_QNAP_VOL = ".1.3.6.1.4.1.24681.1.2.17.1"      # QNAP systemVolumeTable (sizes may be "3.61 TB")
OID_QNAP_VOL_EX = ".1.3.6.1.4.1.24681.1.3.17.1"   # QNAP systemVolumeTableEx (sizes in bytes)
OID_QNAP_CPU = ".1.3.6.1.4.1.24681.1.3.1.0"       # QNAP systemCPU_UsageEX scalar
OID_QNAP_MEM = ".1.3.6.1.4.1.24681.1.3"           # QNAP mem scalars (.2 total, .3 free, bytes)

NAS_PROFILES = ("synology", "qnap", "truenas", "unraid", "omv", "asustor", "generic")

# Default SSH power-off command per profile. A device's poweroff.command in
# config.json always overrides these.
PROFILE_POWEROFF_DEFAULTS = {
    "synology": "sudo -n poweroff",
    "qnap": "sudo -n /sbin/poweroff",
    "truenas": "sudo -n shutdown -p now",
    "unraid": "poweroff",
    "omv": "sudo -n poweroff",
    "asustor": "sudo -n poweroff",
    "generic": "sudo -n poweroff",
}

_HR_STORAGE_KEEP_TYPES = {".1.3.6.1.2.1.25.2.1.4",   # FixedDisk
                          ".1.3.6.1.2.1.25.2.1.9",   # FlashMemory
                          ".1.3.6.1.2.1.25.2.1.10"}  # NetworkDisk
_HR_STORAGE_SKIP_DESCR = ("physical memory", "virtual memory", "cached memory",
                          "shared memory", "buffers", "swap")
_HR_STORAGE_SKIP_PREFIX = ("/dev/loop", "/dev/shm", "/run", "/sys", "/proc", "/snap/")


def _snmp_value(raw):
    """Strip the 'TYPE: ' prefix and quotes from an snmpwalk value."""
    v = raw.split(": ", 1)[-1].strip()
    return v.strip('"')


def parse_snmp_table(text, table_prefix):
    """Parse snmpwalk output for one table into {index: {column: value}}.

    Handles both numeric OIDs and symbolic prefixes (e.g.
    SNMPv2-SMI::enterprises.24681... or HOST-RESOURCES-MIB::hrStorageDescr.31)
    by matching on the trailing column.index components.
    """
    rows = {}
    prefix_parts = [p for p in table_prefix.strip(".").split(".") if p]
    for line in text.splitlines():
        if " = " not in line:
            continue
        oid, val = line.split(" = ", 1)
        oid = oid.strip()
        # numeric form: keep only the dotted tail after the last '::' or '.'
        tail = oid.rsplit("::", 1)[-1]
        nums = [p for p in tail.split(".") if p.isdigit()]
        if len(nums) < 2:
            continue
        # the row index is the last numeric component; column is before it,
        # unless the symbolic form puts the column name in the tail.
        col = idx = None
        if len(nums) >= 2 and ("." + ".".join(nums)).endswith("." + nums[-1]):
            idx = int(nums[-1])
            col = int(nums[-2]) if len(nums) >= 2 else None
        if col is None or idx is None:
            continue
        # When the walk was scoped to one table, column.index are the last
        # two numeric components in numeric output; symbolic output keeps
        # the column name, handled by the caller-specific parsers below.
        rows.setdefault(idx, {})[col] = _snmp_value(val)
    return rows


def parse_cpu_load(text):
    """Average hrProcessorLoad values from -Oqv or full snmpwalk output."""
    vals = []
    for line in text.splitlines():
        v = _snmp_value(line.rsplit(" = ", 1)[-1]) if " = " in line else line.strip()
        if v.isdigit():
            vals.append(int(v))
    return round(sum(vals) / len(vals)) if vals else None


def _mem_dict(total_bytes, avail_bytes):
    if not total_bytes or avail_bytes is None or avail_bytes > total_bytes:
        return None
    used = total_bytes - avail_bytes
    return {"used_gb": round(used / 1e9, 1), "total_gb": round(total_bytes / 1e9, 1),
            "pct": round(used / total_bytes * 100, 1)}


def parse_ucd_memory(text):
    """UCD-SNMP memTotalReal (.2021.4.5.0) / memAvailReal (.2021.4.6.0), in KB."""
    total = avail = None
    for line in text.splitlines():
        if " = " not in line:
            continue
        oid, val = line.split(" = ", 1)
        v = _snmp_value(val)
        if not v.isdigit():
            continue
        if oid.rstrip().endswith(".4.5.0") or "memTotalReal" in oid:
            total = int(v) * 1024
        elif oid.rstrip().endswith(".4.6.0") or "memAvailReal" in oid:
            avail = int(v) * 1024
    return _mem_dict(total, avail)


def parse_qnap_memory(text):
    """QNAP systemTotalMemEX (.1.3.2.0) / systemFreeMemEX (.1.3.3.0), bytes."""
    total = free = None
    for line in text.splitlines():
        if " = " not in line:
            continue
        oid, val = line.split(" = ", 1)
        v = _snmp_value(val)
        if not v.isdigit():
            continue
        if oid.rstrip().endswith(".1.3.2.0") or "systemTotalMem" in oid:
            total = int(v)
        elif oid.rstrip().endswith(".1.3.3.0") or "systemFreeMem" in oid:
            free = int(v)
    return _mem_dict(total, free)


def _volume(name, used_bytes, total_bytes):
    if not total_bytes or used_bytes is None or used_bytes < 0:
        return None
    return {"name": name, "used_tb": round(used_bytes / 1e12, 2),
            "total_tb": round(total_bytes / 1e12, 2),
            "pct": round(used_bytes / total_bytes * 100, 1)}


def parse_synology_volumes(text):
    """Synology volume table: col 2 name, col 4 free bytes, col 5 total bytes."""
    volumes = []
    for v in parse_snmp_table(text, OID_SYNOLOGY_VOL).values():
        name = v.get(2, "")
        if not name.startswith("Volume"):
            continue
        try:
            total = int(v.get(5, 0)); used = total - int(v.get(4, 0))
        except ValueError:
            continue
        vol = _volume(name, used, total)
        if vol:
            volumes.append(vol)
    return sorted(volumes, key=lambda x: x["name"])


def parse_hr_storage(text):
    """HOST-RESOURCES hrStorageTable: 2 type, 3 descr, 4 alloc units,
    5 size (units), 6 used (units). Real filesystems only."""
    volumes = []
    seen = set()
    for v in parse_snmp_table(text, OID_HR_STORAGE).values():
        descr = (v.get(3) or "").strip()
        stype = (v.get(2) or "").strip()
        try:
            units = int(v.get(4, 0)); size = int(v.get(5, 0)); used = int(v.get(6, 0))
        except ValueError:
            continue
        if not descr or not units or not size or descr in seen:
            continue
        low = descr.lower()
        if any(s in low for s in _HR_STORAGE_SKIP_DESCR):
            continue
        if descr.startswith(_HR_STORAGE_SKIP_PREFIX):
            continue
        if stype and stype not in _HR_STORAGE_KEEP_TYPES and not descr.startswith("/"):
            continue
        seen.add(descr)
        vol = _volume(descr, used * units, size * units)
        if vol:
            volumes.append(vol)
    return sorted(volumes, key=lambda x: x["name"])


_SIZE_UNITS = {"B": 1, "KB": 1e3, "MB": 1e6, "GB": 1e9, "TB": 1e12, "PB": 1e15,
               "KIB": 1024, "MIB": 1024 ** 2, "GIB": 1024 ** 3, "TIB": 1024 ** 4}


def parse_size_bytes(s):
    """Parse a byte count or a human size like '3.61 TB' / '500 GB'."""
    if s is None:
        return None
    s = str(s).strip().strip('"')
    m = re.match(r"^([\d.,]+)\s*([A-Za-z]{0,3})$", s)
    if not m:
        return None
    try:
        num = float(m.group(1).replace(",", ""))
    except ValueError:
        return None
    unit = m.group(2).upper()
    if not unit:
        return int(num)
    mult = _SIZE_UNITS.get(unit)
    return int(num * mult) if mult else None


def parse_qnap_volumes(text):
    """QNAP volume tables: col 2 descr, col 4 total, col 5 free.
    Works for systemVolumeTable (human-size strings) and the EX table
    (byte counters)."""
    volumes = []
    for v in parse_snmp_table(text, OID_QNAP_VOL).values():
        total = parse_size_bytes(v.get(4))
        free = parse_size_bytes(v.get(5))
        if not total or free is None:
            continue
        name = (v.get(2) or "Volume").strip().strip("[]") or "Volume"
        vol = _volume(name, total - free, total)
        if vol:
            volumes.append(vol)
    return sorted(volumes, key=lambda x: x["name"])


def snmp_walk(ip, oid, qv=False):
    cmd = ["snmpwalk", "-v2c", "-c", SNMP_COMMUNITY, "-On", "-t", "2", "-r", "0"]
    if qv:
        cmd.append("-Oqv")
    cmd += [ip, oid]
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=6).stdout
    except Exception:
        return ""


def nas_stats(ip, profile="synology"):
    """NAS stats via SNMP per nas_profile: CPU, memory (when available),
    and per-volume usage. Returns None when nothing could be read."""
    if profile not in NAS_PROFILES:
        profile = "synology"
    try:
        cpu = parse_cpu_load(snmp_walk(ip, OID_HR_CPU, qv=True))
        if cpu is None and profile == "qnap":
            cpu = parse_cpu_load(snmp_walk(ip, OID_QNAP_CPU, qv=True))
        mem = parse_ucd_memory(snmp_walk(ip, OID_UCD_MEM))
        if mem is None and profile == "qnap":
            mem = parse_qnap_memory(snmp_walk(ip, OID_QNAP_MEM))
        if profile == "synology":
            volumes = parse_synology_volumes(snmp_walk(ip, OID_SYNOLOGY_VOL))
        elif profile == "qnap":
            volumes = parse_qnap_volumes(snmp_walk(ip, OID_QNAP_VOL_EX))
            if not volumes:
                volumes = parse_qnap_volumes(snmp_walk(ip, OID_QNAP_VOL))
            if not volumes:
                volumes = parse_hr_storage(snmp_walk(ip, OID_HR_STORAGE))
        else:  # truenas, unraid, omv, asustor, generic
            volumes = parse_hr_storage(snmp_walk(ip, OID_HR_STORAGE))
        if cpu is None and mem is None and not volumes:
            return None
        return {"cpu": cpu, "mem": mem, "volumes": volumes, "profile": profile}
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
                "nas_profile": dev.get("nas_profile", "synology") if dev.get("type") == "nas" else "",
                "nas": nas_stats(dev["ip"], dev.get("nas_profile", "synology")) if (feat("nas_snmp") and dev.get("type") == "nas" and on) else None,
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




# ---------------- Projects tab ----------------
# Reads a dated "info backup" folder produced by your own project-collection
# workflow: <info_dir>/YYYY-MM-DD/readme.md (one table), one zip per project,
# and readme.pdf. The newest dated folder is used automatically.
#
# readme.md table columns:
#   | Path | Project | Description | Repo | Commit | Zip | Size | [Fetched] |
# Project may be a Markdown link (used as the archive URL). Fetched is an
# optional YYYY-MM-DD "last fetched" date; without it, the date comes from
# <clones_dir>/<path>/.git/FETCH_HEAD when clones_dir is configured.

_proj_cache = {"mtime": None, "data": None}


def _latest_info_dir():
    info_dir = PROJECTS_CFG.get("info_dir")
    if not info_dir:
        return None
    base = pathlib.Path(info_dir)
    if not base.is_absolute():
        base = BASE / base
    if (base / "readme.md").exists():
        return base
    dated = sorted([d for d in base.glob("????-??-??") if d.is_dir()], reverse=True)
    return dated[0] if dated else None


def _size_to_bytes(txt):
    m = re.match(r"([0-9.]+)\s*([KMGT]?)", str(txt).strip(), re.I)
    if not m:
        return 0
    mult = {"": 1, "K": 1e3, "M": 1e6, "G": 1e9, "T": 1e12}[m.group(2).upper()]
    return float(m.group(1)) * mult


def _fmt_bytes(n):
    for unit, div in (("T", 1e12), ("G", 1e9), ("M", 1e6), ("K", 1e3)):
        if n >= div:
            v = n / div
            return f"{v:.1f}{unit}" if v < 10 else f"{v:.0f}{unit}"
    return f"{n:.0f}B"


def parse_projects_readme(text):
    """Pure parser: readme.md text -> (rows, total_str)."""
    rows = []
    total = None
    m = re.search(r"Total:\s*([0-9.]+\s*[KMGT]?)", text)
    if m:
        total = m.group(1).replace(" ", "")
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|") or line.count("|") < 8:
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 7 or cells[0] in ("Path", "---") or set(cells[0]) <= set("-: "):
            continue
        path = cells[0].strip("`")
        if not path or path == "Path":
            continue
        folder = path.rsplit("/", 1)[0] if "/" in path else "."
        name = path.rsplit("/", 1)[-1]
        arch = None
        lm = re.match(r"\[(.*?)\]\((.*?)\)", cells[1])
        if lm:
            name, arch = lm.group(1), lm.group(2)
        repo = cells[3].strip("`")
        repo = repo.replace("https://github.com/", "").rstrip("/")
        if repo in ("-", "local", ""):
            repo = ""
        rows.append(dict(path=path, folder=folder, name=name, arch=arch,
                         desc=cells[2], repo=repo, commit=cells[4].strip("`"),
                         zip=cells[5].strip("`"), size=cells[6],
                         fetched=cells[7] if len(cells) > 7 else ""))
    if total is None:
        total = _fmt_bytes(sum(_size_to_bytes(r["size"]) for r in rows))
    return rows, total


def projects_data():
    d = _latest_info_dir()
    if d is None:
        return dict(date="", total="0", count=0, folders=[], projects=[])
    readme = d / "readme.md"
    try:
        mtime = readme.stat().st_mtime
    except OSError:
        return dict(date="", total="0", count=0, folders=[], projects=[])
    if _proj_cache["data"] is not None and _proj_cache["mtime"] == mtime:
        return _proj_cache["data"]
    rows, total = parse_projects_readme(readme.read_text(errors="replace"))
    clones_dir = PROJECTS_CFG.get("clones_dir")
    if clones_dir:
        cbase = pathlib.Path(os.path.expanduser(clones_dir))
        for r in rows:
            if r["fetched"]:
                continue
            for cand in (cbase / r["path"] / ".git" / "FETCH_HEAD",
                         cbase / r["path"] / ".git", cbase / r["path"]):
                if cand.exists():
                    r["fetched"] = _time.strftime("%Y-%m-%d", _time.localtime(cand.stat().st_mtime))
                    break
    folders = sorted({r["folder"] for r in rows})
    data = dict(date=d.name, total=total, count=len(rows), folders=folders, projects=rows)
    _proj_cache["mtime"] = mtime
    _proj_cache["data"] = data
    return data


# ---------------- Personal projects (GitLab / GitHub) ----------------
# Optional. Configure projects.personal in config.json:
#   gitlab_url        e.g. "http://192.168.1.50" (your self-hosted GitLab)
#   gitlab_token_file path to a file containing a personal access token
#   github_user       your GitHub username (public repos, no token needed)
#   demo_file         JSON file with example items (used instead of live APIs)
# The GitLab token stays on the server; archives of private GitLab projects
# are proxied through /personal/gitlab/<id> so the browser needs no token.

_personal_cache = {"ts": 0, "data": None}


def _personal_demo():
    demo = PERSONAL_CFG.get("demo_file")
    if not demo:
        return None
    p = pathlib.Path(demo)
    if not p.is_absolute():
        p = BASE / p
    if not p.exists():
        return None
    data = json.loads(p.read_text())
    items = data.get("items", data) if isinstance(data, dict) else data
    return dict(items=items, errors=[])


def personal_data():
    demo = _personal_demo()
    if demo is not None:
        return demo
    now = _time.time()
    if _personal_cache["data"] is not None and now - _personal_cache["ts"] < 600:
        return _personal_cache["data"]
    import urllib.request
    items, errors = [], []
    gl_url = (PERSONAL_CFG.get("gitlab_url") or "").rstrip("/")
    if gl_url:
        try:
            token = pathlib.Path(os.path.expanduser(
                PERSONAL_CFG.get("gitlab_token_file", "~/.gitlab-token"))).read_text().strip()
            req = urllib.request.Request(
                gl_url + "/api/v4/projects?membership=true&per_page=100&order_by=last_activity_at&sort=desc",
                headers={"PRIVATE-TOKEN": token})
            with urllib.request.urlopen(req, timeout=10) as r:
                gl = json.loads(r.read())
            for p in gl:
                items.append(dict(
                    source="GitLab", id=p["id"], name=p["name"],
                    ns=p["namespace"]["path"], path=p["path_with_namespace"],
                    desc=p.get("description") or "", web=p["web_url"],
                    branch=p.get("default_branch") or "main",
                    date=(p.get("last_activity_at") or "")[:10]))
        except Exception as e:
            errors.append(f"GitLab: {type(e).__name__}")
    gh_user = PERSONAL_CFG.get("github_user")
    if gh_user:
        try:
            req = urllib.request.Request(
                f"https://api.github.com/users/{gh_user}/repos?per_page=100&sort=pushed",
                headers={"User-Agent": "home-lab-status",
                         "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(req, timeout=10) as r:
                gh = json.loads(r.read())
            for p in gh:
                items.append(dict(
                    source="GitHub", id=p["id"], name=p["name"],
                    ns=p["owner"]["login"], path=p["full_name"],
                    desc=p.get("description") or "", web=p["html_url"],
                    branch=p.get("default_branch") or "main",
                    date=(p.get("pushed_at") or "")[:10]))
        except Exception as e:
            errors.append(f"GitHub: {type(e).__name__}")
    data = dict(items=items, errors=errors)
    if items:
        _personal_cache["data"] = data
        _personal_cache["ts"] = now
    return data


def gitlab_archive(pid):
    """Fetch a GitLab project archive zip using the server-side token."""
    import urllib.request
    gl_url = (PERSONAL_CFG.get("gitlab_url") or "").rstrip("/")
    token = pathlib.Path(os.path.expanduser(
        PERSONAL_CFG.get("gitlab_token_file", "~/.gitlab-token"))).read_text().strip()
    req = urllib.request.Request(
        f"{gl_url}/api/v4/projects/{pid}/repository/archive.zip",
        headers={"PRIVATE-TOKEN": token})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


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
                                  po.get("command") or PROFILE_POWEROFF_DEFAULTS.get(dev.get("nas_profile", "synology"), "poweroff")])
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
        if self.path == "/api/projects" and feat("projects_tab"):
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.end_headers(); self.wfile.write(json.dumps(projects_data(), ensure_ascii=False).encode()); return
        if self.path == "/api/personal" and feat("projects_tab") and feat("personal_projects"):
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.end_headers(); self.wfile.write(json.dumps(personal_data(), ensure_ascii=False).encode()); return
        if self.path.startswith("/personal/gitlab/") and feat("projects_tab") and feat("personal_projects"):
            pid = self.path.rsplit("/", 1)[-1].split("?")[0]
            if pid.isdigit() and not _personal_demo():
                try:
                    data = gitlab_archive(pid)
                    self.send_response(200); self.send_header("Content-Type", "application/zip")
                    self.send_header("Content-Disposition", f'attachment; filename="gitlab-project-{pid}.zip"')
                    self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data); return
                except Exception:
                    self.send_response(502); self.end_headers(); self.wfile.write(b"archive fetch failed"); return
            self.send_response(404); self.end_headers(); return
        if self.path.startswith("/info/") and feat("projects_tab"):
            name = pathlib.PurePosixPath(unquote(self.path[len("/info/"):]).split("?")[0]).name
            if not name.lower().endswith((".zip", ".md", ".pdf")):
                self.send_response(404); self.end_headers(); return
            d = _latest_info_dir()
            f = (d / name) if d else None
            if not f or not f.is_file():
                self.send_response(404); self.end_headers(); return
            ctype = "application/zip" if name.lower().endswith(".zip") else ("application/pdf" if name.lower().endswith(".pdf") else "text/markdown; charset=utf-8")
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(f.stat().st_size))
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
            self.end_headers()
            with open(f, "rb") as fh:
                shutil.copyfileobj(fh, self.wfile, 1024 * 256)
            return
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
