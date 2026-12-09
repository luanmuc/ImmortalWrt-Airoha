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
TURBOACC_REPO_URL="${TURBOACC_REPO_URL:-https://github.com/chenmozhijin/turboacc.git}"
TURBOACC_REPO_REF="${TURBOACC_REPO_REF:-luci}"

TMP="$(mktemp -d "${TMPDIR:-/tmp}/openwrt-thirdparty.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$PACKAGES" "$TMP/stage" "$TMP/backup"
SYNCED=()

export GIT_TERMINAL_PROMPT=0

sync_sparse() {
    local name="$1" url="$2" ref="$3"
    shift 3
    local work="$TMP/$name"

    echo "==> 拉取 $name：$url（$ref）"
    rm -rf "$work"
    timeout 300 git clone --depth 1 --filter=blob:none --sparse \
        --branch "$ref" "$url" "$work" >/dev/null
    git -C "$work" sparse-checkout set "$@" >/dev/null

    for pkg in "$@"; do
        [ -d "$work/$pkg" ] || {
            echo "错误: $name 中找不到目录 $pkg" >&2
            exit 1
        }
        # 先全部放进临时 stage；任何仓库失败都不会碰 packages/。
        rm -rf "$TMP/stage/$pkg"
        cp -a "$work/$pkg" "$TMP/stage/$pkg"
        SYNCED+=("$pkg")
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

# Turbo ACC：只要 LuCI 前端（Flow Offload / FullCone / BBR 开关）。
# SFE 的 shortcut-fe 内核包与 hack 补丁不拉 —— 见 config 里的说明。
sync_sparse turboacc "$TURBOACC_REPO_URL" "$TURBOACC_REPO_REF" \
    luci-app-turboacc

# 所有下载和目录校验都成功后才替换 packages/。先把旧目录移到 backup，
# 替换中途失败则恢复，避免留下“ddnsto 已更新、vantage 还是旧的”半套状态。
restore_backup() {
    local pkg
    for pkg in "${SYNCED[@]}"; do
        rm -rf "${PACKAGES:?}/$pkg"
        if [ -e "$TMP/backup/$pkg" ]; then
            cp -a "$TMP/backup/$pkg" "$PACKAGES/$pkg"
        fi
    done
}

for pkg in "${SYNCED[@]}"; do
    if [ -e "$PACKAGES/$pkg" ]; then
        # 用复制而不是移动：后面任何一步失败时，旧目录仍完整，
        # trap 清理临时目录也不会把唯一一份旧插件带走。
        cp -a "$PACKAGES/$pkg" "$TMP/backup/$pkg"
    fi
done

for pkg in "${SYNCED[@]}"; do
    rm -rf "${PACKAGES:?}/$pkg"
    if ! cp -a "$TMP/stage/$pkg" "$PACKAGES/$pkg"; then
        echo "错误: 替换 packages/$pkg 失败，回滚本次同步" >&2
        restore_backup
        exit 1
    fi
    echo "    已同步 packages/$pkg"
done

echo "==> 第三方插件同步完成"
