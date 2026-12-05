#!/usr/bin/env python3
"""openvps-log-rotate: rotate and compress big log files. Pure Python 3.

Usage: python3 log_rotate.py [--max-mb N] [--keep N] [--dry-run] file [file ...]
If a file is bigger than --max-mb (default 50), it is copied to file.1.gz,
older copies shift to .2.gz, .3.gz ... (up to --keep, default 5), and the
original is truncated in place so running services keep writing to it.
"""
import argparse
import gzip
import os
import shutil
import sys


def rotate(path, keep, dry):
    oldest = "%s.%d.gz" % (path, keep)
    if os.path.exists(oldest) and not dry:
        os.remove(oldest)
    for i in range(keep - 1, 0, -1):
        src, dst = "%s.%d.gz" % (path, i), "%s.%d.gz" % (path, i + 1)
        if os.path.exists(src) and not dry:
            os.rename(src, dst)
    if dry:
        return
    with open(path, "rb") as f, gzip.open(path + ".1.gz", "wb") as g:
        shutil.copyfileobj(f, g)
    with open(path, "r+b") as f:
        f.truncate(0)


def main():
    ap = argparse.ArgumentParser(description="Rotate big log files")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--max-mb", type=float, default=50)
    ap.add_argument("--keep", type=int, default=5)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    bad = 0
    for p in a.files:
        try:
            mb = os.path.getsize(p) / 1048576.0
            if mb > a.max_mb:
                rotate(p, max(a.keep, 1), a.dry_run)
                print("%s %s (%.1f MB)" % ("WOULD ROTATE" if a.dry_run else "ROTATED", p, mb))
            else:
                print("SKIP %s (%.1f MB)" % (p, mb))
        except OSError as e:
            bad += 1
            print("FAIL %s %s" % (p, type(e).__name__))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
