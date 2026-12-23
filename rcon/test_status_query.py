"""Tests for the status query (stdlib only): python3 -m unittest discover rcon"""

import os
import socket
import subprocess
import sys
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import send_status_query  # noqa: E402

GOOD = b"\xff\xff\xff\xff\x01statusResponse\n\\sv_hostname\\t\\mapname\\dm/mohdm1\n"


def fake_server(reply):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))

    def run():
        sock.settimeout(5)
        try:
            _, addr = sock.recvfrom(1024)
            if reply is not None:
                sock.sendto(reply, addr)
        except OSError:
            pass
        finally:
            sock.close()

    threading.Thread(target=run, daemon=True).start()
    return sock.getsockname()[1]


def run_script(*args, env=None):
    return subprocess.run(
        [sys.executable, os.path.join(HERE, "rcon-status-minimal.py"), *args],
        capture_output=True,
        text=True,
        env={**os.environ, **(env or {})},
        cwd=HERE,
    )


class StatusQueryTest(unittest.TestCase):
    def test_valid_response(self):
        port = fake_server(GOOD)
        self.assertEqual(send_status_query("127.0.0.1", port, timeout=2), GOOD)

    def test_invalid_response_raises(self):
        port = fake_server(b"\xff\xff\xff\xffgarbage")
        with self.assertRaises(ConnectionError):
            send_status_query("127.0.0.1", port, timeout=2)

    def test_timeout_raises(self):
        port = fake_server(None)
        with self.assertRaises(ConnectionError):
            send_status_query("127.0.0.1", port, timeout=0.2)

    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            send_status_query("127.0.0.1", 1, attempts=0)


class QuietModeTest(unittest.TestCase):
    def test_quiet_success_is_silent(self):
        port = fake_server(GOOD)
        r = run_script("127.0.0.1", "--port", str(port), "--quiet", "--timeout", "2")
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_quiet_failure_exits_nonzero(self):
        port = fake_server(b"nope")
        r = run_script("127.0.0.1", "--port", str(port), "--quiet", "--timeout", "2")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Failed to get server status", r.stderr)

    def test_malformed_body_fails(self):
        port = fake_server(b"\xff\xff\xff\xff\x01statusResponse\nGARBAGE")
        for extra in ([], ["--quiet"]):
            r = run_script("127.0.0.1", "--port", str(port), "--timeout", "2", *extra)
            self.assertEqual(r.returncode, 1)
            port = fake_server(b"\xff\xff\xff\xff\x01statusResponse\nGARBAGE")

    def test_bad_env_port_is_a_clean_error(self):
        r = run_script("127.0.0.1", "--quiet", env={"RCON_PORT": "abc"})
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)


class StatusScriptTest(unittest.TestCase):
    def test_bad_env_port_is_a_clean_error(self):
        r = subprocess.run(
            [sys.executable, os.path.join(HERE, "rcon-status.py"), "127.0.0.1"],
            capture_output=True,
            text=True,
            env={**os.environ, "RCON_PORT": "abc"},
            cwd=HERE,
        )
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("Traceback", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
