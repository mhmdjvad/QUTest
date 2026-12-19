import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]

class CliIntegrationTests(unittest.TestCase):
    def call_cli(self, *args):
        env = os.environ.copy()
        env['PYTHONPATH'] = str(ROOT / 'tests') + os.pathsep + env.get('PYTHONPATH', '')
        return subprocess.run([sys.executable, str(ROOT / 'src' / 'main.py'), *args],
                              cwd=ROOT, env=env, text=True, capture_output=True)

    def test_pass_and_fail_fixtures_through_cli(self):
        for fixture, status, code in [('pass.mini', 'PASS: addition passes', 0),
                                      ('fail.mini', 'FAIL: addition fails', 1)]:
            with self.subTest(fixture=fixture):
                result = self.call_cli('--run', '--runtime', 'contract_runtime',
                                       str(ROOT / 'examples' / fixture))
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertIn(status, result.stdout)

    def test_runtime_is_required_and_errors_are_distinct(self):
        missing = self.call_cli('--run', str(ROOT / 'examples' / 'pass.mini'))
        self.assertEqual(missing.returncode, 2)
        self.assertIn('no interpreter is bundled', missing.stderr)
        broken = self.call_cli('--run', '--runtime', 'nonexistent_runtime',
                               str(ROOT / 'examples' / 'pass.mini'))
        self.assertEqual(broken.returncode, 2)
        self.assertIn('Execution error', broken.stderr)

if __name__ == '__main__':
    unittest.main()
