import unittest

from phbclient.client import MeshClient
from phbclient.doctor import _http_ok
from phbnet.transport import HttpTransport
from phbnet.urlsafe import require_http_url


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


if __name__ == "__main__":
    unittest.main()
