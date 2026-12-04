#!/usr/bin/env python3
"""订阅更新后，把 HomeProxy 的主节点切到 URLTest。

HomeProxy 本身没有“自动删除失效节点”，只有在订阅里消失的节点会被移除。
它的 URLTest 组会按 interval 自动探测延迟并切换到可用节点，但必须先有
main_urltest_nodes 列表。这里在订阅导入后重建这个列表，覆盖：
  - LuCI 的“Update nodes from subscriptions”按钮
  - 每天 04:00 的 update_crond.sh

只改两个固定位置，找不到目标就失败，避免上游结构变化后静默失效。
"""
import pathlib
import sys

CRON_REL = "root/etc/homeproxy/scripts/update_crond.sh"
UI_REL = "htdocs/luci-static/resources/view/homeproxy/node.js"


def patch_cron(path: pathlib.Path) -> None:
    text = path.read_text(encoding="utf-8")
    anchor = '"$SCRIPTS_DIR"/update_subscriptions.uc\n'
    if "urltest-all.sh" in text:
        print(f"update_crond.sh 已包含 URLTest 钩子: {path}")
        return
    if text.count(anchor) != 1:
        raise SystemExit(f"ERROR: 在 {path} 找不到唯一的 update_subscriptions.uc 调用")
    text = text.replace(
        anchor,
        anchor + '[ -x /usr/share/homeproxy/urltest-all.sh ] && /usr/share/homeproxy/urltest-all.sh\n',
        1,
    )
    path.write_text(text, encoding="utf-8")
    print(f"已给 update_crond.sh 加 URLTest 钩子: {path}")


def patch_ui(path: pathlib.Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "urltest-all.sh" in text:
        print(f"LuCI 订阅按钮已包含 URLTest 钩子: {path}")
        return

    old = (
        "\t\t\treturn fs.exec_direct('/etc/homeproxy/scripts/update_subscriptions.uc').then((res) => {\n"
        "\t\t\t\treturn location.reload();\n"
        "\t\t\t}).catch((err) => {\n"
    )
    new = (
        "\t\t\treturn fs.exec_direct('/etc/homeproxy/scripts/update_subscriptions.uc').then((res) => {\n"
        "\t\t\t\treturn fs.exec_direct('/usr/share/homeproxy/urltest-all.sh');\n"
        "\t\t\t}).then((res) => {\n"
        "\t\t\t\treturn location.reload();\n"
        "\t\t\t}).catch((err) => {\n"
    )
    if text.count(old) != 1:
        raise SystemExit(f"ERROR: 在 {path} 找不到唯一的订阅更新回调")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"已给 LuCI 订阅按钮加 URLTest 钩子: {path}")


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: patch-homeproxy-urltest.py <path/to/luci-app-homeproxy>", file=sys.stderr)
        return 2

    pkg = pathlib.Path(sys.argv[1])
    cron = pkg / CRON_REL
    ui = pkg / UI_REL
    for path in (cron, ui):
        if not path.is_file():
            print(f"ERROR: 找不到 {path}", file=sys.stderr)
            return 1

    patch_cron(cron)
    patch_ui(ui)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
