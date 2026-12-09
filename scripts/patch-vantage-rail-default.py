#!/usr/bin/env python3
"""让 Vantage 主题的左侧导航栏默认展开（图标 + 文字），而不是只留一列图标。

上游 1.3.3 的行为：localStorage['vantage.rail'] 只有等于 'pinned' 时展开；
第一次访问（没有这个键）按收起处理，点一次底部的展开按钮才会记住。
本固件改成：没有记录时按展开处理；用户收起时显式写 'collapsed'。
（上游"删键=收起"与"空=收起"是自洽的，改了默认就必须把收起也记下来，
  否则收起重载后又变回展开。）

只改固定锚点，找不到就失败 —— 上游重构后要立刻发现，不能静默失效。
"""
import pathlib
import sys

HEADER_REL = "ucode/template/themes/vantage/header.ut"
MENU_REL = "htdocs/luci-static/resources/menu-vantage.js"

HEADER_OLD = "try { rail = localStorage.getItem('vantage.rail') || ''; } catch (e) {}"
HEADER_NEW = "try { rail = localStorage.getItem('vantage.rail') || 'pinned'; } catch (e) {}"

MENU_OLD = "storageSet(RAIL_KEY, pinned ? null : 'pinned');"
MENU_NEW = "storageSet(RAIL_KEY, pinned ? 'collapsed' : 'pinned');"


def patch(path: pathlib.Path, old: str, new: str) -> bool:
    text = path.read_text()
    if new in text:
        return False
    if text.count(old) != 1:
        raise SystemExit(f"ERROR: {path} 里找不到唯一锚点，上游可能改过结构")
    path.write_text(text.replace(old, new, 1))
    return True


def main() -> None:
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".") / "packages/luci-theme-vantage"
    if not root.is_dir():
        raise SystemExit(f"ERROR: 找不到 {root}（先跑 scripts/sync-thirdparty.sh）")

    changed = []
    if patch(root / HEADER_REL, HEADER_OLD, HEADER_NEW):
        changed.append(HEADER_REL)
    if patch(root / MENU_REL, MENU_OLD, MENU_NEW):
        changed.append(MENU_REL)

    if changed:
        print("vantage 侧栏默认展开：已改 " + ", ".join(changed))
    else:
        print("vantage 侧栏默认展开：已经是目标状态，跳过")


if __name__ == "__main__":
    main()
