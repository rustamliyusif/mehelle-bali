import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WIDE = "/hexes?bbox=48.8,39.6,50.7,40.7&zoom=9"
CITY = "/hexes?bbox=49.80,40.36,49.96,40.44&zoom=13"
MIX = [WIDE, CITY, "/score?lat=40.38&lon=49.85", "/search?q=xirdalan"]


def memory(pid: int) -> dict:
    v = {k: int(x.split()[0]) / 1024 for k, _, x in (ln.partition(":") for ln in Path(f"/proc/{pid}/status").read_text().splitlines()) if k in ("VmRSS", "VmHWM")}
    return {"rss_mb": round(v["VmRSS"]), "peak_mb": round(v["VmHWM"])}


def measure(data_dir: str) -> dict:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "api.main:app", "--port", str(port), "--log-level", "error"],
                         cwd=ROOT, env={**os.environ, "DATA_DIR": data_dir})

    def get(path: str, gz: bool = True) -> tuple[float, int]:
        t = time.time()
        req = urllib.request.Request(base + path, headers={"Accept-Encoding": "gzip"} if gz else {})
        with urllib.request.urlopen(req, timeout=60) as r:
            return time.time() - t, len(r.read())

    try:
        t0 = time.time()
        while True:
            try:
                get("/health")
                break
            except OSError:
                if p.poll() is not None or time.time() - t0 > 90:
                    raise SystemExit("API işə düşmədi")
                time.sleep(0.3)
        out = {"start_s": round(time.time() - t0, 1), "start": memory(p.pid)}
        for name, path in (("wide", WIDE), ("city", CITY)):
            r = [get(path) for _ in range(3)]
            out[name] = {"ms": round(min(x[0] for x in r) * 1000), "gzip_kb": round(r[0][1] / 1024)}
        with ThreadPoolExecutor(24) as ex:
            list(ex.map(get, MIX * 24))
            list(ex.map(lambda u: get(u, False), [WIDE, CITY] * 12))
        out["load"] = memory(p.pid)
        return out
    finally:
        p.terminate()
        p.wait()


if __name__ == "__main__":
    print(json.dumps(measure(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "data" / "processed"))))
