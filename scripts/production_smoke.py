#!/usr/bin/env python3
"""Safe read-only production smoke check for Marginly."""
import re
import sys
import requests

ENDPOINTS = [
    "https://marginly.edunexus.workers.dev/",
    "https://marginly-lmkl.onrender.com/health",
    "https://marginly-lmkl.onrender.com/health/live",
    "https://marginly-lmkl.onrender.com/health/ready",
    "https://marginly-lmkl.onrender.com/api/v1/pricing",
    "https://marginly-lmkl.onrender.com/api/v1/resources",
    "https://marginly-lmkl.onrender.com/api/v1/growth/packages",
    "https://marginly-lmkl.onrender.com/api/v1/feature-flags",
]


def main() -> int:
    failed = 0
    for url in ENDPOINTS:
        try:
            r = requests.get(url, headers={"Origin": "https://marginly.edunexus.workers.dev"}, timeout=20)
            ok = r.status_code == 200
            print(f"[{'PASS' if ok else 'FAIL'}] {r.status_code} {url}")
            if not ok:
                failed += 1
        except Exception as exc:
            print(f"[FAIL] {url} -> {exc}")
            failed += 1

    # Check Cloudflare bundle & CORS preflight & auth/file gates
    try:
        fe = requests.get("https://marginly.edunexus.workers.dev/", timeout=15)
        m = re.search(r'/assets/[^"\']+\.js', fe.text)
        if m:
            js = requests.get("https://marginly.edunexus.workers.dev" + m.group(0), timeout=15).text
            idx = js.find("marginly-lmkl")
            snippet = js[max(0, idx - 50):idx + 90] if idx >= 0 else "NOT_FOUND"
            print(f"[INFO] CF bundle={m.group(0)} snippet={snippet!r}")
        opt = requests.options(
            "https://marginly-lmkl.onrender.com/api/v1/auth/register",
            headers={
                "Origin": "https://marginly.edunexus.workers.dev",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
            timeout=15,
        )
        acao = opt.headers.get("Access-Control-Allow-Origin")
        print(f"[{'PASS' if opt.status_code == 200 and acao == 'https://marginly.edunexus.workers.dev' else 'FAIL'}] CORS OPTIONS {opt.status_code} ACAO={acao}")
        auth_res = requests.get("https://marginly-lmkl.onrender.com/api/v1/auth/me", timeout=15)
        print(f"[{'PASS' if auth_res.status_code == 401 else 'FAIL'}] Auth Gate /auth/me -> {auth_res.status_code}")
        file_res = requests.get("https://marginly-lmkl.onrender.com/api/v1/files/download/1?token=invalid", timeout=15)
        print(f"[{'PASS' if file_res.status_code == 403 else 'FAIL'}] File Gate /files/download/1 -> {file_res.status_code}")
    except Exception as exc:
        print(f"[FAIL] Extended smoke checks -> {exc}")
        failed += 1

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
