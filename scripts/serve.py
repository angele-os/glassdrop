#!/usr/bin/env python3
"""Open the demo on this computer: python3 scripts/serve.py [--port 8000] [--open] [--folder _site] [--report] [--phone]

--report  opens the device report: it measures every recipe on the device and writes a text to copy
--phone   lets the devices of the same network open the page, as long as the script runs. Without it, only this computer can.
Sends the security headers that a real server should send. Standard library only.
"""
import argparse
import functools
import pathlib
import socket
import webbrowser

from browser import ROOT, QuietHandler
import http.server

HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
    "Cache-Control": "no-cache",
}


# the demo, the modules it uses and the device report: nothing else of the repository can be opened, above all from a phone
ALLOWED = ("site/", "demo/", "skills/glassdrop/lib/", "skills/glassdrop/recipes/", "skills/glassdrop/scenes/", "tests/browser/")


class Handler(QuietHandler):
    home = False                        # in the repository, the home page is in site/; online, it is at the root

    def translate_path(self, path):
        if self.home and path.lstrip("/").split("/")[0].split("?")[0] not in ("demo", "skills", "tests"):
            path = "/site/" + path.lstrip("/")
        return super().translate_path(path)

    def end_headers(self):
        for name, value in HEADERS.items():
            self.send_header(name, value)
        super().end_headers()


def address_on_the_network():
    """the address of this computer on its own network (nothing is sent: a UDP socket only chooses a route)"""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 9))              # scan: allow, address reserved for documentation (RFC 5737)
        except OSError:
            raise SystemExit("This computer is not connected to a network.")
        return probe.getsockname()[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--open", action="store_true", help="open the browser")
    parser.add_argument("--folder", default=str(ROOT))
    parser.add_argument("--report", action="store_true", help="open the device report instead of the demo")
    parser.add_argument("--phone", action="store_true", help="let other devices of the network open it")
    options = parser.parse_args()
    folder = pathlib.Path(options.folder).resolve()
    if folder == pathlib.Path.home() or folder in pathlib.Path.home().parents:
        parser.error("this folder holds everything you own: choose the one of the site")
    Handler.allowed, Handler.home = (ALLOWED, True) if folder == ROOT else (("",), False)
    host = address_on_the_network() if options.phone else "127.0.0.1"
    try:
        server = http.server.ThreadingHTTPServer((host, options.port), functools.partial(Handler, directory=str(folder)))
    except OSError:
        raise SystemExit(f"Port {options.port} is already used. Try: python3 scripts/serve.py --port {options.port + 1}")
    address = f"http://{host}:{server.server_port}/{'tests/browser/harness.html#report' if options.report else ''}"
    print(f"{'Report' if options.report else 'Demo'}: {address}\nStop with Ctrl+C.")
    if options.phone:
        print("Anyone on this network can open the demo and the report until you stop. The rest of the folder stays closed.")
    if options.open:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
