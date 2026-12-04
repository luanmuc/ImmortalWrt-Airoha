#!/bin/sh
# Rebuild HomeProxy's URLTest group from all imported nodes.
# Called after subscription updates; URLTest probes latency and switches
# automatically, but it does not delete dead nodes.
[ -x /etc/init.d/homeproxy ] || exit 0
[ "$(uci -q get homeproxy.config.auto_urltest)" = "0" ] && exit 0
[ "$(uci -q get homeproxy.config.routing_mode)" = "custom" ] && exit 0

nodes="$(uci -q show homeproxy 2>/dev/null | sed -n 's/^homeproxy\.\([^.=]*\)=node$/\1/p')"
[ -n "$nodes" ] || exit 0

uci -q set homeproxy.config.main_node='urltest'
uci -q delete homeproxy.config.main_urltest_nodes
for node in $nodes; do
	uci -q add_list homeproxy.config.main_urltest_nodes="$node"
done
uci -q set homeproxy.config.main_urltest_interval='180'
uci -q set homeproxy.config.main_urltest_tolerance='50'
uci -q set homeproxy.config.main_udp_node='same'
uci -q commit homeproxy || exit 1

/etc/init.d/homeproxy restart >/dev/null 2>&1
logger -t homeproxy-urltest "URLTest rebuilt with $(printf '%s\n' "$nodes" | wc -w) node(s)"
exit 0
