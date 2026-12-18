# Surge 服务规则

从实际使用的 Surge Mac 配置提取，按 72 个服务或基础设施类别维护。公共部分包含 80 个服务列表，适用于 Surge Mac；保留 `extended-matching`、`no-resolve`、进程及协议规则的原始语义。

- `*.list`：无策略名的外部 RULE-SET；同服务可同时包含域名、网段或进程条件。
- `rules.conf`：只含 `[Rule]` 的远程引用片段，不是完整配置。使用前在私有配置定义其中的策略组。
- `manifest.json`：服务、策略、选项和公共条目数。特定设备地址已排除，不能由此还原完整私人配置。

## 顺序与隐私

只合并连续、同服务、同策略、同选项的规则。同一服务跨位置或选项不同，使用 `-part02` 等分段文件，避免跨过优先级例外。Apple 新闻/视频例外仍先于 Apple 直连；Gemini 仍先于 Google 通用规则。

局域网文件仅包含通用保留网段。特定设备地址应保留在私有 Profile 中，放在 IPv4 与 IPv6 列表之间。节点、订阅 URL、控制密钥、MITM 证书和完整 Profile 不属于本目录，禁止提交。

公共片段使用 `jiusi` 分支远程链接。实际部署可将 URL 中的 `refs/heads/jiusi` 换成经过验证的 Git commit SHA，以固定规则版本；更新时核对新版本再替换 SHA。

## 验证与维护

`python3 scripts/organize_active_surge.py /path/to/private-profile.conf --output /path/to/private-staging/profile.conf` 可从未拆分的配置生成候选列表；它不会自动部署、发布或重新加载。生成内容仍需检查私人设备地址等信息，不能未经检查就提交。

执行 `python3 -m unittest discover -s tests -p test_service_organization.py -v` 验证服务归类边界。使用 Surge 自带 `surge-cli --check` 校验完整候选配置，再执行 `reload`，检查 `external-resource list` 和 `rule match`。

初次本地迁移通过 Surge Mac 6.9.1 配置检查和 42 个无连接策略对比。上线远程链接时，还应逐个核对下载内容、确认资源加载，并复查策略和实际 HTTP 请求。本目录不是 Mihomo YAML；Surge iOS 不支持其中的 Mac 进程规则。

## Notion 境外出口（2026-11-05）

Notion 引用使用独立的 `NOTION` 策略组；在私有配置的 `[Proxy Group]` 定义：

```ini
NOTION = select, include-other-group=SHARED-NODES, policy-regex-filter=^US$
```

`SHARED-NODES` 必须包含用户已验证的境外 `US` 节点。此组不包含 DIRECT 或 Tailscale，避免通用 PROXY 选择变化影响 Notion。其他节点命名需调整过滤表达式。

保留原有五个域名后缀，补充 `notion.new` 和 Notion 官方指定的入站网段 `208.103.161.0/24`（no-resolve）。附件域名 `notionusercontent.com` 同步补入通用 AI 规则源。来源：https://www.notion.com/help/allowlist-ip 。不将共享 Cloudflare 网段整体归给 Notion，也不将 Notion AI 对外连接的源地址范围当作客户端目的地址。

上述范围覆盖 Notion 自有服务；用户页面嵌入的任意第三方网站仍按各自规则分流。四份私有 Profile 通过共享规则文件引用 Notion 服务规则，不依赖尚未发布的远程规则更新。

本次验证：生成器检查、11 项 unittest、静态验证和 diff 空白检查通过；Surge Mac 6.9.1 的私有候选 `profile check macmini` 通过。运行中 api.notion.com、img.notionusercontent.com、notion.new 和专用网段的最终策略均为 US，主站 HEAD 返回 200。不过 CLI reload/restart-engine 返回 success 后仍显示旧规则，新的 NOTION 组未出现在运行状态；独立出口配置的运行验收为 BLOCKED，不能将现有 PROXY → US 命中视作新配置已加载。GUI 无法取得窗口。私有原配置已备份，未提交或推送。


## 四份配置同步维护（2026-11-06）

规则源在本目录的服务 `.list` 中维护。当前私有部署统一为：

- `macmini.conf`、`macbook.conf`、`iphone.conf`、`ipados.conf` 均引用 `rules-common.dconf` 和 `groups-common.dconf`。
- `rules-common.dconf` 在原 Notion 位置引用 `RULE-SET,service-rules/notion.list,NOTION,extended-matching`。
- `service-rules/notion.list` 是本目录 `notion.list` 的部署副本，位于同一 iCloud 配置目录。更新源后同步此副本，并验证内容一致；不在四份主配置各复制一套规则。
- `NOTION` 仅在 `groups-common.dconf` 定义一次。已撤掉上一版 macmini 专用规则和分组引用，原文件保留于私有备份目录。

四份配置均通过本机 Surge Mac `profile check`，部署副本与源文件一致。旧 `ios.conf` 也使用同一共享入口，因此一并受益。CLI 重载后仍使用旧运行配置，新的 NOTION 组尚未生效；其他设备的 iCloud 同步、重新加载及 iOS 真机行为未验证。未提交或推送仓库。

## 公考直连

粉笔、华图和中公的域名在 `exam-prep.list` 维护。通用模板生成器通过 `rules/china/exam_prep.list` 引用同一份源文件。四份设备配置通过 `rules-common.dconf` 共用 `RULE-SET,service-rules/exam-prep.list,DIRECT`，修改后需同步该部署副本。

2026-11-07 在 Mac mini 上使用 Surge 6.9.1 分别执行 `profile check macmini/macbook/iphone/ipados`（每次传一个配置名），四份均通过。重载后用 `rule match` 检查 fenbi.com、keapi.fenbi.com、vod.fbstatic.cn、www.huatu.com、learn.offcn.com 和 xue.eoffcn.com，均命中本地 exam-prep.list 并返回 DIRECT。notfenbi.com 命中原兜底。其余三台设备的同步与运行行为待实机核验。

同次通用模板生成一致性、11 项单元测试、Mihomo 与 Surge Mac 解析检查通过。subconverter v0.9.0 实际转换得到 108884 条规则，内容和顺序与生成器预期一致。

## 哔哩哔哩 PCDN 拦截

规则源取自 [Pastebin](https://pastebin.com/cyKBv0qK)，存放于 `rules/china/bilibili_pcdn.list`，生成后由 Surge Mac/iOS 模板在 B 站 DIRECT 规则之前以 `REJECT` 引用。原始清单中的重复 `zhenxyun.cn` 已去重。`rules.conf` 也在 B 站直连引用前加入该规则集。该清单含 PCDN、遥测域名及两个关键词匹配，关键词可能覆盖其他同名域名。

## X、Grok 与 YouTube（2026-11-10）

四份私有配置共用本地部署的 `service-rules/x-grok.list` 与 `service-rules/youtube.list`。在共享规则中，这两项使用 PROXY 和 extended-matching，位于 Google 通用规则之前。YouTube 的播放 CDN、缩略图、频道头像和接口因此可随同一策略切换。X 内的 @grok 通过 X 域名访问，独立 Grok 与 xAI API 也在同组。

将本目录的 `service-dns.dconf` 放在配置目录，在四份主配置的 [Host] 中引用它。域名后缀分别写根域和子域通配，专用 API 仅写精确域名。两份共享 General 配置均开启 `encrypted-dns-follow-outbound-mode`，已有 DNS 规则将 cloudflare-dns.com 送往 SHARED-NODES。普通代理请求由出口解析，专用 DNS 供 Surge 本地需要解析这些域名时使用。[Surge DNS 映射说明](https://manual.nssurge.com/dns/local-dns-mapping.html)

Mac mini 使用 Surge 6.9.1 实测规则命中与解析，并分别检查了四份配置。其他设备需要完成 iCloud 同步并重新载入；播放缓冲和登录后的机器人响应需在对应客户端观察。

## 国内服务与指定代理服务（2026-11-10）

四份配置继续共用分流规则。美团与东方财富增加独立直连规则；QQ、微信、支付宝补充资源域名，微信读书覆盖首页实际使用的三个静态资源主机。苹果商店、音乐与粉笔的服务域名使用国内 DNS。苹果新闻和电视保留原策略，微信读书的腾讯云地址仅匹配专用桶。

Claude Code、OpenAI、TikTok、Telegram 在基础网络例外之后、国内服务及 GEOIP 前显式选择 PROXY。两台 Mac 在该位置额外引用 `proxy-apps-mac.list` 以覆盖可识别的应用进程；移动配置仅引用跨平台规则。iPhone 原有的 MTProto → Tailscale 例外已移除。OpenAI 官方列出的若干共用认证、付款、遥测主机，以及 Claude Code 的 npm 安装入口按精确主机走代理，其他应用访问相同主机也受此策略影响。

Telegram 机房清单和 OpenAI 语音端口 3478 地址按官方快照维护；上游更新时需重新同步。TikTok 专用域名覆盖主要地区 CDN、直播与商店。浏览器内第三方链接、移动端点对点通话及自定义代理或 MCP 服务仍须用实际连接核对。

参考：[Telegram 机房地址](https://core.telegram.org/resources/cidr.txt)、[OpenAI 网络要求](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps)、[Claude Code 网络要求](https://code.claude.com/docs/en/network-config)、[Apple 商店与内容分发](https://support.apple.com/en-us/101555)、[TikTok 域名集](https://github.com/v2fly/domain-list-community/blob/master/data/tiktok)。

## 国内购物直连（2026-11-10）

京东、淘宝／天猫、拼多多、苏宁和唯品会在四份设备配置中使用共享本地服务列表，策略为 DIRECT。京东增加短链接、支付和物流入口；拼多多覆盖客服、商品图片和用户评价资源。淘宝使用共享阿里 CDN，按首页实际引用的 g、gw、img、o 四个 alicdn.com 主机精确匹配。苏宁与唯品会同时覆盖主站和图片域名。来源为各站首页和 [domain-list-community](https://github.com/v2fly/domain-list-community/tree/master/data)。Mac 上的指定代理应用仍采用优先级更高的进程规则。

## 哔哩哔哩与飞书直连（2026-11-10）

四份私有配置共用本地 bilibili、feishu、lark 服务列表。B 站短链、视频与图片 CDN 使用 DIRECT，Akamai 仅匹配 B 站专用主机。飞书文档使用的 larkoffice.com 已从国际 Lark 代理列表迁入飞书直连列表；larksuite.com 保留原策略。飞书官网引用的共享静态资源仅按 unpkg.byted-static.com 匹配。公共片段中原有的 PCDN 拦截顺序保留。参考 [B 站 CDN 域名](https://github.com/v2fly/domain-list-community/blob/master/data/bilibili-cdn) 和 [飞书官方文档入口](https://www.feishu.cn/content/anycross-anycross-public-ips)。

Mac mini 的 B 站首页、直播首页与飞书官网通过 DIRECT 返回 200；会议域名和视频 CDN 已检查规则命中。四份配置通过 Surge Mac 解析；移动端实际播放和会议音视频仍待实机核验。

## YouTube Music、Siri 与境内金融政务（2026-11-11）

YouTube Music 的主站、音乐播放 API 和 googlevideo.com 音频分发沿用 YouTube 的 PROXY。Siri、听写、搜索、Private Cloud Compute 与 Apple 智能扩展入口使用现有 AI 组 SCHOLAR。smoot.apple.com 同时服务 Spotlight 和其他苹果搜索功能。Apple Music 与 App Store 的内容分发仍直连。设备端推理没有网络请求。

六家国有大型商业银行的主要域名、gov.cn、中文顶级域“.政务”与已登记的机构网段通过四份设备共用的前置规则直连。网段文件逐项标记 APNIC 网络名；仅收录国家电子政务外网、广州市数字政府运营中心及中工建三家银行已核实的登记对象。更新时核对 country、netname、descr、地址起止及子网掩码。共享运营商和 CDN 地址通过业务域名识别。该规则优先于 Mac 应用进程代理例外。

来源：[Apple 企业网络清单](https://support.apple.com/en-us/101555)、[CNNIC 银行域名说明](https://www1.cnnic.cn/n4/2025/0117/c208-11232.html)、[国家政务服务平台](https://gjzwfw.www.gov.cn/)、[APNIC 登记快照](https://ftp.apnic.net/apnic/whois/)。

## AI 专用策略（2026-11-13）

四台设备的 groups-common.dconf 定义如下，US 来自 SHARED-NODES。应用本节后，前述记录中的 AI 服务策略以本节为准。

```ini
AI = select, include-other-group=SHARED-NODES, policy-regex-filter=^US$
```

境外 AI 服务走 AI。DeepSeek、MiniMax、Kimi、通义千问（含国际接口）、豆包、智谱 GLM 的已列域名走 DIRECT，优先于 Mac 应用进程规则。Mac 另在共享进程列表中匹配 Claude、ChatGPT、Codex 等客户端。独立 Grok 和 xAI API 在 X 通用规则前匹配；X 站内 @grok 与普通帖子共用域名。

## TikTok 与 Instagram（2026-11-23）

四份实际配置从 `rules-network-prefix.dconf` 引用本地的 `tiktok.list`、`instagram.list` 和解析器规则。两个服务均使用专用组 `SOCIAL`，排在国内服务、通用进程及 GEOIP 之前。两台 Mac 在这一位置另引 `social-apps-mac.list`，用于识别原生应用发往其他主机的连接。Instagram 使用的三个共享主机 `www.facebook.com`、`edge-chat.facebook.com`、`graph.facebook.com` 按精确域名路由，其他应用访问这三个主机时也走同一出口。[Meta 接口说明](https://developers.facebook.com/docs/instagram-platform/reference/instagram-media/)

四台设备的私有配置分别定义了名为 `US` 的节点，各自使用独立凭据。共享的 `groups-common.dconf` 直接引用当前设备的节点。TikTok、Instagram 和它们的专用 DNS 都使用这个组。

```ini
[Proxy Group]
SOCIAL = select, US
```

自 2026-12-08 起，其他策略组复用的隐藏组也显式引用当前设备的 `US`。在 `groups-common.dconf` 中使用 `SHARED-NODES = select, US, hidden=1`，即可让 AI、Notion 和引用该组的 DNS 规则沿用各设备的节点凭据。更换凭据时，在对应设备的 `[Proxy]` 定义中更新。

普通代理请求由节点解析目标域名。Surge 自己收到两项服务的 DNS 查询时，`service-dns.dconf` 将已列根域、子域及精确主机交给 `https://1.1.1.1/dns-query`。`encrypted-dns-follow-outbound-mode = true` 与前置的 `1.1.1.1/32 → SOCIAL` 规则使这条加密连接也经过美国节点。四份配置的 `[Host]` 都引用私有 `proxy-bootstrap.dconf`，其中保存节点域名的固定 IP，避免 Surge 为解析节点而将加密 DNS 回退到直连。节点地址变动时，先校验新地址的 TLS 证书和出口，再更新这一个私有文件。[Surge 加密 DNS](https://manual.nssurge.com/dns/encrypted-dns.html) · [域名映射](https://manual.nssurge.com/dns/local-dns-mapping.html)

在 Mac mini 的 Surge 6.11.0（12800）上切到规则模式后，两站首页实际返回 HTTP 200，规则和公网出口实测为 `SOCIAL → US`（美国）。虚拟网卡对两站返回 Fake IP。对两个全新子域的 TXT 查询均能在同一条经 US Trojan 代理的 HTTP/2 连接中找到，目标为上述 DoH 端点。粉笔和豆包的对照域名命中 DIRECT。测试后恢复原全局代理模式。四份配置均通过 Mac 解析器，MacBook、iPhone 和 iPad 的同步、App 内播放及各自网络的 DNS 行为仍待设备实测。
