#!/usr/bin/env python3
"""让 Vantage 主题的左侧导航栏默认展开（图标 + 文字），而不是只留一列图标。

上游 1.3.3 的行为：localStorage['vantage.rail'] 只有等于 'pinned' 时展开；
第一次访问（没有这个键）按收起处理，点一次底部的展开按钮才会记住。
本固件改成：没有记录时按展开处理；用户收起时显式写 'collapsed'。
（上游"删键=收起"与"空=收起"是自洽的，改了默认就必须把收起也记下来，
  否则收起重载后又变回展开。）

上游 1.4.x 把展开状态集中到 `pref` 变量里：初始值、railDestination 的判断
和点击切换都直接比较 'pinned'，收起时仍然删键写 null。这里同样把"没有记录"
当作展开（pinned），把收起显式写成 'collapsed'，避免重载后又弹回展开。

同时兼容 1.3.x 与 1.4.x 的菜单脚本结构；只改固定锚点，找不到就失败 ——
上游重构后要立刻发现，不能静默失效。
"""
import pathlib
import sys

HEADER_REL = "ucode/template/themes/vantage/header.ut"
MENU_REL = "htdocs/luci-static/resources/menu-vantage.js"

HEADER_OLD = "try { rail = localStorage.getItem('vantage.rail') || ''; } catch (e) {}"
HEADER_NEW = "try { rail = localStorage.getItem('vantage.rail') || 'pinned'; } catch (e) {}"

# 1.3.x
LEGACY_MENU_OLD = "storageSet(RAIL_KEY, pinned ? null : 'pinned');"
LEGACY_MENU_NEW = "storageSet(RAIL_KEY, pinned ? 'collapsed' : 'pinned');"

# 1.4.x
NEW_GUARD_OLD = "storageGet(RAIL_KEY) !== 'pinned') return null;"
NEW_GUARD_NEW = "storageGet(RAIL_KEY) === 'collapsed') return null;"
NEW_READ_OLD = "let pref = storageGet(RAIL_KEY);"
NEW_READ_NEW = "let pref = storageGet(RAIL_KEY) || 'pinned';"
NEW_TOGGLE_OLD = "pref = this.isPinned() ? null : 'pinned';"
NEW_TOGGLE_NEW = "pref = this.isPinned() ? 'collapsed' : 'pinned';"


def apply_replacements(path: pathlib.Path, replacements: list[tuple[str, str, str]]) -> bool:
    text = path.read_text()
    original = text
    for old, new, label in replacements:
        if new in text:
            continue
        if text.count(old) != 1:
            raise SystemExit(f"ERROR: {path} 里找不到唯一锚点（{label}），上游可能改过结构")
        text = text.replace(old, new, 1)
    if text == original:
        return False
    path.write_text(text)
    return True


def main() -> None:
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".") / "packages/luci-theme-vantage"
    if not root.is_dir():
        raise SystemExit(f"ERROR: 找不到 {root}（先跑 scripts/sync-thirdparty.sh）")

    changed = []
    header = root / HEADER_REL
    if apply_replacements(header, [(HEADER_OLD, HEADER_NEW, "header rail 默认值")]):
        changed.append(HEADER_REL)

    menu = root / MENU_REL
    menu_text = menu.read_text()
    if LEGACY_MENU_OLD in menu_text or LEGACY_MENU_NEW in menu_text:
        replacements = [(LEGACY_MENU_OLD, LEGACY_MENU_NEW, "1.3.x 收起状态")]
    else:
        replacements = [
            (NEW_GUARD_OLD, NEW_GUARD_NEW, "1.4.x railDestination 默认"),
            (NEW_READ_OLD, NEW_READ_NEW, "1.4.x 初始 pref 默认"),
            (NEW_TOGGLE_OLD, NEW_TOGGLE_NEW, "1.4.x 收起状态"),
        ]
    if apply_replacements(menu, replacements):
        changed.append(MENU_REL)

    if changed:
        print("vantage 侧栏默认展开：已改 " + ", ".join(changed))
    else:
        print("vantage 侧栏默认展开：已经是目标状态，跳过")


if __name__ == "__main__":
    main()