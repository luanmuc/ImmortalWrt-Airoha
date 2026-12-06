#!/usr/bin/env python3
"""Disable the optional toolchain GDB build.

In OpenWrt, CONFIG_GDB has a prompt only when TOOLCHAINOPTS is enabled.  Our
config leaves TOOLCHAINOPTS off, so `# CONFIG_GDB is not set` in .config is
ignored by `make defconfig` and the hidden `default y if !EXTERNAL_TOOLCHAIN`
wins.  Patch the source default to n so every build actually skips gdb.
"""
import pathlib
import sys

OLD = """config GDB
\tbool
\tprompt "Build gdb" if TOOLCHAINOPTS
\tdefault y if !EXTERNAL_TOOLCHAIN
"""
NEW = """config GDB
\tbool
\tprompt "Build gdb" if TOOLCHAINOPTS
\tdefault n
"""


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: patch-gdb-off.py <path/to/toolchain/Config.in>", file=sys.stderr)
        return 2
    p = pathlib.Path(sys.argv[1])
    if not p.is_file():
        print(f"{p}: 文件不存在，无法关闭工具链 GDB", file=sys.stderr)
        return 1
    text = p.read_text(encoding="utf-8")
    if NEW in text:
        print(f"{p}: GDB 已经是 default n，跳过")
        return 0
    if OLD not in text:
        print(f"{p}: 未找到预期的 GDB Kconfig 片段，拒绝静默修改", file=sys.stderr)
        return 1
    p.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    print(f"{p}: GDB 默认值已改为 n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
