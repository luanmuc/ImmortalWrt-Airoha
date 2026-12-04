# packages/

这个目录只保留说明文件，不放 NPU 包源码。

`luci-app-airoha-npu` 由独立仓库维护：

- 仓库：<https://github.com/luanmuc/luci-app-airoha-npu>
- 默认分支：`main`
- 编译路径：`packages/luci-app-airoha-npu/`
- 本地 `build.sh` 编译前会 clone/fetch 到该路径；CI 用 `actions/checkout` 拉取
- 更新方式：插件仓 `main` 更新后，下次编译自动使用最新提交；`--no-update` 时沿用当前副本
- 实际使用的提交会打印在编译日志里

`build.sh` 与 CI 仍会把整个 `packages/` 通过下面的方式挂成源码树的 feed：

```text
src-link loong <构建仓绝对路径>/packages
```

之后执行 `./scripts/feeds update loong && ./scripts/feeds install -a -p loong`。
NPU 包的详细说明、版本历史和许可证都在独立仓库里，不在构建仓重复维护。
