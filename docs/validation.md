# 配置修复与验证

验收日期：2026-11-05。详细记录见 [机器可读验证结果](evidence/validation-2026-11-05.json)。

## 当前实际分流迁移（2026-12-19）

新的原生 Mihomo 和 subconverter 路由与当前 Surge 公共片段对齐，详见 [迁移及验证记录](active-clash-routing.md)。下文是 2026-11-05 的历史验收，不能作为新规则的验收结果。

## 修复结果

- 保留 `rules/<类别>/` 作为规则源，生成 `rules/generated/mihomo/`、`surge/`、`surge-ios/` 三套产物。`manifest.json` 记录源 SHA-256、输出路径、数量和逐条排除原因。
- Mihomo 排除 11 条 HTTP 专用规则，包含嵌套 `USER-AGENT` 的整条逻辑规则；没有抽掉条件后扩大匹配。Surge Mac 完整保留源规则，iOS 版另排除 15 条进程规则。两端不支持的能力没有伪造等效规则。
- 原域名集保持原文件和许可证；Mihomo 生成 classical text：裸域名映射 `DOMAIN`，前导点映射 `DOMAIN-SUFFIX`，保留根域及多级子域覆盖。Surge 用原文件作为 DOMAIN-SET。
- 修正 Google YAML 中误拼接的 `payload:`、Valorant 的 `IP-CIRD` 和缺失逗号；Valorant 改为无策略的 classical payload，由引用者明确指定 `GAME`，保持默认不启用。
- 保序去重 AI、Surge AI、哔哩哔哩和微信规则；不按字母排序，不删除仅语义上可能重叠的规则。AI 两份内容一致性纳入回归检查。
- 8 个网段按原掩码规范为网络地址，见 [规范化记录](cidr-normalizations.json)。测试确认新旧 CIDR 的地址集合相同。Valorant 的两个 `/4` 范围仍很大，保留以避免猜测作者意图；未加入默认分流。
- 转换器改用明确的 `surge:` 文本输入，去掉重复 Twitch 引用，兜底使用内联 `[]MATCH`。原策略组筛选、业务顺序、DIRECT 和 REJECT 意图保留。
- 基础配置将 `fake-ip-filter` 移入 `dns`，将无效 `proxy-nameserver` 改为 `proxy-server-nameserver`，移除不支持的 `dns.cache.enable`。不能将旧字段“禁用 DNS 缓存”的意图宣称为已实现。
- 用 `nameserver-policy` 的 `geosite:gfw` 引用原 fallback 服务器列表，替代已弃用的 `fallback-filter.geosite`；其他原有 DNS 选择及通配范围保留。
- 删除基础配置中的字面量控制密钥，将控制接口限制到回环地址。原 LAN、TUN 部署配置保留；本次测试不会启动该基础配置的 TUN。
- 原 1206 行注释模板移入 [历史参考](reference/legacy-template.md)，修正裸星号和证书字段拼写，但其占位值仍不适合运行。`clash/template.yaml` 现在是可解析的原生配置，并新增 Surge Mac/iOS 主配置。

原生模板没有真实订阅节点，各代理组用 `REJECT` 明确占位。使用前在本地加入节点；这不会替换现有 subconverter 的节点筛选规则。服务源文件可以包含平台专用语法，客户端应订阅生成目录，不能再默认认为源 `.yaml` 全部可直接使用。

## 可重复执行的命令

需要 Python 3.10+：

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
.venv/bin/python scripts/build_rules.py
.venv/bin/python scripts/build_rules.py --check
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/validate.py
```

最后一条不带内核参数，只做静态验证，并将原生检查记录为 `not_run`。完整验证：

```sh
.venv/bin/python scripts/validate.py \
  --mihomo clash_software/mihomo \
  --surge-cli /Applications/Surge.app/Contents/Applications/surge-cli

.venv/bin/python scripts/check_converter.py \
  --directory clash_software/subconverter \
  --mihomo clash_software/mihomo

git diff --check
```

二进制不入库。本次使用 [Mihomo v1.19.33](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.33) 的 Darwin arm64 发布文件，以及 [subconverter v0.9.0](https://github.com/tindy2013/subconverter/releases/tag/v0.9.0) 的 Darwin arm64 压缩包。Mihomo 下载内容与 GitHub release asset 的 SHA-256 digest 核对一致；两份下载地址和摘要均记录于验收 JSON。其他系统选择相应官方构建，重新记录版本及结果。Surge CLI 随本机 Surge 安装提供。

验证脚本在临时目录准备依赖和本地规则，结束后关闭测试进程并清理目录。Mihomo 首次解析 ASN 规则可能下载 `ASN.mmdb`，因此完整测试并非完全离线。运行分流测试仅监听回环地址，不设置系统代理、不启用 TUN 或 MITM；真实服务域名请求由本地模拟上游终止，DIRECT 用例也定向回环服务。转换测试同样使用回环 HTTP 服务器和虚构节点，未读取真实订阅。

## 已通过的检查

| 检查 | 结果与范围 |
| --- | --- |
| 静态验证 | 24 份源规则集、75 个生成文件；格式、CIDR、引用、顺序、兜底和兼容性排除检查通过 |
| 回归测试 | 7 项通过：域名集语义、嵌套 HTTP 条件、进程平台差异、参数位置、错误输入、CIDR 集合保持、无静默规则丢失 |
| Mihomo v1.19.33 | 原生模板、全部 109685 条 Mihomo 规则展平后的主规则、合并基础配置均通过 `-t` |
| Mihomo provider 运行加载 | 24 个本地 provider 全部加载；实际 `ruleCount` 与 manifest 逐一相等 |
| Mihomo 路由命中 | 12 个回环模拟请求通过：SCHOLAR、PROXY、NETFLIX、DISNEY、HBOMAX、兜底、DIRECT，以及广告根域/子域拒绝 |
| Surge Mac 6.9.1 build 12290 | Mac 主配置和全部 109696 条规则展平配置通过 `surge-cli --check` |
| iOS 产物静态兼容检查 | iOS 主配置和 109681 条规则通过 **Mac** 解析器；进程规则已剔除，不代表 iOS 真机验收 |
| subconverter v0.9.0 | 真实转换输出 108877 条主规则，与预期内容和顺序完全一致；虚构节点进入全部原有组；输出通过 Mihomo `-t` |

总数包含不同服务文件之间的重复域名，这是保留服务划分的结果，不是全局去重后的唯一域名数。所有规则均作语法验证，但只有原转换配置中的服务默认进入分流；游戏和其他未接入服务保持按需启用。

## 验收边界与发布

- 旧 Dreamacro Clash 内核未验证。原生模板、DNS 字段和部分规则使用 Mihomo 能力，不承诺旧 Clash 兼容。
- Surge 5、Surge iOS 实机、真实节点出口、DNS 服务器可达性、真实 TUN/IPv6 网络接管、HTTP/MITM 业务场景均未做运行验收。Mac CLI 检查不能替代这些结果。
- HTTP 专用规则仅在 Surge 能看见相应 HTTP 属性时有效，HTTPS 的完整 URL 通常需要额外解密条件；本次没有启用 MITM。
- 所有远程地址仍指向仓库 `jiusi` 分支。本次只修改本地，未提交或推送；发布时需将生成规则、manifest、模板与转换配置一并发布。验证通过的是工作区本地内容，不是远程旧文件。
- `rules/match.yaml` 保留为历史转换输入，但已不被当前配置引用。维护指南中的首次调研快照不再代表当前问题状态。
