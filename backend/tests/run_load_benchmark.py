"""Controlled local load benchmark against an isolated uvicorn instance."""
import os
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests


def run_level(base_url: str, concurrency: int, requests_per_worker: int = 10) -> dict:
    latencies_ms: list[float] = []
    errors = 0

    def worker(_idx: int):
        nonlocal errors
        sess = requests.Session()
        local_lats = []
        for _ in range(requests_per_worker):
            t0 = time.perf_counter()
            try:
                r = sess.get(f"{base_url}/api/v1/pricing", timeout=5)
                if r.status_code != 200:
                    errors += 1
            except Exception:
                errors += 1
            local_lats.append((time.perf_counter() - t0) * 1000.0)
        return local_lats

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = [pool.submit(worker, i) for i in range(concurrency)]
        for f in as_completed(futures):
            latencies_ms.extend(f.result())
    elapsed = time.perf_counter() - t_start

    latencies_ms.sort()
    total = len(latencies_ms)
    p50 = statistics.median(latencies_ms) if latencies_ms else 0.0
    p95 = latencies_ms[int(0.95 * total) - 1] if total else 0.0
    return {
        "concurrency": concurrency,
        "total_requests": total,
        "errors": errors,
        "error_rate_pct": round((errors / total) * 100, 2) if total else 0.0,
        "rps": round(total / elapsed, 2) if elapsed > 0 else 0.0,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
    }


def main():
    tmp_dir = tempfile.mkdtemp(prefix="marginly_load_")
    env = os.environ.copy()
    env["SECRET_KEY"] = "load-test-secret-key-at-least-32-chars-long"
    env["DATABASE_URL"] = f"sqlite:///{os.path.join(tmp_dir, 'load.db')}"
    env["STORAGE_TYPE"] = "local"
    env["UPLOAD_DIR"] = os.path.join(tmp_dir, "uploads")

    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8765"],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base_url = "http://127.0.0.1:8765"
    try:
        for _ in range(30):
            try:
                if requests.get(f"{base_url}/health", timeout=1).status_code == 200:
                    break
            except Exception:
                time.sleep(0.3)

        for conc in (10, 25, 50, 100):
            res = run_level(base_url, conc, requests_per_worker=5)
            print(f"CONCURRENCY={res['concurrency']} TOTAL={res['total_requests']} RPS={res['rps']} P50={res['p50_ms']}ms P95={res['p95_ms']}ms ERR={res['error_rate_pct']}%")
    finally:
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    main()
