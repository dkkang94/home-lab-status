"""Tests for the Projects tab parser and personal-projects demo data.

Run: python3 -m pytest tests/test_projects.py   (or plain python3)
"""
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

spec = importlib.util.spec_from_file_location("hls_server", ROOT / "server.py")
srv = importlib.util.module_from_spec(spec)
sys.modules["hls_server"] = srv
spec.loader.exec_module(srv)


SAMPLE = """# Project info backup 2026-01-15

Projects: 3 · Folders: 2 · Total: 12M

| Path | Project | Description | Repo | Commit | Zip | Size | Fetched |
|---|---|---|---|---|---|---|---|
| `web-tools/atlas-notes` | [atlas-notes](https://github.com/example-labs/atlas-notes/archive/refs/heads/main.zip) | Notes app. | `example-labs/atlas-notes` | `a1b2c3d` | `atlas-notes_2026-01-15.zip` | 4.2M | 2026-01-14 |
| `web-tools/pixel-forge` | [pixel-forge](https://github.com/example-labs/pixel-forge/archive/refs/heads/main.zip) | Image editor. | `example-labs/pixel-forge` | `e4f5a6b` | `pixel-forge_2026-01-15.zip` | 6M | 2026-01-12 |
| `solo-tool` | solo-tool | Local only tool. | local | `0a1b2c3` | `solo-tool_2026-01-15.zip` | 1.8M | 2025-12-01 |
"""

SAMPLE_7COL = """| Path | Project | Description | Repo | Commit | Zip | Size |
|---|---|---|---|---|---|---|
| `utils/csv-mender` | [csv-mender](https://github.com/example-labs/csv-mender/archive/refs/heads/main.zip) | CSV fixer. | `example-labs/csv-mender` | `5f6a7b8` | `csv-mender_2026-01-15.zip` | 640K |
"""


def test_parse_eight_columns():
    rows, total = srv.parse_projects_readme(SAMPLE)
    assert total == "12M"
    assert len(rows) == 3
    a = rows[0]
    assert a["folder"] == "web-tools" and a["name"] == "atlas-notes"
    assert a["arch"].endswith("main.zip")
    assert a["repo"] == "example-labs/atlas-notes"
    assert a["fetched"] == "2026-01-14"
    assert rows[2]["folder"] == "." and rows[2]["repo"] == "" and rows[2]["arch"] is None


def test_parse_seven_columns_no_fetched():
    rows, total = srv.parse_projects_readme(SAMPLE_7COL)
    assert len(rows) == 1
    assert rows[0]["fetched"] == ""
    assert total == "640K"  # summed fallback


def test_size_helpers():
    assert srv._size_to_bytes("1.5M") == 1.5e6
    assert srv._size_to_bytes("640K") == 640e3
    assert srv._fmt_bytes(96e6) == "96M"
    assert srv._fmt_bytes(4.2e6) == "4.2M"


def _use_demo_config():
    demo = json.loads((ROOT / "config.demo.json").read_text())
    srv.PROJECTS_CFG = demo["projects"]
    srv.PERSONAL_CFG = demo["projects"]["personal"]
    srv._proj_cache["mtime"] = None
    srv._proj_cache["data"] = None


def test_demo_projects_data():
    _use_demo_config()
    d = srv.projects_data()
    assert d["date"] == "2026-01-15"
    assert d["count"] == 14
    assert set(d["folders"]) == {"web-tools", "homelab", "ai-experiments", "utilities"}
    for r in d["projects"]:
        assert r["fetched"], r
        assert (ROOT / "demo/projects-info/2026-01-15" / r["zip"]).exists(), r["zip"]


def test_demo_personal_data():
    _use_demo_config()
    d = srv.personal_data()
    assert d["errors"] == []
    assert len(d["items"]) == 7
    sources = {i["source"] for i in d["items"]}
    assert sources == {"GitLab", "GitHub"}
    for i in d["items"]:
        assert "example" in i["web"] or "demo-user" in i["web"]


def test_demo_configs_are_fictional():
    demo = json.loads((ROOT / "config.demo.json").read_text())
    assert demo["projects"]["personal"]["demo_file"] == "demo/personal-demo.json"
    text = (ROOT / "demo/projects-info/2026-01-15/readme.md").read_text()
    assert "fictional" in text


if __name__ == "__main__":
    test_parse_eight_columns()
    test_parse_seven_columns_no_fetched()
    test_size_helpers()
    test_demo_projects_data()
    test_demo_personal_data()
    test_demo_configs_are_fictional()
    print("test_projects: all passed")
