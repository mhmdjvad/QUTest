from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CliIntegrationTests(unittest.TestCase):
    def call_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(ROOT / "src" / "main.py"), *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )

    def test_pass_and_fail_fixtures_through_cli(self):
        passed = self.call_cli("--run", str(ROOT / "examples" / "pass.mini"))
        self.assertEqual(passed.returncode, 0, passed.stderr)
        self.assertIn("PASS: addition passes", passed.stdout)

        failed = self.call_cli("--run", str(ROOT / "examples" / "fail.mini"))
        self.assertEqual(failed.returncode, 1, failed.stderr)
        self.assertIn("FAIL: addition fails", failed.stdout)
        self.assertIn("EXPECT at line 4, column 12: expected TRUE, actual FALSE", failed.stdout)

    def test_check_and_missing_file_errors(self):
        checked = self.call_cli("--check", str(ROOT / "examples" / "example_1.qut"))
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertIn("Semantic analysis passed", checked.stdout)

        missing = self.call_cli("--run", str(ROOT / "examples" / "does_not_exist.qut"))
        self.assertEqual(missing.returncode, 2)
        self.assertIn("FileNotFoundError", missing.stderr)
