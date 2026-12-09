[English](README.en.md)

给 Airoha 方案光猫用的 ImmortalWrt 固件，网页 U-Boot 能在浏览器里刷机、救砖。

**[下载固件](https://github.com/luanmuc/ImmortalWrt-Airoha/releases)** · **[网页 U-Boot 指南](https://luanmuc.github.io/ImmortalWrt-Airoha/recovery-guide.html)** · **[工具入口](https://luanmuc.github.io/ImmortalWrt-Airoha/)**（选包 / 教程）


## 支持机型

Nokia XG-040G-MD、Nokia XG-040G-MF、Nokia XG-140G-MD、Nokia XG-140G-MF、Nokia XG-040G-TF、ZNXT ZN504XG-D、ZNXT ZN515XG-D、FiberHome HG5382A（闪存按 ECC4 读写，与 pbs05/uboot-an758x 相同，改 ECC4 后待实机验证；从原厂迁移首次须在网页 U-Boot 勾「重建 UBI」连同固件与 FIP 一起刷，从 pbs05 迁移可不重建；装过本项目 ECC8 版本的须像首次迁移一样经串口换引导并重建 UBI）

![网页 U-Boot](img/web-uboot.png)

![LuCI 概览](img/immortalwrt.png)

## 刷机之前

> [!WARNING]
> **准备好 USB-TTL 串口，随时准备救砖。** 刷之前务必做整片 flash 备份：`ri`（MAC、序列号）和 `bosa`（光模块校准）每台机器独有，丢了没有地方找回；ZN504XG-D 对应的是 `reservearea`，HG5382A 用 [fiberhome-factory](https://github.com/pbs05/fiberhome-factory) 从原厂备份生成 `factory` 卷镜像。

- [获取超级密码](https://www.right.com.cn/FORUM/thread-8440823-1-1.html)
- [拆机、刷机、配置、原厂分区备份教程](https://www.right.com.cn/forum/thread-8467912-1-1.html)
- [原厂备份与刷回原厂](docs/backup-and-restore.md)

## Web 终端（ttyd）

- `ttyd` 默认启用，绑定 `@lan` 的 `7681` 端口，LuCI 的“终端”页直接内嵌 `http://<后台地址>:7681`（默认 `192.168.123.1`）。
- 首次登录 root 没有密码时，LAN 内任何人都能打开这个终端并拿到 root shell。请在第一台设备接入前设置 root 密码；不需要终端时，执行：

```sh
uci set ttyd.@ttyd[0].enable='0'
uci commit ttyd
/etc/init.d/ttyd stop
/etc/init.d/ttyd disable
```

## 第三方 apk 源（kenzok8 / dllkids）

镜像里预置了 kenzok8 的 apk 源（`down.dllkids.xyz`），装第三方插件不用再手工加源装公钥：

- 源写在 `files/etc/apk/repositories.d/customfeeds.list`：
  `https://down.dllkids.xyz/openwrt-feed/25.12/aarch64_cortex-a53/packages.adb`
- 公钥在 `files/etc/apk/keys/dllkids-feed.pub.pem`，sha256 `ea9dd08b…`
- 构建后可用 `scripts/verify-apk-feed-rootfs.sh <rootfs>` 校验公钥指纹、源行数和占位注释有没有被盖掉

几个边界：

- 这条源只对应 25.12 分支和 `aarch64_cortex-a53`。上游切到 26.x 后目录会变，需要同步改 `customfeeds.list` 里的路径。
- 公钥进镜像等于长期信任这把 key 签的包。不想用就注释掉 `customfeeds.list` 里那一行再 `apk update`，公钥留着不影响别的源。
- 源里带 `kmod-*` 的包是按作者内核编的，和本仓自编译的 `6.18.x` 不保证 ABI 一致，装之前先看依赖；纯二进制和 LuCI 包不受影响。
- `files/` 在打包最后一步覆盖进镜像，sysupgrade 刷整包会自动带上，不需要额外写 `/etc/sysupgrade.conf`。

## 选哪个变体

固件分两种分区布局，Release 标题里带着，例如 `XG-040G-MD-ubi-auto-20260906-58`。

| 变体 | 引导程序 | rootfs 空间 | 能回原厂 |
| --- | --- | --- | --- |
| **`ubi`（推荐）** | 网页 U-Boot，浏览器里刷机、救砖 | **255.875 MB** | 有整片备份时，网页里整片写回 |
| `stock` | 原厂引导，不动 | 129 MB | 能 |

分区表与刷机方式见[设备变体](docs/variants.md)。

## 刷机（`ubi`）

| 情况 | 怎么做 |
| --- | --- |
| 第一次刷 | 接一次串口传两个引导文件，之后全在网页里：[指南第 2 章](https://luanmuc.github.io/ImmortalWrt-Airoha/recovery-guide.html#serial) |
| 系统能进，想升级 | 在系统里用 `sysupgrade`，保留配置 |
| 刷坏了 / 起不来 | 上电 1~2 秒后按住 reset，面板灯呈流水效果就进了恢复页，浏览器重刷：[指南第 3 章](https://luanmuc.github.io/ImmortalWrt-Airoha/recovery-guide.html#enter) |
| 想回原厂 | 恢复页「刷回原厂」写回整片备份：[指南 3.6](https://luanmuc.github.io/ImmortalWrt-Airoha/recovery-guide.html#restore) |

## 自己编译

本仓库只放编译配置、CI、网页和选包工具；NPU、坚果云、工具箱和 AdGuardHome 等自维护插件在编译时从各自独立仓库拉取。固件源码在 [luanmuc/immortalwrt](https://github.com/luanmuc/immortalwrt) 的 `master-airoha` 分支（immortalwrt `master`，内核 6.18），机型支持和 U-Boot 补丁都在源码树里。

1. Fork 本仓库，在 Actions 页面启用 workflow。
2. `Actions → ImmortalWrt-Airoha → Run workflow`。**当前 CI 矩阵只编 `xg-040g-md`**；`xg-040g-mf` / `xg-040g-tf` / `zn504xg-d` / `hg5382a` 的配置和 `build.sh -D` 已支持，但要在 workflow 的 `matrix.device` 里显式加入机型才会在 Actions 里并行编。再选变体。内存容量默认[自适应](docs/variants.md#内存容量)，不用管；后台地址默认 `192.168.123.1`，要换就在「后台地址」里填；只对仍是出厂地址的机器生效。
3. 约 1~2 小时后出固件，去向由「发布方式」决定：
   - `auto`（默认）：main 上编 `master-airoha` 发到本仓库的 Releases；别的分支只传 Artifact。
   - `prerelease`：发 Release 但标 pre-release，不盖 Latest，也不进教程的下载列表。
   - `artifact`：只传 Artifact，适合客户定制。在该次运行页面底部下载（需登录 GitHub），保留 30 天。

有闲置的 Linux 机器，也可以本地一条命令 `./build.sh` 编，参数和 `Run workflow` 的输入对应，`-D` 另支持五款机型：见[本地编译](docs/local-build.md)。

## 文档

**使用**

| 文档 | 内容 |
| --- | --- |
| [U-Boot 网页救砖](docs/uboot-http-recovery.md) | 网页 U-Boot 的技术细节：页面结构、首次迁移、灯语、补丁清单 |
| [设备变体](docs/variants.md) | `ubi` 与 `stock` 的分区布局、引导差异、内存容量自适应 |
| [自定义软件包](docs/packages.md) | 内置了哪些包、选包页怎么用、刷完还能不能补装 |
| [LED 行为](docs/leds.md) | 面板灯与网口灯的含义，怎么改 |
| [原厂备份与刷回原厂](docs/backup-and-restore.md) | 原厂分区表、整片备份步骤、回原厂的几条路 |
| [已知问题：USB2 口带不动 USB3 U 盘](docs/usb2-port-issue.md) | 已排除的假设、寄存器数据、下次从哪接手 |
| [已知问题：串口迁移后软件重启卡在 Press x](docs/warm-reset-press-x.md) | strap 上电锁存的根因、实测数据、试过的路线、待做的提示 |
| [已知问题：2.5G 口偶发收不到包](docs/lan1-en8811h-boot-race.md) | 重启即恢复；现场计数、已排除的方向、复现矩阵 |

**开发与维护**

| 文档 | 内容 |
| --- | --- |
| [本地编译](docs/local-build.md) | 机器要求、完整步骤、增量重编、拉回产物 |
| [源码分支与跟进上游](docs/branches.md) | 只维护一条线；rebase 流程 |
| [跟进上游：漂移检查](docs/upstream-drift.md) | rebase 看不见的上游变动怎么抓 |
| [master-airoha 迁移说明](docs/master-airoha-migration.md) | 这条线是怎么整理出来的，历史参考 |

## 致谢与来源

- 编译脚本最初基于 [dalutou/OpenWrt-for-XG-040G-MD](https://github.com/dalutou/OpenWrt-for-XG-040G-MD)，25.12 线来自 [fzs209](https://github.com/fzs209) 的实测快照，之后持续改写，与两者已相差很大。
- 前身是 `ImmortalWrt-XG-040G-MD`（旧仓已不可访问，404，不再提供链接）：完整提交历史、25.12 线与 tcboot 变体都留在那边，不再更新。本仓库从一个提交起步，许可证仍是 MIT，保留原作者的版权声明。
- 固件源码 [luanmuc/immortalwrt](https://github.com/luanmuc/immortalwrt) fork 自官方 [immortalwrt/immortalwrt](https://github.com/immortalwrt/immortalwrt)，机型支持叠在上游 master 之上。
- 闪存：内核由上游 6.18 支持 SkyHigh S35ML02G300 与复旦微 FM25G01B / FM25G02B；官方 UBI U-Boot（2026.07）只带 SkyHigh，复旦颗粒的 `120`、`121` 两个补丁在源码树里。
- NPU 固件加载报错（`Direct firmware load for airoha/en7581_npu_rv32.bin failed with error -2`）按 [这篇分析](https://github.com/xiangtailiang/OpenWrt-for-XG-040G-MD/blob/main/docs/npu-firmware-load.md) 修复。
