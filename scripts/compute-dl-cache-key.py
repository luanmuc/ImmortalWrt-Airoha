#!/usr/bin/env python3
"""Make the DL source cache content-addressed.

The old cache key was `dl-<branch>-<arch>` and the save step was skipped
whenever that key hit.  That works for a frozen package set, but a new
package or a feed update can add tarballs to dl/ that are then thrown away
with the runner: the next build restores the old cache and downloads them
again.

The workflow runs this script in the Compute DL Cache Key step, then uses
the 16-character digest as the exact actions/cache key.  Keeping the key
material in one script avoids an inline heredoc drifting from the comments.

Included inputs:
  * selected CONFIG_PACKAGE_* lines from .config (not the whole target
    config, so two device variants with the same package set share a cache)
  * PKG_VERSIONS input and config/pkg-versions.txt (version pins)
  * feeds.conf (feed URLs)
  * every feed repository's HEAD commit (feed contents)
  * the local third-party package tree (sync-thirdparty output)

Excluded on purpose: timestamps and the runner image.  Those change without
changing package sources and would make every build miss the cache.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path


def git_head(path: Path) -> str | None:
    try:
        return subprocess.check_output(
            ["git", "-C", str(path), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <openwrt-source-tree>", file=sys.stderr)
        return 2

    source_tree = Path(sys.argv[1]).resolve()
    workspace = Path(os.environ.get("GITHUB_WORKSPACE", source_tree.parent)).resolve()
    h = hashlib.sha256()

    def add(label: str, data: bytes) -> None:
        h.update(label.encode("utf-8") + b"\0")
        h.update(data)
        h.update(b"\0")

    config = source_tree / ".config"
    if not config.is_file():
        print(f"ERROR: missing {config}", file=sys.stderr)
        return 1
    selected = "\n".join(
        line for line in config.read_text(encoding="utf-8", errors="replace").splitlines()
        if line.startswith("CONFIG_PACKAGE_") and (line.endswith("=y") or line.endswith("=m"))
    )
    add("selected-packages", selected.encode("utf-8"))
    add("pkg-versions-input", os.environ.get("PKG_VERSIONS", "").encode("utf-8"))

    pkg_versions = workspace / "config/pkg-versions.txt"
    if pkg_versions.is_file():
        add("pkg-versions", pkg_versions.read_bytes())

    feeds_conf = source_tree / "feeds.conf"
    if feeds_conf.is_file():
        add("feeds.conf", feeds_conf.read_bytes())

    for feed in sorted((source_tree / "feeds").iterdir()):
        # src-link feeds are symlinks into the workspace; include the resolved
        # tree's git HEAD when it has one, otherwise hash the file list.
        if feed.name in {"loong", "packages"} and feed.is_symlink():
            target = feed.resolve()
            head = git_head(target)
            add(f"link:{feed.name}:head", (head or "").encode())
            continue
        head = git_head(feed)
        if head:
            add(f"feed:{feed.name}:head", head.encode())

    # Third-party packages are copied into the workspace before feeds update;
    # they are not a normal feed repository, so include their content hashes.
    packages = workspace / "packages"
    if packages.is_dir():
        for path in sorted(packages.rglob("*")):
            if path.is_file() and ".git" not in path.parts:
                rel = path.relative_to(packages).as_posix()
                add(f"package:{rel}", path.read_bytes())

    print(h.hexdigest()[:16])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
