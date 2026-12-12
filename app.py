import json
import os
import time
import threading

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import urlopen
from pathlib import Path

URL = "https://hj-gpt-trading.onrender.com/api/prices"

lock = threading.Lock()
cache = {"status": "OFFLINE", "prices": {}}
last = -float("inf")


def prices():
    global cache, last

    with lock:
        if time.monotonic() - last >= 5:
            try:
                with urlopen(URL, timeout=10) as r:
                    data = json.load(r)

                if (
                    not isinstance(data, dict)
                    or data.get("status") != "CONNECTED"
                    or not isinstance(data.get("prices"), dict)
                ):
                    raise ValueError("Unavailable")

                cache = {
                    "status": "CONNECTED",
                    "prices": data["prices"]
                }

            except Exception:
                cache = {
                    "status": "OFFLINE",
                    "prices": {}
                }

            finally:
                last = time.monotonic()

        return cache


class Handler(BaseHTTPRequestHandler):

    def do_GET(self):

        if self.path == "/api/prices":
            body = json.dumps(prices()).encode()
            typ = "application/json"

        elif self.path == "/":
            body = Path(__file__).with_name(
                "index.html"
            ).read_bytes()

            typ = "text/html; charset=utf-8"

        else:
            self.send_error(404)
            return

        self.send_response(200)
        self.send_header("Content-Type", typ)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":

    ThreadingHTTPServer(
        (
            "0.0.0.0",
            int(os.getenv("PORT", "10000"))
        ),
        Handler
    ).serve_forever()
