#!/usr/bin/env python3
"""给 HomeProxy 增加一个真正的总开关。

默认关闭；关闭时 start_service 直接返回，不启动 sing-box、不接管 DNS。
LuCI 客户端设置页顶部会出现“Enable HomeProxy”，切换后立即 enable/disable
并 restart/stop，不需要再改其它设置。

只改固定位置，找不到目标就失败，避免上游结构变化后静默失效。
"""
import json
import pathlib
import sys

CONFIG_REL = "root/etc/config/homeproxy"
INIT_REL = "root/etc/init.d/homeproxy"
CLIENT_REL = "htdocs/luci-static/resources/view/homeproxy/client.js"
ACL_REL = "root/usr/share/rpcd/acl.d/luci-app-homeproxy.json"

INIT_HOOK = """\tlocal enabled
\tconfig_get_bool enabled "config" "enabled" "0"
\t[ "$enabled" = "1" ] || return 0
"""

CLIENT_HOOK = """\t\to = s.taboption('routing', form.Flag, 'enabled', _('Enable HomeProxy'),
\t\t\t_('Start the proxy service. On first enable, subscriptions are imported automatically.'));
\t\to.default = o.disabled;
\t\to.rmempty = false;
\t\to.onchange = function(ev, section_id, value) {
\t\t\tlet self = this;
\t\t\tlet enabled = (value === '1' || value === true);
\t\t\treturn self.map.save(null, true).then(function() {
\t\t\t\tlet has_nodes = uci.sections('homeproxy', 'node').length;
\t\t\t\tlet has_sub = (uci.get('homeproxy', 'subscription', 'subscription_url') || []).length;
\t\t\t\tif (enabled && !has_nodes && has_sub) {
\t\t\t\t\treturn fs.exec_direct('/etc/homeproxy/scripts/update_subscriptions.uc')
\t\t\t\t\t\t.then(function() {
\t\t\t\t\t\t\treturn fs.exec_direct('/usr/share/homeproxy/urltest-all.sh');
\t\t\t\t\t\t});
\t\t\t\t}
\t\t\t}).then(function() {
\t\t\t\treturn fs.exec('/etc/init.d/homeproxy', [ enabled ? 'enable' : 'disable' ]);
\t\t\t}).then(function() {
\t\t\t\treturn fs.exec('/etc/init.d/homeproxy', [ enabled ? 'restart' : 'stop' ]);
\t\t\t}).catch(function(err) {
\t\t\t\tui.addNotification(null, E('p', _('Failed to apply HomeProxy service state: %s').format(err)));
\t\t\t});
\t\t};
"""


def patch_config(path: pathlib.Path) -> None:
    text = path.read_text(encoding="utf-8")
    anchor = "config homeproxy 'config'\n"
    if text.count(anchor) != 1:
        raise SystemExit(f"ERROR: 在 {path} 找不到唯一的 config homeproxy 'config'")
    start = text.index(anchor) + len(anchor)
    end = text.find("\nconfig ", start)
    section = text[start:end if end != -1 else len(text)]
    if "option enabled" in section:
        print(f"config 已包含 enabled: {path}")
        return
    text = text[:start] + "\toption enabled '0'\n" + text[start:]
    path.write_text(text, encoding="utf-8")
    print(f"已给 config 增加 enabled=0: {path}")


def patch_init(path: pathlib.Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "config_get_bool enabled \"config\" \"enabled\"" in text:
        print(f"init 已包含总开关: {path}")
        return
    anchor = 'start_service() {\n\tconfig_load "$CONF"\n\n'
    if text.count(anchor) != 1:
        raise SystemExit(f"ERROR: 在 {path} 找不到唯一的 start_service 开头")
    text = text.replace(anchor, anchor + INIT_HOOK + "\n", 1)
    path.write_text(text, encoding="utf-8")
    print(f"已给 init 增加总开关: {path}")


def patch_client(path: pathlib.Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "Enable HomeProxy" in text:
        print(f"LuCI 已包含总开关: {path}")
        return

    if "'require fs';" not in text:
        text = text.replace("'require form';\n", "'require form';\n'require fs';\n", 1)
    if "'require ui';" not in text:
        text = text.replace("'require uci';\n", "'require uci';\n'require ui';\n", 1)

    anchor = "\t\ts.tab('routing', _('Routing Settings'));\n\n"
    if text.count(anchor) != 1:
        raise SystemExit(f"ERROR: 在 {path} 找不到唯一的 routing tab")
    text = text.replace(anchor, anchor + CLIENT_HOOK + "\n", 1)
    path.write_text(text, encoding="utf-8")
    print(f"已给 LuCI 增加总开关: {path}")


def patch_acl(path: pathlib.Path) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    files = data["luci-app-homeproxy"]["read"]["file"]
    changed = False
    for rel in ("/etc/init.d/homeproxy", "/usr/share/homeproxy/urltest-all.sh"):
        if rel not in files:
            files[rel] = ["exec"]
            changed = True
    if changed:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"已给 ACL 增加服务控制执行权限: {path}")
    else:
        print(f"ACL 已允许服务控制: {path}")


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: patch-homeproxy-master-switch.py <path/to/luci-app-homeproxy>", file=sys.stderr)
        return 2

    pkg = pathlib.Path(sys.argv[1])
    for rel in (CONFIG_REL, INIT_REL, CLIENT_REL, ACL_REL):
        if not (pkg / rel).is_file():
            print(f"ERROR: 找不到 {pkg / rel}", file=sys.stderr)
            return 1

    patch_config(pkg / CONFIG_REL)
    patch_init(pkg / INIT_REL)
    patch_client(pkg / CLIENT_REL)
    patch_acl(pkg / ACL_REL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
