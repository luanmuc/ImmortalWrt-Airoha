#!/bin/sh
# Check the final rootfs (not the source overlay) for the ttyd defaults that
# the LuCI terminal page depends on.  Usage: scripts/verify-ttyd-rootfs.sh <rootfs-dir>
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

CONFIG="$ROOTFS/etc/config/ttyd"
[ -f "$CONFIG" ] || fail "missing /etc/config/ttyd"
grep -q "option enable '1'" "$CONFIG" || fail "ttyd is not enabled by default"
grep -q "option interface '@lan'" "$CONFIG" || fail "ttyd is not bound to @lan"
grep -q "option port '7681'" "$CONFIG" || fail "ttyd port is not 7681"
grep -q "option command '/bin/login'" "$CONFIG" || fail "ttyd command is not /bin/login"

INIT="$ROOTFS/etc/init.d/ttyd"
[ -x "$INIT" ] || fail "missing executable /etc/init.d/ttyd"
grep -q 'procd_set_param respawn' "$INIT" || fail "ttyd init has no procd respawn"

[ -x "$ROOTFS/etc/uci-defaults/zz-ttyd-empty-root-enable" ] || \
	fail "missing executable zz-ttyd-empty-root-enable"
[ -x "$ROOTFS/etc/uci-defaults/zz-watchcat-guard" ] || \
	fail "missing executable zz-watchcat-guard"

# The old 98-ttyd-safe-default used to disable ttyd on first boot.  It must not
# be present in the new image; the zz- migration script handles old UCI state.
if [ -e "$ROOTFS/etc/uci-defaults/98-ttyd-safe-default" ]; then
	fail "old 98-ttyd-safe-default is still present"
fi

echo "OK: ttyd enabled on @lan:7681, respawn present, migration/guard scripts present"
