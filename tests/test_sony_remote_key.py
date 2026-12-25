"""The remote's page must not hand out the TV's Pre-Shared Key to the rest of the network."""
import argparse
import importlib.util
import pathlib
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "tools" / "sony-remote.py"
spec = importlib.util.spec_from_file_location("sony_remote", SCRIPT)
remote = importlib.util.module_from_spec(spec)
spec.loader.exec_module(remote)

HOST, KEY = "192.0.2.10", "secret-key-123"


class PageKey(unittest.TestCase):
    def page(self, lan):
        command = remote.start_command(HOST, KEY, argparse.Namespace(lan=lan, port=8765))
        server = ThreadingHTTPServer(("127.0.0.1", 0), remote.make_handler(remote.Tv(HOST, KEY), lan, command))
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(f"http://127.0.0.1:{server.server_address[1]}/", timeout=5) as resp:
                return resp.read().decode()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()

    def test_lan_page_leaves_the_key_out(self):
        page = self.page(lan=True)
        self.assertFalse(KEY in page, "the page shows the key")
        self.assertTrue("--lan" in page)

    def test_local_page_keeps_the_whole_command(self):
        self.assertTrue(f"TV_PSK={KEY}" in self.page(lan=False))


if __name__ == "__main__":
    unittest.main()
