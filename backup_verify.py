#!/usr/bin/env python3
"""openvps-backup-verify: check that your backups are fresh, non-empty and readable.

Pure Python 3, no dependencies.

Usage: python3 backup_verify.py --dir /var/backups [--pattern '*.tar.gz']
       [--max-age-hours 26] [--min-size 1M] [--check-integrity] [--json]

Finds the newest file in the directory that matches the pattern, then checks
its age, its size, and (with --check-integrity) that gzip / tar / tar.gz / zip
files can actually be read. Exit code 0 means the newest backup passed every
check, 1 means at least one check failed.
"""
import argparse
import fnmatch
import gzip
import json
import os
import sys
import tarfile
import time
import zipfile

SUFFIX = {"k": 1024, "m": 1024 ** 2, "g": 1024 ** 3, "t": 1024 ** 4}


def parse_size(text):
    """'1M' -> 1048576, '512' -> 512."""
    t = str(text).strip().lower().rstrip("b")
    if t and t[-1] in SUFFIX:
        return int(float(t[:-1]) * SUFFIX[t[-1]])
    return int(float(t))


def human(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return ("%d %s" % (n, unit)) if unit == "B" else ("%.1f %s" % (n, unit))
        n /= 1024.0


def find_files(root, pattern):
    found = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for fn in filenames:
            if not fnmatch.fnmatch(fn, pattern):
                continue
            path = os.path.join(dirpath, fn)
            try:
                st = os.stat(path)
            except OSError:
                continue
            found.append({"path": path, "mtime": st.st_mtime, "size": st.st_size})
    found.sort(key=lambda f: f["mtime"], reverse=True)
    return found


def check_integrity(path):
    name = path.lower()
    try:
        if name.endswith((".tar.gz", ".tgz")):
            with tarfile.open(path, "r:gz") as t:
                return True, "%d entries" % sum(1 for _ in t)
        if name.endswith(".tar"):
            with tarfile.open(path, "r:") as t:
                return True, "%d entries" % sum(1 for _ in t)
        if name.endswith(".zip"):
            with zipfile.ZipFile(path) as z:
                bad = z.testzip()
                if bad:
                    return False, "corrupt member: %s" % bad
                return True, "%d members" % len(z.namelist())
        if name.endswith(".gz"):
            total = 0
            with gzip.open(path, "rb") as f:
                while True:
                    chunk = f.read(1 << 20)
                    if not chunk:
                        break
                    total += len(chunk)
            return True, "%s decompressed" % human(total)
        return True, "not checked (unknown format)"
    except Exception as e:  # corrupt archives raise many different errors
        return False, "%s: %s" % (type(e).__name__, e)


def main():
    ap = argparse.ArgumentParser(description="Check that backups are fresh, non-empty and readable")
    ap.add_argument("--dir", required=True, help="directory to scan (recursive)")
    ap.add_argument("--pattern", default="*", help="filename glob, default '*'")
    ap.add_argument("--max-age-hours", type=float, default=26.0,
                    help="fail if the newest backup is older than this, default 26")
    ap.add_argument("--min-size", default="0", help="fail if smaller than this, e.g. 1M")
    ap.add_argument("--check-integrity", action="store_true",
                    help="open the newest archive and read it")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    a = ap.parse_args()

    if not os.path.isdir(a.dir):
        print("FAIL %s is not a directory" % a.dir)
        return 1

    files = find_files(a.dir, a.pattern)
    checks = []
    newest = None

    if not files:
        checks.append({"check": "found", "ok": False,
                       "detail": "no file matching %r under %s" % (a.pattern, a.dir)})
    else:
        newest = files[0]
        checks.append({"check": "found", "ok": True,
                       "detail": "%d file(s) matching %r" % (len(files), a.pattern)})
        age_h = (time.time() - newest["mtime"]) / 3600.0
        checks.append({"check": "age", "ok": age_h <= a.max_age_hours,
                       "detail": "%.1f h old (limit %.1f h)" % (age_h, a.max_age_hours)})
        min_size = parse_size(a.min_size)
        checks.append({"check": "size", "ok": newest["size"] >= min_size,
                       "detail": "%s (minimum %s)" % (human(newest["size"]), human(min_size))})
        if a.check_integrity:
            ok, detail = check_integrity(newest["path"])
            checks.append({"check": "integrity", "ok": ok, "detail": detail})

    ok = all(c["ok"] for c in checks)

    if a.json:
        print(json.dumps({
            "dir": a.dir,
            "pattern": a.pattern,
            "newest": None if newest is None else {
                "path": newest["path"],
                "size": newest["size"],
                "age_hours": round((time.time() - newest["mtime"]) / 3600.0, 2),
            },
            "checks": checks,
            "ok": ok,
        }, indent=2))
    else:
        print("backup-verify: %s  pattern %r" % (a.dir, a.pattern))
        if newest is not None:
            print("NEWEST  %s  %s  %.1fh old" % (newest["path"], human(newest["size"]),
                                                 (time.time() - newest["mtime"]) / 3600.0))
        for c in checks:
            print("%-7s %-10s %s" % ("PASS" if c["ok"] else "FAIL", c["check"], c["detail"]))
        print("RESULT  %s" % ("OK" if ok else "PROBLEM"))

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
