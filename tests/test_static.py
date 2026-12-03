"""Static checks: packaging metadata, docs/CLI consistency, privacy
rules, and that every shipped script at least compiles/parses.
These run anywhere — no desktop, systemd, or Qt required.
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_COMMANDS = ["today", "week", "month", "year", "all", "info", "export",
                     "report", "goal", "heatmap", "json", "history-json",
                     "panel", "genmon", "pause", "resume", "toggle", "status"]


class TestStatic(unittest.TestCase):
    def test_kde_metadata_valid_and_consistent(self):
        meta_path = ROOT / "widgets/kde/org.chandan.localwordcounter/metadata.json"
        meta = json.loads(meta_path.read_text())
        self.assertEqual(meta["KPlugin"]["Id"], "org.chandan.localwordcounter")
        self.assertEqual(meta["KPlugin"]["Id"], meta_path.parent.name)
        # Widget version tracks the CHANGELOG release (2.1 <-> 2.1.0)
        changelog = (ROOT / "CHANGELOG.md").read_text()
        m = re.search(r"## \[(\d+)\.(\d+)\.(\d+)\]", changelog)
        self.assertIsNotNone(m)
        self.assertEqual(meta["KPlugin"]["Version"], f"{m.group(1)}.{m.group(2)}")

    def test_qml_sanity(self):
        qml = (ROOT / "widgets/kde/org.chandan.localwordcounter/contents/ui/main.qml").read_text()
        self.assertIn("Plasma5Support", qml)
        self.assertIn("wordcount json", qml)
        self.assertNotIn("http://", qml)
        self.assertNotIn("https://", qml)
        self.assertEqual(qml.count("{"), qml.count("}"), "unbalanced braces in QML")

    def test_systemd_unit_resource_caps(self):
        unit = (ROOT / "systemd/local-wordcounter.service").read_text()
        for needle in ("MemoryMax=32M", "CPUQuota=5%", "Nice=10",
                       "Restart=on-failure", "local-wordcounter.py"):
            self.assertIn(needle, unit)

    def test_all_commands_documented_and_implemented(self):
        readme = (ROOT / "README.md").read_text()
        cli = (ROOT / "src/wordcount").read_text()
        for cmd in EXPECTED_COMMANDS:
            self.assertIn(cmd, cli, f"{cmd} missing from wordcount")
            self.assertIn(f"wordcount {cmd}", readme, f"{cmd} missing from README")

    def test_no_network_code_anywhere_in_src(self):
        for name in ("src/local-wordcounter.py", "src/wordcount"):
            text = (ROOT / name).read_text().lower()
            for needle in ("socket", "urllib", "requests", "curl", "wget"):
                self.assertNotIn(needle, text, f"{needle} found in {name}")

    def test_scripts_executable_and_parse(self):
        # Shebang check rather than X_OK: API-based pushes (e.g. the
        # GitHub MCP push_files used for the initial publish) do not
        # preserve file modes, so entry points are invoked via bash
        # and must not depend on the executable bit.
        for name in ("install.sh", "uninstall.sh", "scripts/install-widgets.sh", "src/wordcount"):
            first = (ROOT / name).read_text().splitlines()[0]
            self.assertTrue(first.startswith("#!"), f"{name} missing shebang")
        for name in ("src/local-wordcounter.py", "benchmarks/bench.py",
                     "tests/test_counter.py", "tests/test_edge_cases.py",
                     "tests/test_integration.py", "tests/test_static.py"):
            compile((ROOT / name).read_text(), name, "exec")  # raises on syntax error

    def test_license_and_gitignore(self):
        license_text = (ROOT / "LICENSE").read_text()
        self.assertIn("MIT License", license_text)
        self.assertIn("Chandan Shakya", license_text)
        gitignore = (ROOT / ".gitignore").read_text()
        self.assertIn("__pycache__/", gitignore)


if __name__ == "__main__":
    unittest.main()
