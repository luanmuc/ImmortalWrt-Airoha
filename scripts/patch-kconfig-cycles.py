#!/usr/bin/env python3
"""Break the Kconfig recursive-dependency cycles reported by defconfig.

These are upstream structure problems, not config mistakes:

1. video feed / qt5base
   `choice "Which OpenGL variant to use"` and `config BUILD_qt5base-gui_DRM`
   both `depends on PACKAGE_qt5base-gui`.  The generated PACKAGE_qt5base-gui
   depends on the choice's selected OPENGLES2 symbol, and the linuxfb plugin
   selects PACKAGE_qt5base-gui while depending on BUILD_qt5base-gui_DRM.
   Both options are only meaningful under qt5base-gui, so the extra package
   dependencies are redundant; removing them breaks the loops without hiding
   or changing any package selection.

2. packages feed / fwknop
   `FWKNOPD_GPG` selects PACKAGE_gnupg2, but the fwknopd/fwknop/libfko
   Makefiles also add `+FWKNOPD_GPG:gnupg2[-utils]` / `+FWKNOPD_GPG:libgpgme`.
   That conditional dependency is propagated to luci-app-fwknopd, producing
   luci-app-fwknopd -> fwknopd -> FWKNOPD_GPG -> gnupg2 -> ... -> fwknopd.
   Express the GPG dependencies as selects in Config.in (including the two
   that were only in DEPENDS), then remove the duplicate conditional entries.

Run after `feeds update -a` and before `feeds install -a` / `make defconfig`.
The script is idempotent and fails loudly if a feed is present but its expected
file or layout disappeared, so an upstream rename cannot silently reintroduce
a recursive dependency.  Missing feeds are skipped: not every build installs
video/packages.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


QT5_REL = Path("feeds/video/frameworks/qt5/qt5base/Config.in")
FWKNOP_REL = Path("feeds/packages/net/fwknop")
GPG_DEPS = ("gnupg2", "gnupg2-utils", "libgpgme")


def die(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def patch_qt5(tree: Path) -> bool:
    path = tree / QT5_REL
    if not (tree / "feeds/video").is_dir():
        return False
    if not path.is_file():
        die(f"{path} 不存在：video feed 结构变了")

    text = path.read_text(encoding="utf-8")
    choice = re.search(
        r"(?ms)^[ \t]*choice[ \t]*\n(?P<body>.*?)^[ \t]*endchoice[ \t]*$", text
    )
    if choice is None or 'prompt "Which OpenGL variant to use"' not in choice.group("body"):
        die(f"{path} 里找不到 OpenGL choice")
    if "config BUILD_qt5base-gui_DRM" not in text:
        die(f"{path} 里找不到 BUILD_qt5base-gui_DRM")

    lines = text.splitlines(keepends=True)
    out: list[str] = []
    in_choice = False
    in_drm = False
    removed_choice = False
    removed_drm = False
    for line in lines:
        stripped = line.strip()
        if stripped == "choice":
            in_choice = True
            in_drm = False
        elif stripped == "endchoice":
            in_choice = False
        elif stripped.startswith("config "):
            in_drm = stripped.split(None, 1)[1] == "BUILD_qt5base-gui_DRM"
        if stripped == "depends on PACKAGE_qt5base-gui":
            if in_choice:
                removed_choice = True
                continue
            if in_drm:
                removed_drm = True
                continue
        out.append(line)

    if not removed_choice and not removed_drm:
        print(f"qt5base already patched: {path}")
        return True
    if removed_choice != removed_drm:
        die(f"{path} 只找到一个 qt5base-gui 依赖：choice={removed_choice}, drm={removed_drm}")
    path.write_text("".join(out), encoding="utf-8")
    print(f"removed qt5base GUI dependencies (choice + DRM): {path}")
    return True


def patch_fwknop(tree: Path) -> bool:
    package_dir = tree / FWKNOP_REL
    if not (tree / "feeds/packages").is_dir():
        return False
    if not package_dir.is_dir():
        die(f"{package_dir} 不存在：packages feed 结构变了")
    makefile = package_dir / "Makefile"
    config_in = package_dir / "Config.in"
    for path in (makefile, config_in):
        if not path.is_file():
            die(f"{path} 不存在：fwknop feed 结构变了")

    make_text = makefile.read_text(encoding="utf-8")
    changed = False

    if "+FWKNOPD_GPG:" in make_text:
        out: list[str] = []
        for line in make_text.splitlines(keepends=True):
            if "+FWKNOPD_GPG:" not in line:
                out.append(line)
                continue
            cleaned = re.sub(
                r"[ \t]*\+FWKNOPD_GPG:(?:gnupg2-utils|gnupg2|libgpgme)", "", line
            )
            # A line that contained only GPG deps (and maybe a trailing `\`)
            # disappears; drop the dangling continuation on the previous line.
            if cleaned.strip() in {"", "\\"}:
                if out and out[-1].rstrip().endswith("\\"):
                    out[-1] = out[-1].rstrip()[:-1].rstrip() + "\n"
                continue
            out.append(cleaned)
        make_text = "".join(out)
        if "+FWKNOPD_GPG:" in make_text:
            die(f"{makefile} 里仍有无法清理的 FWKNOPD_GPG 依赖")
        # A DEPENDS block that ended in a lone `\` after removing its last
        # continuation is invalid Make syntax; drop it if immediately before
        # endef (this is the fwknopd block shape).
        make_text = re.sub(r"\\[ \t]*\n([ \t]*endef)", r"\n\1", make_text)
        makefile.write_text(make_text, encoding="utf-8")
        changed = True
        print(f"removed duplicate FWKNOPD_GPG DEPENDS: {makefile}")

    config_text = config_in.read_text(encoding="utf-8")
    if "select PACKAGE_gnupg2" not in config_text:
        die(f"{config_in} 里找不到 select PACKAGE_gnupg2，无法安全补 GPG 依赖")
    missing = [dep for dep in GPG_DEPS if f"select PACKAGE_{dep}" not in config_text]
    if missing:
        # Insert the whole group after the existing gnupg2 select, preserving
        # the order in GPG_DEPS.
        block = "".join(f"\tselect PACKAGE_{dep}\n" for dep in missing)
        config_text = config_text.replace(
            "select PACKAGE_gnupg2\n", "select PACKAGE_gnupg2\n" + block, 1
        )
        changed = True
        for dep in missing:
            print(f"added select PACKAGE_{dep} to {config_in}")
    if changed:
        config_in.write_text(config_text, encoding="utf-8")
    else:
        print(f"fwknop already patched: {package_dir}")
    return True


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <openwrt-source-tree>", file=sys.stderr)
        return 2
    tree = Path(sys.argv[1]).resolve()
    if not tree.is_dir():
        die(f"源码树不存在: {tree}")
    patch_qt5(tree)
    patch_fwknop(tree)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
