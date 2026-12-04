#!/usr/bin/env bash
#
# 拉取第三方 LuCI 插件到 packages/，由 src-link loong 挂成 feed。
#
# 只取需要的子目录，不把 kenzok8 整仓带进来，避免与官方 feed 的同名包冲突；
# packages/ 下这些目录已加入 .gitignore，不提交源码副本。
#
# 用法：scripts/sync-thirdparty.sh [构建仓根目录]
#
set -euo pipefail

ROOT="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
PACKAGES="$ROOT/packages"

DDNSTO_REPO_URL="${DDNSTO_REPO_URL:-https://github.com/kenzok8/openwrt-packages.git}"
DDNSTO_REPO_REF="${DDNSTO_REPO_REF:-master}"
VANTAGE_REPO_URL="${VANTAGE_REPO_URL:-https://github.com/anothaDev/luci-theme-vantage.git}"
VANTAGE_REPO_REF="${VANTAGE_REPO_REF:-main}"

TMP="$(mktemp -d "${TMPDIR:-/tmp}/openwrt-thirdparty.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$PACKAGES"

sync_sparse() {
    local name="$1" url="$2" ref="$3"
    shift 3
    local work="$TMP/$name"

    echo "==> 拉取 $name：$url（$ref）"
    rm -rf "$work"
    git clone --depth 1 --filter=blob:none --sparse \
        --branch "$ref" "$url" "$work" >/dev/null
    git -C "$work" sparse-checkout set "$@" >/dev/null

    for pkg in "$@"; do
        [ -d "$work/$pkg" ] || {
            echo "错误: $name 中找不到目录 $pkg" >&2
            exit 1
        }
        rm -rf "$PACKAGES/$pkg"
        cp -a "$work/$pkg" "$PACKAGES/$pkg"
        echo "    已同步 packages/$pkg"
    done
}

# DDNSTO：LuCI 前端 + 预编译服务端二进制包
sync_sparse kenzok8 "$DDNSTO_REPO_URL" "$DDNSTO_REPO_REF" \
    ddnsto luci-app-ddnsto

# Vantage：仪表盘 + 流量扩展 + 主题；APS 与 Tailscale 卡片不拉
sync_sparse vantage "$VANTAGE_REPO_URL" "$VANTAGE_REPO_REF" \
    luci-app-vantage \
    luci-app-vantage-traffic \
    luci-theme-vantage

echo "==> 第三方插件同步完成"
