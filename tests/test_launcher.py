import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCHER = os.path.join(ROOT, "scripts", "phb.py")


class LauncherTests(unittest.TestCase):
    def run_launcher(self, *args):
        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        return subprocess.run(
            [sys.executable, LAUNCHER, *args],
            cwd=os.path.dirname(ROOT),
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
        )

    def test_help_lists_commands(self):
        result = self.run_launcher("help")
        self.assertEqual(result.returncode, 0)
        for command in ("engine", "node", "client", "symbolic", "doctor", "test"):
            self.assertIn(command, result.stdout)

    def test_symbolic_describe(self):
        result = self.run_launcher("symbolic", "describe")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("phb-symbolic", result.stdout)

    def test_unknown_command(self):
        result = self.run_launcher("nope")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown command", result.stderr)


if __name__ == "__main__":
    unittest.main()
