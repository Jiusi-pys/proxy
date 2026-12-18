# Clash 与 Surge 配置和规则维护指南

核对日期：2026-11-05。适用对象：本仓库配置、规则列表及订阅转换配置的维护者。

本仓库按“客户端与版本 → 文件格式 → 规则语义 → 引用关系 → 实际命中”依次验证。文件扩展名不能证明格式，能加载也不能证明规则生效。示例用于说明结构，示例域名和策略须按实际用途替换。


## 当前维护入口

2026-12-19 更新：Mihomo 原生与订阅转换分流以实际 Surge 公共片段为准；通用 Surge 模板仍使用原有目录规则。见 [实际分流迁移](active-clash-routing.md)。下文关于转换器文本规则输入与路由清单的旧描述仅对应历史通用模板。

修复后使用 `scripts/build_rules.py` 从 `rules/<类别>/` 生成三套客户端产物，`rules/generated/manifest.json` 记录来源摘要、条目数和每项兼容性排除。Mihomo 入口为 `clash/template.yaml`；Surge Mac/iOS 入口为 `surge/template.conf` 和 `surge/template-ios.conf`。两端模板的代理组默认 `REJECT`，须本地加入节点。原转换器分组筛选仍保留。

完整修复记录、运行命令和验收范围见 [验证说明](validation.md)。下文的格式原理仍适用，标为“快照”的表格描述首次调研状态。

## 官方资料与适用范围

| 对象 | 一手资料 | 使用边界 |
| --- | --- | --- |
| Clash 原项目 | [Dreamacro/clash](https://github.com/Dreamacro/clash) | 本次访问返回 404；不能据此复原其全部版本能力，也不能把后继内核的功能归给旧 Clash |
| Mihomo | [配置语法](https://wiki.metacubex.one/handbook/syntax/)、[全局配置](https://wiki.metacubex.one/config/general/) | 本仓库 Clash 侧主要维护参考；记录内核版本，不能只写 GUI 名称 |
| Surge | [官方手册](https://manual.nssurge.com/)、[Profile 格式](https://manual.nssurge.com/profile/format.html) | 区分 Mac/iOS 和具体版本；在线手册包含晚于 Surge 5 的功能 |
| subconverter | [项目维护者文档](https://github.com/tindy2013/subconverter/blob/master/README-cn.md) | 第三方转换器自己的规范，不是 Clash 或 Surge 原生配置规范 |

## 调研时的文件格式快照

| 路径 | 当前内容 | 维护方法 |
| --- | --- | --- |
| `clash/template.yaml` | 带大量注释和占位值的 YAML 配置参考 | 提取需要的字段，不能直接视为可运行成品 |
| `clash/remote/basic.yaml` | 转换使用的 YAML 基础配置 | 与生成后的节点、策略组、规则合并验证 |
| `clash/remote/clash.ini` | `[custom]`、`ruleset=`、反引号分组表达式 | 交给 subconverter；不能导入 Surge 当作 Profile |
| `rules/scholar/ai.yaml`、`google.yaml` | `payload:` 包裹的 classical YAML | Mihomo 使用 `behavior: classical`、`format: yaml`；规则类型仍须兼容 |
| `rules/scholar/ai_apple.yaml`、`surge_ai.yaml` 等 | 不含策略的逐行规则文本 | Surge 外部 RULE-SET，或兼容子集的 Mihomo classical/text |
| `rules/ad/ad.yaml` | 107594 条纯域名条目，含前导点 | 按域名集合语义处理；保留上游来源、许可证和更新信息 |
| `rules/games/xbox.conf` | 逐行域名规则 | `.conf` 不代表完整 Surge Profile |
| `rules/games/valorant.yaml` | 带策略的 YAML 序列片段，存在拼写错误 | 待修正和确认用途，不能作为有效 provider 直接引用 |
| `rules/match.yaml` | 单独的 `MATCH` | 当前转换链路的特殊输入，不能当通用外部规则集分发 |
| `geodata/` | `.dat`、`.mmdb` 二进制资源 | 记录来源、更新时间、校验值和消费内核；不要按文本编辑 |

首次调研时尚无 Surge 主配置和自动化验证；现已新增。上表保留修复前的结构背景。

## Mihomo 配置结构

主配置是 YAML；键名区分大小写，缩进使用空格。本仓库新增内容统一两空格。包含 `*` 等特殊字符的字符串应加引号，避免被 YAML 当作别名。参见[官方语法](https://wiki.metacubex.one/handbook/syntax/)。

| 字段 | 职责 | 本仓库检查点 |
| --- | --- | --- |
| `mixed-port`、`allow-lan`、`bind-address` | 本地代理入口 | 是否确实需要局域网访问 |
| `external-controller`、`secret` | 控制 API | 与代理入口认证分开检查，不发布真实控制密钥 |
| `proxies`、`proxy-providers` | 出站节点和节点来源 | 不要与规则 provider 混用 |
| `proxy-groups` | 选择节点或其他策略组 | 引用的名称必须存在，筛选后不能意外为空 |
| `rule-providers`、`rules` | 规则数据来源和路由顺序 | 内容格式、引用名、目标策略相互一致 |
| `dns`、`tun` | 域名解析与流量接管 | 字段所属层级正确，按平台验证 |

字段说明见[全局配置](https://wiki.metacubex.one/config/general/)和[代理组配置](https://wiki.metacubex.one/config/proxy-groups/)。以下为无需节点凭据的结构演示，`Demo` 实际选择直连，并非代理服务：

```yaml
mixed-port: 17890
allow-lan: false
mode: rule
log-level: info
proxy-groups:
  - name: Demo
    type: select
    proxies:
      - DIRECT
rule-providers:
  demo_domains:
    type: inline
    behavior: classical
    payload:
      - DOMAIN-SUFFIX,example.org
rules:
  - RULE-SET,demo_domains,Demo
  - MATCH,DIRECT
```

### 规则集合的行为与封装

`behavior` 决定条目含义，`format` 决定文件封装，两者必须同时匹配。HTTP provider 还需 URL，可设置独立缓存路径和秒为单位的更新周期；本地路径受内核工作目录约束。`mrs` 当前用于 `domain` 或 `ipcidr`，不用于 `classical`。参见[规则集合配置](https://wiki.metacubex.one/config/rule-providers/)。

| behavior | text 内容 | yaml 内容 |
| --- | --- | --- |
| `classical` | 每行 `DOMAIN-SUFFIX,example.org` 等无策略规则 | `payload:` 下的规则字符串数组 |
| `domain` | 每行域名或该格式允许的通配表达式 | `payload:` 下的域名字符串数组 |
| `ipcidr` | 每行 `192.0.2.0/24` 等网段 | `payload:` 下的网段字符串数组 |

例如同一条 classical 规则可写成纯文本 `DOMAIN,api.example.org`，也可写成：

```yaml
payload:
  - DOMAIN,api.example.org
```

两种封装不可仅改扩展名互换。classical 集合不嵌套 `RULE-SET` 或 `SUB-RULE`。参见[集合文件内容](https://wiki.metacubex.one/config/rule-providers/content/)。

## Surge 配置结构

Surge 主配置采用 INI 风格分节：`[General]` 管全局行为，`[Proxy]` 定义节点，`[Proxy Group]` 定义策略组，`[Rule]` 写有序路由规则；`[Host]`、重写、脚本和 MITM 是另外的功能区。不能把 Mihomo YAML 的键名原样搬入。参见[Profile 格式](https://manual.nssurge.com/profile/format.html)。

```ini
[General]
loglevel = notify

[Proxy Group]
Demo = select, DIRECT

[Rule]
DOMAIN-SUFFIX,example.org,Demo
FINAL,DIRECT
```

本例同样只演示直连策略组。策略组让规则引用稳定名称，实际成员由配置决定；两端即使都有 `select`、`url-test`，也需分别检查参数和支持版本。参见[Surge 策略组](https://manual.nssurge.com/policy-groups/overview.html)。

### RULE-SET 与 DOMAIN-SET

Surge 外部 RULE-SET 是不含策略名的规则文本，由引用处指定策略：

```text
# demo.list
DOMAIN,api.example.org
DOMAIN-SUFFIX,example.net
IP-CIDR,192.0.2.0/24,no-resolve
```

```ini
[Rule]
RULE-SET,demo.list,Demo
FINAL,DIRECT
```

此片段中的 `Demo` 须先在主配置定义。相对文件路径以 Profile 所在目录为基准；也可以引用 HTTPS URL。不要添加 `payload:` 或 YAML 序列符号。参见[Surge 规则集](https://manual.nssurge.com/rules/ruleset.html)。

DOMAIN-SET 专门保存域名：`example.org` 表示精确域名，`.example.org` 表示域名本身及所有子域名。通过 `DOMAIN-SET,demo-domains.txt,REJECT` 引用，不混入 `DOMAIN-SUFFIX,` 等声明。参见[Surge 域名规则](https://manual.nssurge.com/rules/domain.html)。

**跨格式转换必须保留匹配范围。** Surge 的前导点域名条目不能机械复制为 Mihomo domain 条目；Mihomo 的 `.`、`*`、`+` 有各自通配语义。需要表示根域及子域时，可转换成 classical 的 `DOMAIN-SUFFIX,example.org`，或按 Mihomo 文档选择 `+.example.org`。参见[Mihomo 通配语法](https://wiki.metacubex.one/handbook/syntax/)。

## 常用规则语义与兼容性

| 意图 | Mihomo | Surge | 维护要求 |
| --- | --- | --- | --- |
| 精确域名 | `DOMAIN` | `DOMAIN` | 不带协议、路径或端口 |
| 域名及子域 | `DOMAIN-SUFFIX` | `DOMAIN-SUFFIX` | 优先于宽泛关键词；`example.org` 不会匹配 `notexample.org` |
| 域名包含字符串 | `DOMAIN-KEYWORD` | `DOMAIN-KEYWORD` | 需说明扩大匹配范围的理由 |
| IPv4、IPv6 网段 | `IP-CIDR`、`IP-CIDR6` | 同名类型 | 共享规则显式区分 IPv4/IPv6，并写掩码 |
| 目标端口 | `DST-PORT` | `DEST-PORT` | 转换名称，不能原样共用 |
| 进程 | `PROCESS-NAME` 等 | `PROCESS-NAME` | Surge 仅 Mac 有效；路径、平台和进程识别需实测 |
| HTTP 属性 | 无对应的 `USER-AGENT`、`URL-REGEX` 路由类型 | 支持这两种规则 | 单独维护，不能宣称 classical 包装后就兼容 |
| 引用规则集 | provider 名称 | URL、路径或内置集合等 | 分别配置来源 |
| 兜底 | `MATCH,策略` | `FINAL,策略` | 本仓库约定只在主规则末尾放一个 |

以上对照依据[Mihomo 路由规则](https://wiki.metacubex.one/config/rules/)、[Surge 规则索引](https://manual.nssurge.com/rules/overview.html)、[IP 规则](https://manual.nssurge.com/rules/ip.html)和[进程规则](https://manual.nssurge.com/rules/process.html)。Mihomo 的 `GEOSITE` 不应直接写入 Surge；需要独立转换为目标客户端支持的规则数据。

普通路由按顺序匹配，应先放需要覆盖宽规则的例外，再放服务规则、宽范围规则和兜底。Surge 的预匹配等机制存在额外阶段，不能把普通顺序模型视作所有情形的完整描述。`no-resolve` 是避免该 IP 规则主动触发 DNS，不是保证整个请求不发生 DNS 解析。参见[Mihomo 路由参数](https://wiki.metacubex.one/config/rules/)和[Surge IP 参数](https://manual.nssurge.com/rules/ip.html)。

Surge 的 HTTP 规则要求请求由 HTTP 引擎处理。未解密 HTTPS 通常没有可匹配的完整 URL；不能为了迁移规则就自动启用 MITM。参见[Surge HTTP 规则](https://manual.nssurge.com/rules/http.html)。

## DNS 与流量接管

Mihomo 的 `nameserver` 提供一般解析，`nameserver-policy` 做指定域名分流解析，`proxy-server-nameserver` 用于节点域名解析；`fake-ip-filter` 属于 `dns`。需要配合真实网络验证 DNS、IPv6 与 TUN，不能用“网页打开”代替规则命中检查。参见[Mihomo DNS](https://wiki.metacubex.one/config/dns/)。

Surge 在 `[General]` 使用 `dns-server`、`encrypted-dns-server` 等参数，并有 VIF、`always-real-ip` 等行为；它与 Mihomo 的 fake-ip/TUN 不是字段级一一对应。具体参数以目标版本支持为准。参见[Surge General](https://manual.nssurge.com/profile/general.html)。

## subconverter 接入规则

subconverter 的外部配置格式为 `ruleset=策略,[类型:]地址`。官方上游说明省略类型时按 Surge 规则读取；classical YAML 应明确 `clash-classic:`。例如：

```ini
[custom]
ruleset=SCHOLAR,clash-classic:https://raw.githubusercontent.com/Jiusi-pys/proxy/refs/heads/jiusi/rules/scholar/ai.yaml
ruleset=MATCH,[]MATCH
```

这里第二行左侧 `MATCH` 是仓库中的策略组名，右侧 `[]MATCH` 是转换器的内联兜底指令；生成结果应分别检查为 `MATCH,MATCH` 或 `FINAL,MATCH`。当前实现统一生成 classical text，并以 `surge:` 声明输入格式，避免混合封装；上例保留用于说明 YAML 接入方式。域名集转换需明确转换器版本支持的输入格式，不臆造 `surge-domain:` 等前缀。参见[subconverter 规则与外部配置](https://github.com/tindy2013/subconverter/blob/master/README-cn.md)。

## 调研发现与修复前快照

以下为首次调研时发现的问题，修复状态以 [验证说明](validation.md) 为准：

| 位置 | 观察到的问题 | 后续处理 |
| --- | --- | --- |
| `clash/remote/clash.ini` | `ai.yaml`、`google.yaml` 为 YAML，但引用没有类型前缀 | 按实际转换器明确 `clash-classic:`，检查转换后是否遗漏规则 |
| 同上与 `rules/ad/ad.yaml` | 域名集通过默认 Surge 规则入口引用 | 明确 DOMAIN-SET 语义及转换方式，检查根域与子域覆盖 |
| `clash/remote/clash.ini` | Twitch 引用重复；兜底依赖远程单行文件 | 去重前核对顺序；考虑内联兜底并验证输出 |
| `rules/games/valorant.yaml` | `IP-CIRD` 拼错，部分条目缺少逗号，带 `GAME` 策略且无 `payload` | 先明确是主规则片段还是外部集合，再修正格式和网段 |
| `rules/ad/ad2.yaml` 等 | 包含 HTTP 专用规则或其逻辑组合 | 按客户端拆分；不得静默丢弃后称为兼容 |
| `rules/scholar/google.yaml` | `payload` 中也含 `USER-AGENT` | YAML 结构正确不等于 Mihomo 规则类型有效 |
| `rules/scholar/ai.yaml`、`surge_ai.yaml` | 各有 25 条重复规则行 | 保序去重并核对两份的维护关系 |
| `clash/remote/basic.yaml` | `fake-ip-filter` 当前置于 `tun` 下 | 按 DNS 官方字段位置核对有效性 |
| `clash/template.yaml` | 有未加引号的单独 `*`、证书占位值及 `custom-certifactes` 拼写 | 校正 YAML 及字段名后再做内核校验 |
| `clash/remote/basic.yaml` | 控制接口监听所有 IPv4 地址，配置含字面量控制密钥 | 若用于实际运行，替换本地密钥并限制访问；不要在报告中复制密钥 |

未加入 `clash.ini` 的服务文件不应被描述为已进入这条转换链路。远程 URL 固定引用 `jiusi` 分支，本地改动要发布到相应路径后远程消费者才可见。

## 验证与交付要求

1. **静态检查**：先辨认文件格式，再检查语法、网段、规则类型、重复项和引用。对于带逻辑条件的规则，不能简单按逗号拆列。
2. **转换检查**：记录转换器版本、输入类型、输出目标；核对条目数量变化、策略名称、顺序、兜底和被过滤规则。
3. **内核检查**：用实际完整配置运行目标解析器；Surge 在目标 Mac/iOS 版本导入并查看错误、资源加载结果。
4. **行为检查**：各服务检查根域、子域、一个不应命中的域名，以及相关 IPv4/IPv6、DNS、TUN 场景；保存命中规则和策略的脱敏日志。

```sh
git diff --check
git diff -- clash/ rules/ docs/ AGENTS.md
rg -n 'ruleset=|custom_proxy_group=|clash_rule_base=' clash/remote/clash.ini
mihomo -v
# /tmp/proxy-check 下应先准备完整 config.yaml 及其本地依赖。
mihomo -t -d /tmp/proxy-check -f /tmp/proxy-check/config.yaml
```

`-t` 是配置解析检查，不证明远程 provider 全部可用或网络路由正确；参数依据[Mihomo 入口源码](https://raw.githubusercontent.com/MetaCubeX/mihomo/Meta/main.go)。首次调研仅作静态检查；后续已安装隔离测试用 Mihomo，验收记录见 [验证说明](validation.md)。

每次规则变更说明应包含：目标客户端与版本、文件格式、服务范围、匹配意图、目标策略及定义位置、顺序依赖、来源和许可证、验证结果、尚未验证项。新增规则优先选精确域名或必要的后缀范围；扩大到共享 CDN、认证或支付域名时说明附带影响。
