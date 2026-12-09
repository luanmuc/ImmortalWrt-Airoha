#!/usr/bin/env python3
"""Apply the XG-040G-MD WAN mapping patch to target base-files.

The build repo used to carry a complete copy of 02_network in
files/etc/board.d/.  That copy shadowed the upstream file at packaging time,
so watch/nokia-xg-040g-md.list could report upstream changes that never
reached the firmware.  Patch the source tree instead: an upstream change now
makes this patch fail, which is the signal we want.

The script is idempotent and deliberately refuses to skip silently.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

TARGET_REL = Path("target/linux/airoha/an7581/base-files/etc/board.d/02_network")
PATCH_REL = Path("patches/airoha/100-board-02-network-wan.patch")
MARKER = "# Build override: keep the Nokia XG-040G-MD 2.5G copper port named WAN."
EXPECTED = 'ucidef_set_interfaces_lan_wan "lan2 lan3 lan4" "lan1"'


def fail(message: str) -> int:
    print(f"error: {message}", file=sys.stderr)
    return 1


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <openwrt-source-tree>", file=sys.stderr)
        return 2

    source_tree = Path(sys.argv[1]).resolve()
    patch = Path(__file__).resolve().parent.parent / PATCH_REL
    target = source_tree / TARGET_REL

    if not source_tree.is_dir():
        return fail(f"source tree not found: {source_tree}")
    if not patch.is_file():
        return fail(f"patch not found: {patch}")
    if not target.is_file():
        return fail(f"target file not found: {target}")

    text = target.read_text(encoding="utf-8", errors="replace")
    if MARKER in text and EXPECTED in text:
        print(f"02_network WAN patch already present: {target}")
        return 0
    if MARKER in text or EXPECTED in text:
        return fail(
            "02_network is partially patched; refusing to guess. "
            f"Inspect {target} and restore it from upstream before rebuilding."
        )

    check = subprocess.run(
        ["git", "-C", str(source_tree), "apply", "--check", "--whitespace=nowarn", str(patch)],
        text=True,
        capture_output=True,
    )
    if check.returncode != 0:
        detail = (check.stderr or check.stdout).strip()
        return fail(
            "02_network patch does not apply to this source tree; upstream likely "
            "changed the file. Refresh patches/airoha/100-board-02-network-wan.patch.\n"
            f"{detail}"
        )

    applied = subprocess.run(
        ["git", "-C", str(source_tree), "apply", "--whitespace=nowarn", str(patch)],
        text=True,
        capture_output=True,
    )
    if applied.returncode != 0:
        detail = (applied.stderr or applied.stdout).strip()
        return fail(f"failed to apply 02_network patch:\n{detail}")

    text = target.read_text(encoding="utf-8", errors="replace")
    if MARKER not in text or EXPECTED not in text:
        return fail(f"patch applied but verification failed: {target}")

    print(f"applied 02_network WAN patch: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
