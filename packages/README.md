# packages/

这个目录只保留说明文件，不放插件源码。

## 单包插件

下面这些单包/子目录仓库由 `build.sh` 在编译前 clone/fetch 到 `packages/`，再由 `src-link loong` 挂成 feed：

| 包 | 仓库 | 拉取路径 |
| --- | --- | --- |
| `luci-app-airoha-npu` | <https://github.com/luanmuc/luci-app-airoha-npu> | `packages/luci-app-airoha-npu/` |
| `luci-app-jianguoyun-backup` | <https://github.com/luanmuc/luci-app-jianguoyun-backup> | `packages/luci-app-jianguoyun-backup/` |
| `luci-app-systools` | <https://github.com/luanmuc/luci-app-systools> | `packages/luci-app-systools/` |
| `luci-app-ddnsto` + `ddnsto` | <https://github.com/kenzok8/openwrt-packages> | `packages/luci-app-ddnsto/`、`packages/ddnsto/` |
| `luci-app-vantage` 仪表盘/流量 + 主题 | <https://github.com/anothaDev/luci-theme-vantage> | `packages/luci-app-vantage*/`、`packages/luci-theme-vantage/` |

其中 `luci-app-ddnsto`、`ddnsto`、Vantage 仪表盘/主题及流量扩展由 `scripts/sync-thirdparty.sh` 做稀疏拉取：只取需要的子目录，不把上游整仓带进来（kenzok8 那边也避免和官方 feed 的同名包冲突）；这些目录同样不提交到构建仓。

- 本地 `build.sh`：编译前 clone/fetch 到对应路径
- CI：三个自维护单包用 `actions/checkout` 拉取；DDNSTO/Vantage 在 `Install Feeds` 前用 `scripts/sync-thirdparty.sh` 稀疏拉取
- 更新方式：各仓库 `main` 更新后，下次编译自动使用最新提交；`--no-update` 时沿用当前副本
- 实际使用的提交会打印在编译日志里

`build.sh` 与 CI 会把整个 `packages/` 通过下面的方式挂成源码树的 feed：

```text
src-link loong <构建仓绝对路径>/packages
```

之后执行 `./scripts/feeds update -a && ./scripts/feeds install -a`，上述单包插件会随 `loong` feed 一起装上。

## AdGuardHome

`openwrt-adguardhome` 是多包仓库（`adguardhome` + `luci-app-adguardhome-tk`），不放进 `packages/`，直接用独立 feed：

```text
src-git adguardhome https://github.com/luanmuc/openwrt-adguardhome.git;main
```

编译时 `feeds update -a` 会拉取最新 `main`；`feeds install -a` 之后会卸掉官方 `packages`/`luci` 里的同名包，再强制安装独立仓的 `adguardhome` 和 `luci-app-adguardhome-tk`，避免同名包互相覆盖。

插件详细说明、版本历史和许可证都在各自独立仓库里，不在构建仓重复维护。
