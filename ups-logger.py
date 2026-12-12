#!/usr/bin/env python3
"""Log UPS load once a minute to data/ups-usage.csv.

Reads ups.load from a NUT server and estimates watts as
load% x nominal_watts (many UPS units do not report real watts).
Rates come from config.json; cost columns are estimates.
Python 3 standard library only.
"""
import csv, json, os, socket, time, pathlib
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

BASE = pathlib.Path(__file__).resolve().parent


def load_config():
    for name in ("config.json", "config.example.json"):
        p = BASE / name
        if p.exists():
            return json.loads(p.read_text())
    raise SystemExit("config.json not found (copy config.example.json)")


CFG = load_config()
UPS = CFG.get("ups", {})
RATES = CFG.get("rates", {})
DATA_DIR = BASE / CFG.get("data_dir", "data")
DATA_DIR.mkdir(exist_ok=True)
CSV = DATA_DIR / "ups-usage.csv"


def read_load():
    sk = socket.create_connection((UPS["host"], UPS.get("port", 3493)), timeout=4)
    f = sk.makefile("rwb", buffering=0)
    f.write(("GET VAR %s ups.load\n" % UPS.get("name", "ups")).encode())
    line = f.readline().decode().strip()
    sk.close()
    return float(line.split(" ", 3)[3].strip('"'))


def tou_rate(t):
    summer = t.month in RATES.get("summer_months", [6, 7, 8, 9])
    h = t.hour
    if RATES.get("peak_start", 16) <= h < RATES.get("peak_end", 21):
        return RATES.get("peak_summer", 0.0) if summer else RATES.get("peak_winter", 0.0)
    if h in RATES.get("part_peak_hours", [15, 21, 22, 23]):
        return RATES.get("part_peak_summer", 0.0) if summer else RATES.get("part_peak_winter", 0.0)
    return RATES.get("off_peak", 0.0)


def main():
    tz = ZoneInfo(CFG.get("timezone", "UTC"))
    nominal = UPS.get("nominal_watts", 1000)
    while True:
        try:
            load = read_load()
            watts = load * nominal / 100.0
            new = not CSV.exists()
            with open(CSV, "a", newline="") as fh:
                w = csv.writer(fh)
                if new:
                    w.writerow(["timestamp_utc", "load_pct", "watts_est", "rate_usd_kwh", "cost_usd"])
                now = datetime.now(timezone.utc)
                r = tou_rate(now.astimezone(tz))
                w.writerow([now.isoformat(), load, watts, r, round(watts / 60000.0 * r, 6)])
        except Exception as e:
            print("log failed:", e, flush=True)
        time.sleep(60)


if __name__ == "__main__":
    main()
