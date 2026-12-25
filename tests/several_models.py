"""Checks that several services share the memory budget in models.yaml.

    services/asr/.venv/bin/python tests/several_models.py

Starts a second gateway on port 9393 with the real models.yaml plus stand-in services that
hold no model. The ASR service is started but transcribes nothing, so its model stays unloaded.
"""

import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
GATEWAY = "http://127.0.0.1:9393"
STAND_INS = {"small": 600, "medium": 700, "large": 1500}  # declared MB


class StandIn(http.server.BaseHTTPRequestHandler):
    """GET /work/N answers after N seconds; any other path answers at once."""

    def do_GET(self):
        if self.path.startswith("/work/"):
            time.sleep(float(self.path.split("/")[2]))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"done")

    def log_message(self, *_):
        pass


def config(services):
    merged = yaml.safe_load((ROOT / "models.yaml").read_text())
    merged["startPort"] = 5850  # the everyday gateway uses 5800 and up
    for name, memory in services.items():
        merged["models"][name] = {
            "cmd": f"{sys.executable} {__file__} serve ${{PORT}}",
            "checkEndpoint": "/",
            "capacities": {"memory_mb": memory},
        }
    return yaml.safe_dump(merged)


def get(path):
    with urllib.request.urlopen(GATEWAY + path, timeout=60) as response:
        return response.read()


def running():
    return {
        m["model"]
        for m in json.loads(get("/running"))["running"]
        if m["state"] == "ready"
    }


def expect(what, actual, expected):
    print("ok  " if actual == expected else "FAIL", what, "->", actual)
    if actual != expected:
        raise SystemExit(1)


def in_background(path):
    result = {}

    def work():
        result["body"] = get(path)
        result["at"] = time.monotonic()

    thread = threading.Thread(target=work)
    thread.start()
    return thread, result


def check():
    get("/upstream/asr/")
    get("/upstream/small/")
    expect(
        "ASR (1400) and small (600) fit and run at once", running(), {"asr", "small"}
    )

    get("/upstream/medium/")
    expect(
        "medium (700) does not fit: idle ASR is stopped", running(), {"small", "medium"}
    )

    busy, small = in_background("/upstream/small/work/6")
    time.sleep(1)
    get("/upstream/asr/")
    expect(
        "ASR needs room: idle medium is stopped, busy small stays",
        running(),
        {"asr", "small"},
    )
    expect("small was still working at that moment", busy.is_alive(), True)

    started = time.monotonic()
    get("/upstream/large/")
    ready = time.monotonic()
    busy.join()
    expect("large (1500) waited for busy small to finish", ready >= small["at"], True)
    expect("small's request was not cut off", small["body"], b"done")
    expect("large then runs alone", running(), {"large"})
    print(f"     large waited {ready - started:.1f} s")


def main():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, "models.yaml")
        gateway = [os.path.expanduser("~/.local/bin/llama-swap"), "-config", str(path)]

        path.write_text(config({"too-big": 2049}))
        refused = subprocess.run([*gateway, "-validate"], cwd=ROOT, capture_output=True)
        expect(
            "a service that declares 2049 MB is refused", refused.returncode != 0, True
        )

        path.write_text(config(STAND_INS))
        process = subprocess.Popen(
            [*gateway, "-listen", "127.0.0.1:9393"], cwd=ROOT, stdout=subprocess.DEVNULL
        )
        try:
            for _ in range(50):
                try:
                    get("/health")
                    break
                except OSError:
                    time.sleep(0.1)
            check()
        finally:
            process.terminate()
            process.wait()


if __name__ == "__main__":
    if sys.argv[1:2] == ["serve"]:
        address = ("127.0.0.1", int(sys.argv[2]))
        http.server.ThreadingHTTPServer(address, StandIn).serve_forever()
    else:
        main()
