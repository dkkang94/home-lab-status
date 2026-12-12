"""Unit tests for the NAS SNMP parsers in server.py.

Run from the project root:  python3 -m unittest discover -s tests -v
All samples are fictional snmpwalk output (numeric OIDs, as produced with
snmpwalk -On).
"""
import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("hls_server", ROOT / "server.py")
srv = importlib.util.module_from_spec(spec)
sys.modules["hls_server"] = srv
spec.loader.exec_module(srv)

CPU_QV = "12\n18\n9\n15\n"

SYNOLOGY_WALK = """\
iso.3.6.1.4.1.6574.3.1.1.1.1 = INTEGER: 1
iso.3.6.1.4.1.6574.3.1.1.2.1 = STRING: "Volume 1"
iso.3.6.1.4.1.6574.3.1.1.3.1 = STRING: "/volume1"
iso.3.6.1.4.1.6574.3.1.1.4.1 = Counter64: 1050000000000
iso.3.6.1.4.1.6574.3.1.1.5.1 = Counter64: 5230000000000
iso.3.6.1.4.1.6574.3.1.1.2.2 = STRING: "Volume 2"
iso.3.6.1.4.1.6574.3.1.1.4.2 = Counter64: 17090000000
iso.3.6.1.4.1.6574.3.1.1.5.2 = Counter64: 7850000000000
iso.3.6.1.4.1.6574.3.1.1.2.3 = STRING: "System"
iso.3.6.1.4.1.6574.3.1.1.4.3 = Counter64: 100
iso.3.6.1.4.1.6574.3.1.1.5.3 = Counter64: 200
"""

# hrStorageTable: col2 type, col3 descr, col4 alloc units, col5 size, col6 used
HR_STORAGE_WALK = """\
iso.3.6.1.2.1.25.2.3.1.1.31 = INTEGER: 31
iso.3.6.1.2.1.25.2.3.1.2.31 = OID: iso.3.6.1.2.1.25.2.1.4
iso.3.6.1.2.1.25.2.3.1.3.31 = STRING: /
iso.3.6.1.2.1.25.2.3.1.4.31 = INTEGER: 4096
iso.3.6.1.2.1.25.2.3.1.5.31 = INTEGER: 122070312
iso.3.6.1.2.1.25.2.3.1.6.31 = INTEGER: 61035156
iso.3.6.1.2.1.25.2.3.1.2.32 = OID: iso.3.6.1.2.1.25.2.1.4
iso.3.6.1.2.1.25.2.3.1.3.32 = STRING: /mnt/tank
iso.3.6.1.2.1.25.2.3.1.4.32 = INTEGER: 1024
iso.3.6.1.2.1.25.2.3.1.5.32 = INTEGER: 7812500000
iso.3.6.1.2.1.25.2.3.1.6.32 = INTEGER: 3906250000
iso.3.6.1.2.1.25.2.3.1.2.1 = OID: iso.3.6.1.2.1.25.2.1.2
iso.3.6.1.2.1.25.2.3.1.3.1 = STRING: Physical memory
iso.3.6.1.2.1.25.2.3.1.4.1 = INTEGER: 1024
iso.3.6.1.2.1.25.2.3.1.5.1 = INTEGER: 16384000
iso.3.6.1.2.1.25.2.3.1.6.1 = INTEGER: 8192000
iso.3.6.1.2.1.25.2.3.1.2.33 = OID: iso.3.6.1.2.1.25.2.1.4
iso.3.6.1.2.1.25.2.3.1.3.33 = STRING: /dev/loop0
iso.3.6.1.2.1.25.2.3.1.4.33 = INTEGER: 4096
iso.3.6.1.2.1.25.2.3.1.5.33 = INTEGER: 10000
iso.3.6.2.1.25.2.3.1.6.33 = INTEGER: 9000
iso.3.6.1.2.1.25.2.3.1.2.34 = OID: iso.3.6.1.2.1.25.2.1.4
iso.3.6.1.2.1.25.2.3.1.3.34 = STRING: /run
iso.3.6.1.2.1.25.2.3.1.4.34 = INTEGER: 4096
iso.3.6.1.2.1.25.2.3.1.5.34 = INTEGER: 2000000
iso.3.6.1.2.1.25.2.3.1.6.34 = INTEGER: 1000
"""

UCD_MEM_WALK = """\
iso.3.6.1.4.1.2021.4.5.0 = INTEGER: 32768000
iso.3.6.1.4.1.2021.4.6.0 = INTEGER: 8192000
iso.3.6.1.4.1.2021.4.14.0 = INTEGER: 1000
"""

QNAP_EX_WALK = """\
iso.3.6.1.4.1.24681.1.3.17.1.1.1 = INTEGER: 1
iso.3.6.1.4.1.24681.1.3.17.1.2.1 = STRING: "DataVol1"
iso.3.6.1.4.1.24681.1.3.17.1.3.1 = STRING: "EXT4"
iso.3.6.1.4.1.24681.1.3.17.1.4.1 = Counter64: 8000000000000
iso.3.6.1.4.1.24681.1.3.17.1.5.1 = Counter64: 2000000000000
iso.3.6.1.4.1.24681.1.3.17.1.6.1 = STRING: "Ready"
"""

QNAP_LEGACY_WALK = """\
iso.3.6.1.4.1.24681.1.2.17.1.1.1 = INTEGER: 1
iso.3.6.1.4.1.24681.1.2.17.1.2.1 = STRING: "[RAID5 Disk Volume: Drive 1 2 3]"
iso.3.6.1.4.1.24681.1.2.17.1.3.1 = STRING: "EXT4"
iso.3.6.1.4.1.24681.1.2.17.1.4.1 = STRING: "3.61 TB"
iso.3.6.1.4.1.24681.1.2.17.1.5.1 = STRING: "3.01 TB"
iso.3.6.1.4.1.24681.1.2.17.1.6.1 = STRING: "Ready"
iso.3.6.1.4.1.24681.1.2.17.1.2.2 = STRING: "[RAID6 Disk Volume: Drive 4 5 6]"
iso.3.6.1.4.1.24681.1.2.17.1.4.2 = STRING: "12.62 TB"
iso.3.6.1.4.1.24681.1.2.17.1.5.2 = STRING: "10.04 TB"
"""

QNAP_MEM_WALK = """\
iso.3.6.1.4.1.24681.1.3.2.0 = Counter64: 16000000000
iso.3.6.1.4.1.24681.1.3.3.0 = Counter64: 4000000000
"""


class TestCpu(unittest.TestCase):
    def test_qv_average(self):
        self.assertEqual(srv.parse_cpu_load(CPU_QV), 14)  # (12+18+9+15)/4=13.5->14

    def test_empty(self):
        self.assertIsNone(srv.parse_cpu_load(""))
        self.assertIsNone(srv.parse_cpu_load("No Such Object available"))


class TestSynology(unittest.TestCase):
    def test_volumes(self):
        vols = srv.parse_synology_volumes(SYNOLOGY_WALK)
        self.assertEqual([v["name"] for v in vols], ["Volume 1", "Volume 2"])
        self.assertEqual(vols[0]["total_tb"], 5.23)
        self.assertEqual(vols[0]["used_tb"], 4.18)
        self.assertAlmostEqual(vols[0]["pct"], 79.9, places=1)
        self.assertAlmostEqual(vols[1]["pct"], 99.8, places=1)


class TestHrStorage(unittest.TestCase):
    def test_filters_and_math(self):
        vols = srv.parse_hr_storage(HR_STORAGE_WALK)
        names = [v["name"] for v in vols]
        self.assertEqual(names, ["/", "/mnt/tank"])  # memory, loop, /run filtered
        root = vols[0]
        self.assertEqual(root["total_tb"], 0.5)
        self.assertEqual(root["pct"], 50.0)
        tank = vols[1]
        self.assertEqual(tank["total_tb"], 8.0)
        self.assertEqual(tank["used_tb"], 4.0)


class TestMemory(unittest.TestCase):
    def test_ucd(self):
        mem = srv.parse_ucd_memory(UCD_MEM_WALK)
        self.assertEqual(mem["total_gb"], 33.6)   # 32768000 KB
        self.assertEqual(mem["pct"], 75.0)

    def test_ucd_missing(self):
        self.assertIsNone(srv.parse_ucd_memory(""))

    def test_qnap_mem(self):
        mem = srv.parse_qnap_memory(QNAP_MEM_WALK)
        self.assertEqual(mem["total_gb"], 16.0)
        self.assertEqual(mem["pct"], 75.0)


class TestQnap(unittest.TestCase):
    def test_ex_bytes(self):
        vols = srv.parse_qnap_volumes(QNAP_EX_WALK)
        self.assertEqual(len(vols), 1)
        self.assertEqual(vols[0]["name"], "DataVol1")
        self.assertEqual(vols[0]["total_tb"], 8.0)
        self.assertEqual(vols[0]["used_tb"], 6.0)
        self.assertEqual(vols[0]["pct"], 75.0)

    def test_legacy_human_sizes(self):
        vols = srv.parse_qnap_volumes(QNAP_LEGACY_WALK)
        self.assertEqual(len(vols), 2)
        self.assertEqual(vols[0]["total_tb"], 3.61)
        self.assertEqual(vols[0]["used_tb"], 0.6)
        self.assertEqual(vols[1]["total_tb"], 12.62)

    def test_size_parser(self):
        self.assertEqual(srv.parse_size_bytes("3.61 TB"), int(3.61e12))
        self.assertEqual(srv.parse_size_bytes("500 GB"), int(500e9))
        self.assertEqual(srv.parse_size_bytes("8000000000000"), 8000000000000)
        self.assertIsNone(srv.parse_size_bytes("Ready"))
        self.assertIsNone(srv.parse_size_bytes(None))


class TestProfiles(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(srv.PROFILE_POWEROFF_DEFAULTS["synology"], "sudo -n poweroff")
        self.assertEqual(srv.PROFILE_POWEROFF_DEFAULTS["truenas"], "sudo -n shutdown -p now")
        self.assertEqual(srv.PROFILE_POWEROFF_DEFAULTS["unraid"], "poweroff")
        self.assertEqual(srv.PROFILE_POWEROFF_DEFAULTS["qnap"], "sudo -n /sbin/poweroff")
        for p in srv.NAS_PROFILES:
            self.assertIn(p, srv.PROFILE_POWEROFF_DEFAULTS)


if __name__ == "__main__":
    unittest.main()
