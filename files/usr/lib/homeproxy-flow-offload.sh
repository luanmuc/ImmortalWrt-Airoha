#!/bin/sh
# Toggle firewall flow offload for HomeProxy.
# Exit codes: 0 = changed, 1 = already at requested state, 2 = error.
set -u

want="${1:-}"
case "$want" in
	0|1) ;;
	*) exit 2 ;;
esac

uci -q show 'firewall.@defaults[0]' >/dev/null 2>&1 || exit 2

cur_sw="$(uci -q get 'firewall.@defaults[0].flow_offloading' 2>/dev/null)"
cur_hw="$(uci -q get 'firewall.@defaults[0].flow_offloading_hw' 2>/dev/null)"
[ "$cur_sw" = "$want" ] && [ "$cur_hw" = "$want" ] && exit 1

uci -q set "firewall.@defaults[0].flow_offloading=$want" || exit 2
uci -q set "firewall.@defaults[0].flow_offloading_hw=$want" || exit 2
uci -q commit firewall || exit 2

exit 0
