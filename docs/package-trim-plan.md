# 用户态包精简计划

> **结论（2026-12-02 用户决定）：全部保留，不执行任何精简。** 本文档仅作为分析记录留档。
> 状态：未修改任何配置。内核模块与用户态包均保持现状。

---

原分析记录如下。
> 依据：上一版 Release `XG-040G-MD-ubi-auto-20261130-1` 的真实 manifest 与 `Packages.tar.gz` 实测量。
> 当前固件：`sysupgrade.itb` 19.1 MB（20,029,715 字节）。

## 已确认可删

| 包 | 实测体积 | 删因 | 替代 | 风险 |
|---|---|---|---|---|
| `bind-dig` | 54 KB | 显式配置，仅为一个 DNS 查询命令 | busybox `nslookup`（`BUSYBOX_DEFAULT_NSLOOKUP=y` + `FEATURE_NSLOOKUP_BIG=y`，完整版） | 无 |
| `bind-libs` | 1228 KB | `bind-dig` 的独占依赖，随 dig 一起消失 | — | 无 |

**小计：1282 KB（1.25 MB）**

### 验证依据

- manifest 中 bind 相关仅 `bind-dig` 与 `bind-libs`，`bind-check`/`bind-client`/`bind-delv`/`bind-dnssec`/`bind-host` 均未编入 → `bind-libs` 无第二使用者
- `bind-dig` 的 Makefile：`DEPENDS:=+bind-libs +@OPENSSL_WITH_EC`
- `ddns-scripts` 依赖为 `+ddns-scripts-services +resolveip +ip`，**不含 dig** → DDNS 功能不受影响
- `resolveip` 为 busybox applet（feed 中无独立包，`utils/resolveip` 返回 404）
- busybox 完整版 nslookup 能力：A/AAAA/MX/TXT/NS/CNAME/SOA、指定 DNS 服务器、超时与重试
- 能力差距：`dig` 独有完整响应结构（flags/authority/additional）、`+trace`、批量查询

## 待逐个核实

| 包 | 实测体积 | 初步判断 | 待验证点 |
|---|---|---|---|
| `stress-ng` | 945 KB | 可删 | 有无包依赖它 |
| `bash` | 484 KB | 待定 | 有无脚本 hardcode `#!/bin/bash` |
| `curl` + `libcurl4` | 353 KB | 可删（已排除依赖者） | `attendedsysupgrade-common` 仅依赖 `+rpcd +rpcd-mod-rpcsys`；`luci-app-attendedsysupgrade` 内无 curl 调用（代码搜索命中 0）；`ddns-scripts` 用 `resolveip` 不用 curl |
| `ethtool-full` | 249 KB | 可换精简版 | feed 中是否存在 `ethtool`（非 full） |
| `e2fsprogs` + `libext2fs2` | 365 KB | 待定 | 是否只服务于 ext4 格式化 |
| `tcpdump-mini` | 158 KB | 建议保留 | 排障刚需 |
| `htop` | 131 KB | 可删 | busybox `top` 默认 y，可替代 |
| `unzip` | 114 KB | **不可删** | busybox `UNZIP` 默认 **n**，无内置替代 |
| `lsblk` | 81 KB | **不可删** | busybox `LSBLK` 默认 **n**，无内置替代 |
| `lsof` | 75 KB | **不可删** | busybox `LOF` 默认 **n**，无内置替代 |
| `openssh-sftp-server` | 61 KB | 可选 | 是否用 sftp 传输 |
| `mtr-json` | 40 KB | 可选 | — |
| `iftop` | 25 KB | 可选 | `nlbwmon` 已在 |

## 执行方式（待定稿）

修改 `config/xg-040g-md-master.config`：将对应 `CONFIG_PACKAGE_xxx=y` 改为 `# CONFIG_PACKAGE_xxx is not set`，或在 workflow 的 `Load Custom Configuration` 步骤追加 `-D` 覆盖。

## 备注

- 内核模块精简（iptables 栈 260 KB、sctp 154 KB 等）本轮不动，用户要求先处理用户态。
- 精简的收益不在省空间（256 MB NAND），而在减少攻击面与依赖复杂度。
