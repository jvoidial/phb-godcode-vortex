import io
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from phbclient.__main__ import main
from phbclient.client import MeshClient
from phbclient.doctor import _http_ok, doctor
from phbnet.transport import HttpTransport
from phbnet.urlsafe import require_http_url

ROOT = Path(__file__).resolve().parents[1]


class UrlSafetyTests(unittest.TestCase):
    def test_accepts_http_and_https(self):
        self.assertEqual(require_http_url("http://127.0.0.1:7070"), "http://127.0.0.1:7070")
        self.assertEqual(require_http_url("https://example.com"), "https://example.com")

    def test_rejects_other_schemes(self):
        for url in ("file:///etc/passwd", "javascript:alert(1)", "127.0.0.1:7070"):
            with self.assertRaises(ValueError):
                require_http_url(url)

    def test_transport_rejects_file_peer(self):
        with self.assertRaises(ValueError):
            HttpTransport(["file:///etc/passwd"])

    def test_client_rejects_file_base(self):
        with self.assertRaises(ValueError):
            MeshClient("file:///etc/passwd")

    def test_doctor_rejects_file_url(self):
        ok, _ = _http_ok("file:///etc/passwd", 1)
        self.assertFalse(ok)

    def test_cli_reports_invalid_base(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--url", "file:///etc/passwd", "health"])
        self.assertEqual(code, 1)
        self.assertIn("error:", out.getvalue())

    def test_doctor_reports_invalid_base(self):
        report = doctor("file:///etc/passwd")
        self.assertFalse(report["ok"])
        self.assertEqual(report["checks"][0]["check"], "mesh.client")

    def test_transport_rejects_discovered_file_peer(self):
        transport = HttpTransport(["http://127.0.0.1:1"])
        with self.assertRaises(ValueError):
            transport._get("file:///tmp/review-peer/phb/peers")

    def test_urlsafe_does_not_load_signing_dependencies(self):
        code = "import sys, phbnet.urlsafe; assert 'phbnet.wire' not in sys.modules"
        subprocess.run([sys.executable, "-c", code], cwd=ROOT, check=True)


if __name__ == "__main__":
    unittest.main()
