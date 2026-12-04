#!/usr/bin/env python3
"""让 HomeProxy 不再接管 dnsmasq，DNS 统一由 AdGuardHome 负责。

本固件的 DNS 链路是：

    dnsmasq:53 -> AdGuardHome:3053 -> 127.0.0.1:5333 (HomeProxy，可选)
                                      -> fallback 公网 DNS

HomeProxy 默认会在启动时往 /tmp/dnsmasq.d 写 server=127.0.0.1#5333，
并且 START=99 晚于 AdGuardHome 的 START=96，结果会把 AGH 的 dnsmasq 上游
覆盖掉。这里增加 infra.dnsmasq_redirect（本固件默认 0）：HomeProxy 仍启动 sing-box 和 5333 DNS，但不再改 dnsmasq，
也不再抢 53。停止时同样只在旧 include 存在时清理，避免每次关代理都重启 dnsmasq。

只改固定位置，找不到目标就失败，避免上游结构变化后静默失效。
"""
import pathlib
import sys

INIT_REL = "root/etc/init.d/homeproxy"
CONFIG_REL = "root/etc/config/homeproxy"

START_BLOCK_OLD = (
    '\t\tmkdir -p "$DNSMASQ_DIR"\n'
    '\t\techo -e "conf-dir=$DNSMASQ_DIR" > "$DNSMASQ_DIR/../dnsmasq-homeproxy.conf"\n'
    '\t\tcase "$routing_mode" in\n'
)

STOP_BLOCK_OLD = (
    '\t# Remove DNS hijack\n'
    '\trm -rf "$DNSMASQ_DIR/../dnsmasq-homeproxy.conf" "$DNSMASQ_DIR"\n'
    '\t/etc/init.d/dnsmasq restart >"/dev/null" 2>&1\n'
)

STOP_BLOCK_NEW = (
    '\t# Remove DNS hijack\n'
    '\tconfig_get_bool dnsmasq_redirect "infra" "dnsmasq_redirect" "0"\n'
    '\tif [ "$dnsmasq_redirect" = "1" ]; then\n'
    '\t\trm -rf "$DNSMASQ_DIR/../dnsmasq-homeproxy.conf" "$DNSMASQ_DIR"\n'
    '\t\t/etc/init.d/dnsmasq restart >"/dev/null" 2>&1\n'
    '\telse\n'
    '\t\t# AdGuardHome 持有 dnsmasq 上游；只有旧 include 存在时才清理并重启一次。\n'
    '\t\tif [ -e "$DNSMASQ_DIR/../dnsmasq-homeproxy.conf" ] || [ -d "$DNSMASQ_DIR" ]; then\n'
    '\t\t\trm -rf "$DNSMASQ_DIR/../dnsmasq-homeproxy.conf" "$DNSMASQ_DIR"\n'
    '\t\t\t/etc/init.d/dnsmasq restart >"/dev/null" 2>&1\n'
    '\t\tfi\n'
    '\tfi\n'
)


def patch_start(text: str) -> str:
    if 'dnsmasq_redirect' in text:
        return text

    anchor = '\t\tconfig_get dns_port "infra" "dns_port" "5333"\n'
    if text.count(anchor) != 1:
        raise SystemExit("ERROR: 在 init 找不到唯一的 dns_port 配置行")
    text = text.replace(
        anchor,
        anchor + '\t\tconfig_get_bool dnsmasq_redirect "infra" "dnsmasq_redirect" "0"\n',
        1,
    )

    start = text.find(START_BLOCK_OLD)
    if start < 0:
        raise SystemExit("ERROR: 在 init 找不到 DNSMasq 规则起始位置")
    restart_marker = '\t\t/etc/init.d/dnsmasq restart >"/dev/null" 2>&1\n'
    end = text.find(restart_marker, start)
    if end < 0:
        raise SystemExit("ERROR: 在 init 找不到 DNSMasq 重启位置")

    inner = text[start:end]
    indented = "".join("\t" + line if line.strip() else line for line in inner.splitlines(True))
    replacement = (
        '\t\tif [ "$dnsmasq_redirect" = "1" ]; then\n'
        + indented
        + '\t\t\t/etc/init.d/dnsmasq restart >"/dev/null" 2>&1\n'
        + "\t\telse\n"
        + '\t\t\t# AdGuardHome 持有 dnsmasq 上游；只在旧 include 存在时清理并重启。\n'
        + '\t\t\tif [ -e "$DNSMASQ_DIR/../dnsmasq-homeproxy.conf" ] || [ -d "$DNSMASQ_DIR" ]; then\n'
        + '\t\t\t\trm -rf "$DNSMASQ_DIR/../dnsmasq-homeproxy.conf" "$DNSMASQ_DIR"\n'
        + '\t\t\t\t/etc/init.d/dnsmasq restart >"/dev/null" 2>&1\n'
        + "\t\t\tfi\n"
        + "\t\tfi\n"
    )
    text = text[:start] + replacement + text[end + len(restart_marker):]
    return text


def patch_stop(text: str) -> str:
    if STOP_BLOCK_OLD not in text:
        return text
    text = text.replace(STOP_BLOCK_OLD, STOP_BLOCK_NEW, 1)
    return text


def patch_init(path: pathlib.Path) -> None:
    text = path.read_text(encoding="utf-8")
    before = text
    text = patch_start(text)
    text = patch_stop(text)
    if text == before:
        print(f"HomeProxy init 已是目标状态: {path}")
        return
    path.write_text(text, encoding="utf-8")
    print(f"已给 HomeProxy init 加 dnsmasq_redirect（start/stop）: {path}")


def patch_config(path: pathlib.Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "dnsmasq_redirect" in text:
        print(f"HomeProxy 默认配置已包含 dnsmasq_redirect: {path}")
        return

    old = "\toption dns_redirect '1'\n"
    if text.count(old) != 1:
        raise SystemExit(f"ERROR: 在 {path} 找不到唯一的 dns_redirect 配置行")
    text = text.replace(
        old,
        "\toption dns_redirect '0'\n\toption dnsmasq_redirect '0'\n",
        1,
    )
    path.write_text(text, encoding="utf-8")
    print(f"已关闭 HomeProxy 的 dnsmasq/53 接管: {path}")


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: patch-homeproxy-dnsmasq.py <path/to/luci-app-homeproxy>", file=sys.stderr)
        return 2

    pkg = pathlib.Path(sys.argv[1])
    init = pkg / INIT_REL
    config = pkg / CONFIG_REL
    for path in (init, config):
        if not path.is_file():
            print(f"ERROR: 找不到 {path}", file=sys.stderr)
            return 1

    patch_init(init)
    patch_config(config)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
