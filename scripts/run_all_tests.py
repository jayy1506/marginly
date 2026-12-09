#!/usr/bin/env python3
"""One-command full-stack test orchestrator for Marginly."""
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_DIR = os.path.join(ROOT, "reports")


def run_step(name: str, cmd: list[str], cwd: str) -> dict:
    print(f"\n=== [{name}] ===")
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=cwd, shell=(os.name == "nt"))
    dur = round(time.perf_counter() - t0, 2)
    status = "PASSED" if proc.returncode == 0 else "FAILED"
    print(f"=== [{name}] {status} ({dur}s, exit={proc.returncode}) ===")
    return {"name": name, "status": status, "returncode": proc.returncode, "duration_sec": dur}


def main() -> int:
    os.makedirs(REPORTS_DIR, exist_ok=True)
    results = []
    results.append(run_step("validate_environment", [sys.executable, "scripts/validate_environment.py"], ROOT))
    results.append(
        run_step(
            "backend_pytest",
            [sys.executable, "-m", "pytest", "-v", "--cov=app", "--cov-report=json:../reports/coverage.json", "--junitxml=../reports/junit.xml", "tests"],
            os.path.join(ROOT, "backend"),
        )
    )
    results.append(run_step("frontend_vitest", ["npm", "test"], os.path.join(ROOT, "frontend")))
    results.append(run_step("frontend_build", ["npm", "run", "build"], os.path.join(ROOT, "frontend")))
    if "--smoke" in sys.argv:
        results.append(run_step("production_smoke", [sys.executable, "scripts/production_smoke.py"], ROOT))

    summary = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "stages": results,
        "all_passed": all(r["returncode"] == 0 for r in results),
    }
    with open(os.path.join(REPORTS_DIR, "test-results.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return 0 if summary["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
