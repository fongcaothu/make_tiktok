#!/usr/bin/env python3
"""Small reverse proxy that marks Cloudflare traffic as public WebUI traffic."""

import argparse
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


HOP_BY_HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "proxy-connection",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
}


class ProxyHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    upstream_host = "127.0.0.1"
    upstream_port = 8799

    def handle(self):
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, fmt, *args):
        print(f"{self.client_address[0]} - {fmt % args}", flush=True)

    def _proxy(self):
        length = int(self.headers.get("Content-Length", "0") or 0)
        conn = http.client.HTTPConnection(
            self.upstream_host, self.upstream_port, timeout=3600
        )
        try:
            conn.putrequest(self.command, self.path, skip_host=True)
            conn.putheader("Host", f"{self.upstream_host}:{self.upstream_port}")
            conn.putheader("X-Public-WebUI", "1")
            conn.putheader("X-Forwarded-Host", self.headers.get("Host", ""))
            for key, value in self.headers.items():
                if key.lower() not in HOP_BY_HOP | {
                    "host", "authorization", "x-public-webui", "x-forwarded-host"
                }:
                    conn.putheader(key, value)
            conn.endheaders()

            remaining = length
            while remaining:
                chunk = self.rfile.read(min(1024 * 1024, remaining))
                if not chunk:
                    break
                conn.send(chunk)
                remaining -= len(chunk)

            response = conn.getresponse()
            self.send_response(response.status, response.reason)
            for key, value in response.getheaders():
                if key.lower() not in HOP_BY_HOP:
                    self.send_header(key, value)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "same-origin")
            self.end_headers()

            if self.command != "HEAD":
                while True:
                    chunk = response.read(256 * 1024)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            conn.close()

    do_GET = _proxy
    do_HEAD = _proxy
    do_POST = _proxy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8800)
    parser.add_argument("--upstream-host", default="127.0.0.1")
    parser.add_argument("--upstream-port", type=int, default=8799)
    args = parser.parse_args()
    ProxyHandler.upstream_host = args.upstream_host
    ProxyHandler.upstream_port = args.upstream_port

    server = ThreadingHTTPServer(("127.0.0.1", args.port), ProxyHandler)
    print(
        f"Public proxy -> http://127.0.0.1:{args.port} "
        f"(upstream {args.upstream_host}:{args.upstream_port})",
        flush=True,
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
