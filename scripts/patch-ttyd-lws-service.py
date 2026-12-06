#!/usr/bin/env python3
"""Install the ttyd 1.7.7 libwebsockets 5.x service-loop patch.

ttyd 1.7.7 calls lws_service() once.  libwebsockets 5.1.0 (used by the
Airoha build) only advances its foreign libuv loop one turn per call, so
ttyd binds/listens and then exits, producing ERR_CONNECTION_REFUSED in
LuCI.  Put the patch in the feed package's patches directory; OpenWrt
applies it while preparing the ttyd source tarball.

The script is intentionally idempotent and a no-op when the feed package
is absent or has moved to a different version.  Do not silently apply a
1.7.7 patch to another version.
"""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

PATCH_NAME = "100-ttyd-lws-service-loop.patch"


def find_package(source_tree: Path) -> Path | None:
    for root_name in ("feeds/packages", "feeds/base", "feeds/luci"):
        root = source_tree / root_name
        if not root.is_dir():
            continue
        for candidate in root.rglob("ttyd"):
            makefile = candidate / "Makefile"
            if not makefile.is_file():
                continue
            text = makefile.read_text(encoding="utf-8", errors="replace")
            if re.search(r"^\s*PKG_NAME\s*:?=\s*ttyd\s*$", text, re.M):
                return candidate
    return None


def package_version(makefile: Path) -> str | None:
    text = makefile.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"^\s*PKG_VERSION\s*:?=\s*(\S+)", text, re.M)
    if not match:
        return None
    return match.group(1).split("-", 1)[0]


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <openwrt-source-tree>", file=sys.stderr)
        return 2

    source_tree = Path(sys.argv[1]).resolve()
    patch_source = Path(__file__).resolve().parent.parent / "patches" / "ttyd" / PATCH_NAME
    if not source_tree.is_dir():
        print(f"error: source tree not found: {source_tree}", file=sys.stderr)
        return 2
    if not patch_source.is_file():
        print(f"error: patch not found: {patch_source}", file=sys.stderr)
        return 2

    package = find_package(source_tree)
    if package is None:
        print("warning: ttyd feed package not found; skip ttyd lws patch")
        return 0

    version = package_version(package / "Makefile")
    if version != "1.7.7":
        print(
            "warning: ttyd version is %r, expected 1.7.7; skip lws patch"
            % version
        )
        return 0

    patches_dir = package / "patches"
    patches_dir.mkdir(parents=True, exist_ok=True)
    destination = patches_dir / PATCH_NAME
    if destination.is_file() and destination.read_bytes() == patch_source.read_bytes():
        print(f"ttyd lws patch already present: {destination}")
        return 0

    shutil.copyfile(patch_source, destination)
    destination.chmod(0o644)
    print(f"installed ttyd lws patch: {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
