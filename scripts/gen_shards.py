#!/usr/bin/env python3
"""Enumerate OpenWrt package directories and split into balanced shards."""
import argparse
import hashlib
import json
import os
import re

EXCLUDE = {"base-files", "kernel", "toolchain", "linux-libc-headers", "libc", "libgcc"}
# GitHub SDK has no kernel build tree; llvm host-compile also exceeds 6h Actions limit
EXCLUDE_PKGS = {"feeds/video/llvm"}
HEAVY = (
    "rust", "golang", "llvm", "clang", "qt6", "qt5", "mariadb", "icu",
    "boost", "glib2", "node", "python3", "php", "gcc", "binutils",
)
OFFICIAL_FEEDS = {"luci", "routing", "telephony", "video"}
EXTRA_FEEDS = {"smpackage", "honk"}


def discover(root=".", scope="all"):
    pkg_root = os.path.join(root, "package")
    result = []
    candidates = [pkg_root]
    feeds_dir = os.path.join(pkg_root, "feeds")
    if os.path.isdir(feeds_dir):
        for feed in sorted(os.listdir(feeds_dir)):
            p = os.path.join(feeds_dir, feed)
            if os.path.isdir(p) or os.path.islink(p):
                candidates.append(p)
    seen = set()
    for base in candidates:
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            d = os.path.join(base, name)
            if name.startswith(".") or name in EXCLUDE:
                continue
            if not os.path.isdir(d) or not os.path.isfile(os.path.join(d, "Makefile")):
                continue
            rel = os.path.relpath(d, pkg_root).replace(os.sep, "/")
            if scope == "packages" and not rel.startswith("feeds/packages/"):
                continue
            if scope == "others":
                if rel.startswith("feeds/"):
                    feed = rel.split("/")[1]
                    if feed not in OFFICIAL_FEEDS:
                        continue
                elif "/" not in rel:
                    continue
            if scope == "extras":
                if not rel.startswith("feeds/smpackage/") and not rel.startswith("feeds/honk/"):
                    continue
            if rel in seen or rel in EXCLUDE_PKGS:
                continue
            seen.add(rel)
            result.append(rel)
    return sorted(result)


def shard_key(rel):
    name = rel.rsplit("/", 1)[-1]
    heavy = any(h in name for h in HEAVY)
    bucket = hashlib.sha256(rel.encode()).hexdigest()
    return (0 if heavy else 1, bucket)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--scope", choices=["all", "packages", "others", "extras"], default="all")
    ap.add_argument("--mode", choices=["all", "regex", "incremental"], default="all")
    ap.add_argument("--pattern", default="")
    ap.add_argument("--days", default="1")
    ap.add_argument("--shards", type=int, default=4)
    ap.add_argument("--out-dir", default="shards")
    args = ap.parse_args()

    pkgs = discover(args.root, args.scope)
    if args.mode == "regex" and args.pattern:
        rx = re.compile(args.pattern)
        pkgs = [p for p in pkgs if rx.search(p)]
    elif args.mode == "incremental":
        import subprocess
        out = subprocess.check_output(
            ["git", "log", "--since=%s days ago" % args.days, "--name-only", "--pretty=format:"],
            cwd=args.root, text=True, errors="replace")
        touched = set()
        for line in out.splitlines():
            parts = line.strip().split("/")
            if len(parts) >= 2 and parts[0] in ("package", "feeds"):
                touched.add("/".join(parts[:2]))
        pkgs = [p for p in pkgs if p in touched or p.rsplit("/", 1)[-1] in touched]

    buckets = [[] for _ in range(args.shards)]
    for rel in sorted(pkgs, key=shard_key):
        b = min(range(args.shards), key=lambda i: len(buckets[i]))
        buckets[b].append(rel)
    os.makedirs(args.out_dir, exist_ok=True)
    matrix = []
    for i, items in enumerate(buckets):
        with open(os.path.join(args.out_dir, "shard-%d.txt" % i), "w") as f:
            f.write("\n".join(items) + ("\n" if items else ""))
        matrix.append({"shard": i, "count": len(items)})
    with open(os.path.join(args.out_dir, "matrix.json"), "w") as f:
        json.dump({"include": matrix}, f)
    print("scope=%s total=%d shards=%s" % (args.scope, len(pkgs), [len(b) for b in buckets]))


if __name__ == "__main__":
    main()
