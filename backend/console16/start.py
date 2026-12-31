"""Windows startup checks for the local integrated console."""
import argparse
import json
import msvcrt
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler

ROOT = Path(__file__).resolve().parents[2]
ADDRESS = ("127.0.0.1", 8016)
URL = "http://%s:%d" % ADDRESS
HTTP = build_opener(ProxyHandler({}))


def ready():
    try:
        with HTTP.open(URL + "/health", timeout=2) as response:
            if json.load(response).get("status") != "healthy":
                return False
        with HTTP.open(URL + "/", timeout=2) as response:
            if b"<title>RailOpt AI" not in response.read(16384):
                return False
        with HTTP.open(URL + "/api/v1/console/catalog", timeout=2):
            return False
    except HTTPError as error:
        error.close()
        return error.code == 401 and error.url == URL + "/api/v1/console/catalog"
    except (OSError, ValueError, AttributeError):
        return False


def built():
    dist = ROOT / "frontend/dist"
    index = dist / "index.html"
    if not index.is_file():
        return False
    assets = re.findall(r'(?:src|href)="/(assets/[^"]+)"', index.read_text("utf8"))
    return any(name.endswith(".js") for name in assets) and all(
        (dist / name).is_file() for name in assets
    )


def show(browser):
    print("RailOpt AI is ready at", URL)
    if browser:
        try:
            os.startfile(URL)
        except OSError:
            print("Open the address above in your browser.")


def wait_ready(browser):
    for _ in range(90):
        if ready():
            show(browser)
            return True
        time.sleep(1)
    print("Startup is taking longer than usual. Check the original window and", URL)
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--presentation", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    browser = args.presentation and not args.no_browser
    if ready():
        print("Using the existing server. Keep its original window open.")
        show(browser and not args.check)
        return 0
    if args.check:
        print("No healthy integrated server detected. Run Start RailOpt.cmd.")
        return 1
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError("Use the project's .venv312 Python 3.12 environment.")
    with (ROOT / "backend/.venv312/railopt.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            print("Another RailOpt launch is in progress. Waiting for it...")
            return 0 if wait_ready(browser) else 1
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                probe.bind(ADDRESS)
            except OSError as error:
                raise RuntimeError("Port 8016 unavailable. Check the existing server before retrying.") from error
        if not args.presentation or not built():
            npm = shutil.which("npm.cmd")
            if not npm:
                raise RuntimeError("Frontend build needs Node.js and npm. See README.md.")
            subprocess.run([npm, "run", "build"], cwd=ROOT / "frontend", check=True)
            if not built():
                raise RuntimeError("Frontend build is incomplete. Check frontend/dist.")
        print("Starting RailOpt AI. Keep this window open. Press Ctrl+C to stop.")
        from .launch import main as serve
        threading.Thread(target=wait_ready, args=(browser,), daemon=True).start()
        serve()
        return 0


if __name__ == "__main__":
    sys.exit(main())
