#!/usr/bin/env python3
"""Stage only the public allowlist. Used in CI and the production build."""
import argparse
import gzip
import json
import shutil
from pathlib import Path

from check_public_release import MAX_FILE_BYTES, find_violations

PERSIST_REQUIRED = ("status.json", "mercadona-catalog.json")
PERSIST_OPTIONAL = (
    "mercadona-refresh-status.json", "mercadona-tenerife-catalog.json",
    "feed.json", "public-observations.json", "hiperdino-catalog.json",
    "hiperdino-refresh-status.json",
)
SITE_REQUIRED = (
    "index.html", "advanced.html", "photos.js", "favicon.svg", "assets/logo.svg",
    "status/index.html", "data/official-statistics.json",
    *("data/" + name for name in PERSIST_REQUIRED),
)
SITE_OPTIONAL = (
    *("data/" + name for name in PERSIST_OPTIONAL),
    "data/spar-gc-catalog.json", "data/lidl-catalog.json", "data/aldi-catalog.json",
)


def source(root, name, optional=False):
    path = root / name
    for part in (path, *path.parents):
        if part == root:
            break
        if part.is_symlink():
            raise ValueError(f"Symbolic link in source path: {name}")
    if not path.exists() and optional:
        return None
    if not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"Missing, invalid or oversized source: {name}")
    return path


def copy_public(root, target, name, optional=False, output_name=None):
    path = source(root, name, optional)
    if path is None:
        return
    if path.suffix == ".json":
        with path.open(encoding="utf-8") as stream:
            json.load(stream)
    output = target / (output_name or name)
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, output)


def stage(root, site, persist):
    root = root.resolve(strict=True)
    site.mkdir(parents=False, exist_ok=False)
    persist.mkdir(parents=False, exist_ok=False)
    for name in PERSIST_REQUIRED:
        copy_public(root, persist, "data/" + name, output_name=name)
    for name in PERSIST_OPTIONAL:
        copy_public(root, persist, "data/" + name, optional=True, output_name=name)
    for name in SITE_REQUIRED:
        copy_public(root, site, name)
    for name in SITE_OPTIONAL:
        copy_public(root, site, name, optional=True)
    spar = source(root, "data/spar-gc-catalog.json.gz", optional=True)
    if spar is not None:
        output = site / "data/spar-gc-catalog.json"
        with gzip.open(spar, "rb") as stream, output.open("wb") as target:
            remaining = MAX_FILE_BYTES
            while chunk := stream.read(65536):
                remaining -= len(chunk)
                if remaining < 0:
                    raise ValueError("Decompressed SPAR catalogue exceeds size limit")
                target.write(chunk)
        with output.open(encoding="utf-8") as stream:
            json.load(stream)
    (site / ".nojekyll").touch()
    for target in (site, persist):
        findings = find_violations(target)
        if findings:
            for filename, reason in findings:
                print(f"{filename}: {reason}")
            raise ValueError("Public output contains prohibited data")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--site", type=Path, default=Path("_site"))
    parser.add_argument("--persist", type=Path, default=Path("_persist"))
    args = parser.parse_args()
    stage(args.root, args.site, args.persist)


if __name__ == "__main__":
    main()
