#!/usr/bin/env python3
"""把构建时的「后台默认地址」写成一份 uci-defaults，随固件进 rootfs。

用法：gen-lan-ip-default.py <源码树> <地址>
      地址可写 192.168.10.1 或 192.168.10.1/24；不写前缀按 /24。

只在仍是出厂 192.168.1.1 的机器上生效 —— 新刷的机器会落到新地址；
已经自己改过 LAN 地址的（升级保留配置）保持原样，不会被升级覆盖。
"""
import ipaddress
import pathlib
import sys

STOCK = ("192.168.1.1/24", "192.168.1.1")

TEMPLATE = """#!/bin/sh
# 构建时生成：后台（LAN）默认地址 = {cidr}
# 只在仍为出厂 192.168.1.1 时改；用户自己改过地址的机器不动。
cur="$(uci -q get network.lan.ipaddr)"
set -- $cur
case "$1" in
\t"192.168.1.1/24"|"192.168.1.1") ;;
\t*) exit 0 ;;
esac
uci -q batch <<'EOF'
delete network.lan.ipaddr
delete network.lan.netmask
add_list network.lan.ipaddr='{cidr}'
EOF
uci -q commit network
exit 0
"""


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("用法: gen-lan-ip-default.py <源码树> <地址>")
    root = pathlib.Path(sys.argv[1])
    if not (root / "package").is_dir():
        raise SystemExit(f"ERROR: {root} 不像 OpenWrt 源码树")

    raw = sys.argv[2].strip()
    try:
        iface = ipaddress.ip_interface(raw if "/" in raw else raw + "/24")
    except ValueError as e:
        raise SystemExit(f"ERROR: 地址不合法（{raw}）：{e}")
    if iface.version != 4:
        raise SystemExit("ERROR: 只支持 IPv4")
    if not 8 <= iface.network.prefixlen <= 24:
        raise SystemExit("ERROR: 前缀要在 8–24 之间（DHCP 池默认 .100 起 150 个，要落在网段内）")
    if iface.ip in (iface.network.network_address, iface.network.broadcast_address):
        raise SystemExit("ERROR: 不能用网络地址或广播地址当后台地址")

    cidr = str(iface)
    dst = root / "files/etc/uci-defaults/30-lan-ip"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(TEMPLATE.format(cidr=cidr))
    dst.chmod(0o755)
    print(f"后台默认地址：{cidr}（写入 {dst}）")
    print("仅对仍是出厂 192.168.1.1 的机器生效；升级保留配置的机器不覆盖")


if __name__ == "__main__":
    main()
