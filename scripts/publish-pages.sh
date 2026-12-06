#!/usr/bin/env bash
# 把门户、选包页、救砖教程和本次生成的索引推到 gh-pages。
#
# 用法：
#   publish-pages.sh <json 目录> <提交说明>
#
# json 目录可以为空：里面没有 *.json 时只同步网页，gh-pages 上已有的
# 索引原样留着。出固件和「刷新索引」会放进新 json；只改门户文案时不必。
#
# 需要环境变量：GH_TOKEN、GITHUB_REPOSITORY、GITHUB_WORKSPACE、RUNNER_TEMP
#
# index.html 是门户（选包 / 救砖教程 / 仓库三张卡片），选包工具本体在
# packages.html。两条编译线各自一份 json，本脚本只覆盖传入目录里的那些，
# 另一条线的索引原样留着。
set -euo pipefail

if [ $# -ne 2 ]; then
  echo "用法: $0 <json 目录> <提交说明>" >&2
  exit 2
fi
PAGES=$1
MSG=$2

# gh-pages 是线上站点，只由 main 上的 workflow 发布。从别的分支触发时
# （比如带着新版教程的开发分支）那一份网页还没进主线，不能盖到线上去。
# 这里必须失败而不是 exit 0：否则 workflow 显示绿色，实际什么都没发布。
if [ -n "${GITHUB_REF_NAME:-}" ] && [ "$GITHUB_REF_NAME" != "main" ]; then
  echo "::error::workflow 在 $GITHUB_REF_NAME 分支上运行，只有 main 能发布 gh-pages"
  exit 1
fi

need() { [ -e "$1" ] || { echo "::error::缺少 $1"; exit 1; }; }
need "$GITHUB_WORKSPACE/portal/index.html"
need "$GITHUB_WORKSPACE/selector/index.html"
need "$GITHUB_WORKSPACE/guide/recovery-guide.html"
need "$GITHUB_WORKSPACE/guide/migrate-image.html"
need "$GITHUB_WORKSPACE/guide/img/board-serial.jpg"
need "$GITHUB_WORKSPACE/scripts/sync-models-table.py"

# 门户机型表以教程 1.2 为准，发布前再拷一次，避免只改了一边
python3 "$GITHUB_WORKSPACE/scripts/sync-models-table.py"

: "${RUNNER_TEMP:=/tmp}"
mkdir -p "$RUNNER_TEMP"
GH=$(mktemp -d "$RUNNER_TEMP/gh-pages.XXXXXX")
ASKPASS=$(mktemp "$RUNNER_TEMP/git-askpass.XXXXXX")
cleanup() {
  rm -rf "$GH"
  rm -f "$ASKPASS"
}
trap cleanup EXIT

# 不把 token 拼进 remote URL：URL 会出现在 git 报错、进程表和日志里。
# 用 GIT_ASKPASS 提供凭据，并关闭终端提示，认证失败时直接失败而不是等输入。
export GH_TOKEN
cat > "$ASKPASS" <<'EOF'
#!/bin/sh
case "$1" in
  *Username*) printf '%s\n' "x-access-token" ;;
  *Password*) printf '%s\n' "$GH_TOKEN" ;;
  *)          printf '%s\n' "" ;;
esac
EOF
chmod 700 "$ASKPASS"
export GIT_ASKPASS="$ASKPASS"
export GIT_TERMINAL_PROMPT=0

REMOTE="https://github.com/${GITHUB_REPOSITORY}.git"
GIT_TIMEOUT="${GIT_TIMEOUT:-120}"
git_net() { timeout "$GIT_TIMEOUT" git "$@"; }

clone_ok=0
if git_net clone --depth 1 --branch gh-pages "$REMOTE" "$GH"; then
  clone_ok=1
  echo "已有 gh-pages 分支"
fi

if [ "$clone_ok" -ne 1 ]; then
  # 区分“分支确实不存在”和“网络/认证失败”。只有 ls-remote 明确返回 2
  # （no matching ref）才允许新建仓库，避免网络抖动时用空站点覆盖线上。
  ls_rc=0
  git_net ls-remote --exit-code --heads "$REMOTE" refs/heads/gh-pages >/dev/null 2>&1 || ls_rc=$?
  if [ "$ls_rc" -ne 2 ]; then
    echo "::error::无法确认 gh-pages 分支状态（ls-remote rc=$ls_rc），拒绝新建仓库" >&2
    exit 1
  fi
  echo "gh-pages 不存在，新建"
  rm -rf "$GH"
  mkdir -p "$GH"
  git init -b gh-pages "$GH" >/dev/null
  git -C "$GH" remote add origin "$REMOTE"
fi

cd "$GH"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

stage() {
  # 整个函数都开 nullglob：下面两处通配（guide/img/*、recovery-guide_*.html）
  # 在文件被清空时会让 cp 因「不匹配」失败，set -e 直接终止发布。
  shopt -s nullglob
  cp "$GITHUB_WORKSPACE/portal/index.html" "$GH/index.html"
  cp "$GITHUB_WORKSPACE/selector/index.html" "$GH/packages.html"
  cp "$GITHUB_WORKSPACE/guide/recovery-guide.html" "$GH/recovery-guide.html"
  cp "$GITHUB_WORKSPACE/guide/migrate-image.html" "$GH/migrate-image.html"
  # 教程与门户的图片都按相对路径 img/ 引用，统一放到站点根下
  mkdir -p "$GH/img"
  cp "$GITHUB_WORKSPACE"/guide/img/* "$GH/img/"
  # 旧版存档：recovery-guide_<版本>.html 一律带上，由新版教程里的「旧版」
  # 卡片链过去。文件名进 URL，改名会断链。
  cp "$GITHUB_WORKSPACE"/guide/recovery-guide_*.html "$GH/"
  # 没有新 json 就不动已有索引，只刷网页
  jsons=( "$PAGES"/*.json )
  if [ ${#jsons[@]} -gt 0 ]; then
    cp "${jsons[@]}" "$GH/"
  else
    echo "本次不更新索引 json"
  fi
  touch "$GH/.nojekyll"
  git add -A
  shopt -u nullglob
}

# 两条线同时推时后推的那个会被拒。浅克隆上 rebase 不可靠，
# 改为丢掉本地提交、取回最新的 gh-pages，再把本次文件重新叠上去。
for try in 1 2 3; do
  stage
  if git diff --cached --quiet; then
    echo "页面无变化，跳过提交"
    exit 0
  fi
  git commit -m "$MSG"
  if git_net push origin gh-pages; then
    break
  fi
  if [ "$try" = 3 ]; then
    echo "::error::推送 gh-pages 连续三次失败"
    exit 1
  fi
  echo "推送被拒，多半是并发构建先提交了，取最新重来"
  git_net fetch --depth 1 origin gh-pages
  git reset --hard FETCH_HEAD
done

OWNER=$(echo "$GITHUB_REPOSITORY" | cut -d/ -f1 | tr 'A-Z' 'a-z')
NAME=$(echo "$GITHUB_REPOSITORY" | cut -d/ -f2)
echo "门户已更新：https://$OWNER.github.io/$NAME/"
echo "选包页：https://$OWNER.github.io/$NAME/packages.html"
echo "迁移镜像生成器：https://$OWNER.github.io/$NAME/migrate-image.html"
