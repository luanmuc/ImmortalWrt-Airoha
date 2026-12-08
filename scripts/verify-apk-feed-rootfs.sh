#!/bin/sh
# Check the final rootfs (not the source overlay) for the kenzok8/dllkids apk
# feed that is shipped by files/etc/apk.  Usage:
#   scripts/verify-apk-feed-rootfs.sh <rootfs-dir>
set -eu

ROOTFS="${1:-}"
if [ -z "$ROOTFS" ] || [ ! -d "$ROOTFS/etc" ]; then
	echo "usage: $0 <rootfs-dir>" >&2
	exit 2
fi

fail() {
	echo "FAIL: $*" >&2
	exit 1
}

# 1. 公钥必须是构建时钉住的那一把，防止镜像里混进别的 key
KEY="$ROOTFS/etc/apk/keys/dllkids-feed.pub.pem"
[ -f "$KEY" ] || fail "missing /etc/apk/keys/dllkids-feed.pub.pem"
head -n 1 "$KEY" | grep -q -- '-----BEGIN PUBLIC KEY-----' || fail "key is not PEM"
last=$(tail -n 1 "$KEY")
[ "$last" = "-----END PUBLIC KEY-----" ] || fail "key PEM is truncated"
want="ea9dd08b41e6b0fc7ffda166a89b2b4904ad5607bf77d82c9f7f2a54e63a8948"
got=$(sha256sum "$KEY" | awk '{print $1}')
[ "$got" = "$want" ] || fail "key sha256 mismatch: $got"

# 2. 源必须写进 customfeeds.list，且只剩我们这一条 dllkids 记录
FEED="$ROOTFS/etc/apk/repositories.d/customfeeds.list"
[ -f "$FEED" ] || fail "missing /etc/apk/repositories.d/customfeeds.list"
n=$(grep -c 'down\.dllkids\.xyz/openwrt-feed/' "$FEED" || true)
[ "$n" = "1" ] || fail "expected exactly 1 dllkids feed line, found $n"
grep -q '^https://down\.dllkids\.xyz/openwrt-feed/25\.12/aarch64_cortex-a53/packages\.adb$' "$FEED" || \
	fail "dllkids feed URL is not the 25.12/aarch64_cortex-a53 index"

# 3. 占位注释不该还在，否则说明我们的文件没盖过 base-files 的默认件
if grep -q 'add your custom package feeds here' "$FEED"; then
	fail "customfeeds.list is still the base-files placeholder"
fi

echo "OK: dllkids apk feed shipped (key sha256 ea9dd08b…, 25.12/aarch64_cortex-a53)"
