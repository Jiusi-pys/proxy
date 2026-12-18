# Repository Guidelines

## 项目范围与目录

本仓库管理 Clash/Mihomo 与 Surge 的配置、规则及订阅转换输入。修改前阅读 [配置和规则维护指南](docs/config-and-rule-formats.md)，以其中的一手文档链接核对目标客户端版本。

- `clash/template.yaml`：生成的原生 Mihomo 配置；`clash/remote/basic.yaml`：转换基础配置。
- `clash/remote/clash.ini`：subconverter 外部配置，不是 Surge Profile。
- `rules/<类别>/`：人工维护的规则源；`rules/generated/`：生成的 Mihomo、Surge Mac/iOS 产物及兼容性清单。不能依据扩展名判断源格式。
- `geodata/`：二进制地理数据库；`docs/`：格式规范、来源及验证说明。
- `surge/template.conf`、`template-ios.conf`：生成的 Surge 主配置；节点由用户本地填写。
- `surge/services/macbook/`：当前实际 Surge 配置的服务列表与引用片段；独立于通用模板生成器。修改时保留分段顺序和引用选项，完整私有配置不入库。
- 服务规则更新在规则文件维护，一次更新同步覆盖 `macmini`、`macbook`、`iphone`、`ipados` 四份配置。优先复用 `rules-common.dconf` 与 `groups-common.dconf` 的共享引用，不新增单设备规则副本；四份配置分别检查，不能以本机重载代替其他设备验收。
- `scripts/`、`tests/`：生成器与验证；本地工具和报告暂存于已忽略的 `clash_software/`。
- 旧注释模板保存在 `docs/reference/legacy-template.md`，不属于可执行配置。

## 格式与规则约定

新增 YAML 使用两空格缩进，禁用 Tab；文件名采用小写和必要的下划线。保留原有换行、来源注释及许可证，避免无关格式化。

修改前明确是主配置、classical YAML、逐行规则、域名集还是转换器输入。Mihomo provider 显式匹配 `behavior` 与 `format`；Surge 外部 RULE-SET 不加 `payload`，不写策略名。域名集的根域、子域匹配语义须保留，不能机械搬运通配符。

主规则引用已定义策略，兜底放末尾：Mihomo 用 `MATCH`，Surge 用 `FINAL`。不在共享服务集合中加入兜底。优先精确域名或必要后缀，宽泛关键词和共享基础设施域名须说明理由。

`USER-AGENT`、`URL-REGEX` 不得直接当作 Mihomo 路由规则；Surge 进程规则需区分 Mac/iOS。客户端专属规则应隔离维护。按需核对当前官方文档，不把 Mihomo 扩展或新版 Surge 功能当成旧版通用能力。

## 开发与验证

使用 Python 3.10+ 与 `scripts/requirements.txt`。编辑规则源后运行生成器；不手改生成产物，不直接删除不兼容规则。记录排除原因到生成 manifest，保留原有顺序与服务范围。无覆盖率门槛。基础检查：

```sh
python3 scripts/build_rules.py
python3 scripts/build_rules.py --check
python3 -m unittest discover -s tests -v
python3 scripts/validate.py
git diff --check
git diff -- clash/ rules/ docs/ AGENTS.md
rg -n 'ruleset=|custom_proxy_group=|clash_rule_base=' clash/remote/clash.ini
```

完整命令见 [验证说明](docs/validation.md)。`scripts/validate.py --mihomo <内核路径> --surge-cli <CLI路径>` 执行真实解析及隔离运行验证；`scripts/check_converter.py` 校验真实转换器输出。Mac 解析器检查 iOS 产物不等于 iOS 实机通过。

转换时核对输入类型、输出规则数量、顺序及被过滤项。新增或重命名文件同步检查远程引用；现有 URL 指向 `jiusi` 分支。记录版本、命令、结果和未验证项；工具不可用时明确说明，不宣称运行验收通过。已修复事项与验收边界见 `docs/validation.md`。旧 Clash 内核未验收，不承诺 Mihomo 扩展向后兼容。

## 提交与 Pull Request

沿用 `Update ai.yaml`、`Create match.yaml` 等简短提交风格，可补充修改目的。PR 写明服务范围、预期策略、格式与兼容性、来源、验证结果和相关 issue。数据库更新附来源、日期或版本及校验值。

## 配置安全

不提交订阅令牌、节点凭据、真实控制密钥或私钥。运行前检查代理入口和控制 API 的监听范围。维护规则不应自动启用 MITM、替换系统代理或改变全机网络设置。
