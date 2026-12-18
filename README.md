# proxy
**This is a repository for clash/surge5 rule and basic configuration**.

You can get clash from [release](https://github.com/Jiusi-pys/proxy/releases)  
You can get mihomo(linux clash without GUN) via [clash verge github link](https://github.com/MetaCubeX/mihomo)
You can get clash verge via [clash verge github link](https://github.com/clash-verge-rev/clash-verge-rev)
## other
clash [tutorial](https://linux.do/t/topic/163682 "linux.do")  
clash [tutorial](https://wiki.metacubex.one/config/ "wiki")  
[build your own convert website](https://www.quakemachinex.com/blog/wp-content/plugins/clean-archives-reloaded/ajax-single.php?postid=297)

## 配置维护与验证

- [配置格式与兼容性说明](docs/config-and-rule-formats.md)
- [修复记录与可执行验证](docs/validation.md)
- 原生 Mihomo 与订阅转换都以当前 Surge 公共服务规则片段为路由来源，参见 [迁移与兼容性记录](docs/active-clash-routing.md)。通用 Surge 模板不受这次迁移影响。
- 原生 Mihomo：`clash/template.yaml`；Surge Mac：`surge/template.conf`；Surge iOS：`surge/template-ios.conf`。
- 原生模板用 `REJECT` 占位，请先本地加入节点；现有 subconverter 分组筛选仍在 `clash/remote/clash.ini`。
- 维护 `surge/services/macbook/rules.conf` 及其服务列表（实际分流），或 `rules/<类别>/`（通用规则源），运行 `python3 scripts/build_rules.py`；不要手改 `rules/generated/`。
- 远程配置引用 `jiusi` 分支，必须一并发布生成文件后才可远程使用。当前本地验证会替换成工作区文件。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
.venv/bin/python scripts/build_rules.py --check
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/validate.py
```

不带内核参数的验证仅运行静态检查；原生与转换链路验收命令见验证文档。旧 Clash 内核未测试，Mihomo 扩展不能视为旧 Clash 通用功能。

## 当前 Surge 服务归类

[macbook 服务规则](surge/services/macbook/README.md) 来自当前实际配置，按服务拆分并已加载验收。它独立于通用模板；节点、订阅和完整私有配置不入库。
