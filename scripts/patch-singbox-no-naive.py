#!/usr/bin/env python3
"""关闭 sing-box 的 NaiveProxy 默认构建。

上游 feeds/packages/net/sing-box/Makefile 里：

    config SING_BOX_BUILD_NAIVE_OUTBOUND
      def_bool y

这是一个没有 prompt 的隐藏符号，.config 里写
`# CONFIG_SING_BOX_BUILD_NAIVE_OUTBOUND is not set` 会被 defconfig
按 def_bool 的默认值重新打开，进而拉入 libcronet（本机实测单包 80+ 分钟）。
必须在 feeds update 之后、feeds install 之前改 Makefile 默认值，才能真关掉。

脚本只改这一个块，找不到目标时直接失败，避免上游结构变化后静默失效。
"""
import pathlib
import re
import sys


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: patch-singbox-no-naive.py <path/to/sing-box/Makefile>", file=sys.stderr)
        return 2

    path = pathlib.Path(sys.argv[1])
    if not path.is_file():
        print(f"ERROR: 找不到 {path}", file=sys.stderr)
        return 1

    text = path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"(config\s+SING_BOX_BUILD_NAIVE_OUTBOUND\s*\n\s*def_bool\s+)([yn])(\s*\n)"
    )
    match = pattern.search(text)
    if not match:
        print(f"ERROR: {path} 里没有找到 SING_BOX_BUILD_NAIVE_OUTBOUND 的 def_bool 块", file=sys.stderr)
        return 1

    if match.group(2) == "n":
        print(f"sing-box NaiveProxy 已是关闭状态: {path}")
        return 0

    text = text[: match.start(2)] + "n" + text[match.end(2) :]
    path.write_text(text, encoding="utf-8")
    print(f"已关闭 sing-box NaiveProxy 默认构建: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
