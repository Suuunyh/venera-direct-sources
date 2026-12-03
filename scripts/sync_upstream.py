#!/usr/bin/env python3
"""Sync Venera comic sources from their upstream repositories.

Reads scripts/upstream.json (file -> upstream raw URL), downloads each
upstream file, and replaces the local copy only when the content actually
changed (SHA-256 comparison). The version field in index.json is refreshed
from the `version = "x.y.z"` line inside each updated JS file.

Safety rules:
- A failed download (network error, 404, ...) never deletes or corrupts the
  local copy; the file is skipped and reported.
- Files present upstream but not listed in upstream.json are never added
  automatically (adding a source needs a human to decide whether it works
  without a proxy in China).
- Files listed here but removed upstream are kept as-is and reported.
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPSTREAM_MANIFEST = os.path.join(ROOT, "scripts", "upstream.json")
INDEX_PATH = os.path.join(ROOT, "index.json")

VERSION_RE = re.compile(r"""version\s*=\s*["']([^"']+)["']""")
HEADERS = {"User-Agent": "venera-direct-sources-sync/1.0"}


def fetch(url, retries=2):
    last_exc = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as resp:
                if resp.status != 200:
                    raise urllib.error.HTTPError(url, resp.status, "bad status", None, None)
                return resp.read()
        except Exception as exc:  # noqa: BLE001 - report and retry/skip
            last_exc = exc
            if attempt < retries:
                time.sleep(2)
    raise last_exc


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    with open(UPSTREAM_MANIFEST, encoding="utf-8") as f:
        manifest = json.load(f)
    with open(INDEX_PATH, encoding="utf-8") as f:
        index = json.load(f)
    by_file = {entry["fileName"]: entry for entry in index}

    updated, unchanged, skipped, missing_upstream = [], [], [], []

    for item in manifest["sources"]:
        filename = item["file"]
        url = item["upstream"]
        local_path = os.path.join(ROOT, filename)
        try:
            remote = fetch(url)
        except Exception as exc:  # noqa: BLE001
            skipped.append((filename, f"{type(exc).__name__}: {exc}"))
            print(f"SKIP {filename}: {exc}")
            continue
        if not os.path.exists(local_path):
            missing_upstream.append(filename)
            print(f"MISSING locally (not auto-added): {filename}")
            continue
        with open(local_path, "rb") as f:
            local = f.read()
        if sha256(local) == sha256(remote):
            unchanged.append(filename)
            continue
        with open(local_path, "wb") as f:
            f.write(remote)
        entry = by_file.get(filename)
        new_version = None
        if entry is not None:
            m = VERSION_RE.search(remote.decode("utf-8", errors="ignore"))
            if m:
                new_version = m.group(1)
                entry["version"] = new_version
        updated.append((filename, new_version))
        print(f"UPDATE {filename} -> version {new_version}")

    if updated:
        with open(INDEX_PATH, "w", encoding="utf-8") as f:
            json.dump(index, f, ensure_ascii=False, indent=2)
            f.write("\n")

    print(f"\nSummary: {len(updated)} updated, {len(unchanged)} unchanged, "
          f"{len(skipped)} skipped, {len(missing_upstream)} missing-locally.")
    for filename, _version in updated:
        print(f"  updated: {filename}")
    for filename, reason in skipped:
        print(f"  skipped: {filename} ({reason})")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write("## Upstream sync\n\n")
            f.write(f"- Updated: {len(updated)}\n- Unchanged: {len(unchanged)}\n"
                    f"- Skipped (fetch failed): {len(skipped)}\n")
            for filename, version in updated:
                f.write(f"- `{filename}` -> {version}\n")
            for filename, reason in skipped:
                f.write(f"- skipped `{filename}`: {reason}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
