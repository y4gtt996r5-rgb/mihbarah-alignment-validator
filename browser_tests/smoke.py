# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Ahmad Fauzan
"""Exercise the local Pages app with ChromeDriver and the Python standard library."""

import json
import socket
import subprocess
import tempfile
import threading
import time
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener


ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"


def wait_for(condition, description):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.1)
    raise AssertionError(f"Timed out waiting for {description}")


@contextmanager
def chrome(downloads):
    """Start an isolated W3C WebDriver session without a client dependency."""
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        port = sock.getsockname()[1]
    base = f"http://{HOST}:{port}"
    client = build_opener(ProxyHandler({}))

    def request(method, path, data=None):
        body = None if data is None else json.dumps(data).encode()
        req = Request(base + path, body, {"Content-Type": "application/json"}, method=method)
        try:
            with client.open(req, timeout=30) as response:
                return json.load(response)["value"]
        except HTTPError as error:
            raise RuntimeError(error.read().decode()) from error

    def ready():
        if driver.poll() is not None:
            raise RuntimeError("ChromeDriver stopped during startup")
        try:
            return request("GET", "/status")["ready"]
        except URLError:
            return False

    options = {
        "args": ["--headless=new", "--disable-background-networking", "--no-first-run",
                 "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"],
        "mobileEmulation": {"deviceMetrics": {"width": 390, "height": 844, "pixelRatio": 1.0}},
        "prefs": {"download.default_directory": str(downloads), "download.prompt_for_download": False},
    }
    driver = subprocess.Popen(["chromedriver", f"--port={port}"])
    try:
        wait_for(ready, "ChromeDriver")
        caps = {"browserName": "chrome", "goog:chromeOptions": options}
        session = request("POST", "/session", {"capabilities": {"alwaysMatch": caps}})
        prefix = "/session/" + session["sessionId"]
        try:
            yield lambda path, **data: request("POST", prefix + path, data)
        finally:
            request("DELETE", prefix)
    finally:
        driver.terminate()
        try:
            driver.wait(timeout=5)
        except subprocess.TimeoutExpired:
            driver.kill()
            driver.wait()


def exercise(post, url, downloads):
    def js(expression):
        return post("/execute/sync", script="return " + expression, args=[])

    def element(selector):
        result = post("/element", using="css selector", value=selector)
        return "/element/" + result["element-6066-11e4-a52e-4f735466cecf"]

    def click(selector):
        post(element(selector) + "/click")

    def expect_results(count):
        wait_for(lambda: js("!document.querySelector('#results').hidden"), "results panel")
        assert js("document.querySelectorAll('#findings details').length") == count
        if count:
            assert js("document.querySelector('#findings summary').textContent.includes('7')")
        else:
            assert js("!!document.querySelector('#findings .empty')")
        assert js("document.documentElement.scrollWidth <= 390"), "Horizontal overflow"

    post("/url", url=url)
    assert js("window.innerWidth === 390 && document.documentElement.scrollWidth <= 390")
    click("#sample")
    expect_results(3)
    click("#compare button")
    expect_results(0)

    click("#clear")
    post(element("#file") + "/value", text=str(ROOT / "examples" / "shifted.csv"))
    click("#run")
    expect_results(3)
    click("#exportJson")
    path = downloads / "mihbarah-hasil.json"
    wait_for(path.is_file, "downloaded report")
    report = json.loads(path.read_text(encoding="utf-8-sig"))
    assert report["batas"][0]["sinyal"] == "angka ← 7"
    assert "records" not in report

    click("#clear")
    click("#pasteTab")
    post(element("#arabic") + "/value", text="نص ٧.")
    post(element("#indonesian") + "/value", text="Teks 7.")
    click("#run")
    expect_results(0)


def main():
    serve = partial(SimpleHTTPRequestHandler, directory=str(ROOT / "docs"))
    with ThreadingHTTPServer((HOST, 0), serve) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as folder, chrome(Path(folder)) as post:
                exercise(post, f"http://{HOST}:{server.server_port}/", Path(folder))
        finally:
            server.shutdown()
            thread.join()
    print("Browser smoke test passed")


if __name__ == "__main__":
    main()
