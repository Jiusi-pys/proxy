# 当前 Surge → Mihomo 分流同步

日期：2026-12-19。唯一有序公开入口为 `surge/services/macbook/rules.conf`。私有设备规则、节点及证书不迁移。

运行 `python3 scripts/build_rules.py` 自动更新原生 `clash/template.yaml`、`clash/remote/basic.yaml`、`clash/remote/clash.ini` 和 `rules/generated/mihomo/active/`。基础部署 DNS/TUN 设置维护于 `clash/remote/basic-source.yaml`。通用 Surge Mac/iOS 模板仍使用旧通用目录，实际 Surge 共享规则不改动。

- 81 个外部引用：942 条原始规则，保留 939 条、排除 3 条；80 个非空 Mihomo classical/text provider，另有 GEOIP, CN 和 MATCH（82 个有序路由阶段）。
- 保持原策略名和顺序，包括国内服务直连、AI/SOCIAL/NOTION、B 站 PCDN 拒绝、Netflix、PlayStation、PROXY 兜底。Mac 应用路径前缀转为 PROCESS-PATH-REGEX，名称去除 Surge 引号；目标端口改为 DST-PORT，保留语音规则的完整逻辑和 no-resolve；DOMAIN-WILDCARD 保留。
- 规则集 no-resolve 作用到 IP 子规则。Surge extended-matching 不存在相同的逐规则集选项，普通域名匹配保留，不自动启用嗅探。
- USER-AGENT（两条）和 PROTOCOL,MTProto（一条）无对等路由，保留源规则但不发布伪等效条件。Surge 内置 SYSTEM 集合和 FINAL 的 dns-failed 语义也不保证等效；完整计数及每条例外见 `rules/generated/active-clash-manifest.json`。
- 原生组 US、PROXY、NETFLIX、PLAYSTATION 以 REJECT 占位；如果节点原名为 US，应本地改名以避免策略组同名。AI/SOCIAL/NOTION 共享 US 组；订阅转换按节点名匹配 US/美国、其他区域等现有筛选设计，其中 PLAYSTATION 复用 PROXY 的筛选范围。具体真实节点由用户本地选择、验证。
- subconverter 继承生成基础配置的原生规则和 providers，不展平或过滤 Mihomo 专属语法；使用新字段名（clash_use_new_field_name=true）。原转换配置的分组筛选由 clash.ini 提供，不发布订阅或凭据。
- 仅同步公开分流规则，不迁移 Surge [Host] 的服务 DNS 映射、设备私有配置、MITM 或重写；不改变系统代理及实际运行状态。

官方语义参考：[Mihomo 路由规则](https://wiki.metacubex.one/config/rules/)、[Surge RULE-SET 选项](https://manual.nssurge.com/rules/ruleset.html)、[Surge FINAL](https://manual.nssurge.com/rules/final.html)。旧 Dreamacro Clash 无兼容性承诺。

## 验证

- Mihomo Meta v1.19.33：模板、全部支持条目的展平解析、转换基础配置、106 个 provider 条目数逐个核对，以及 8 个隔离的模拟路由场景。
- Surge Mac CLI：通用 Mac/iOS 模板和全部规则解析通过（非 iOS 实机）。
- subconverter v0.9.0 + 虚构订阅：规则顺序与原生配置完全一致，provider 对象完全一致，验证所有新策略组和 Mihomo 解析。
- 未验证真实出口、DNS、TUN、其他设备或旧内核。
