# wa-policy-check

[English](README.md) · [العربية](README.ar.md) · **中文** · [Español](README.es.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Português (BR)](README.pt-BR.md)

**把你的 WhatsApp 机器人贴进来。得到它违反的政策条款、改写后的文案，以及一份修好的副本 —— 离线运行，没有账号，没有 API 密钥。**

[![version](https://img.shields.io/badge/version-1.0.0-2ea44f)](https://github.com/Saferico/whatsapp-policy-checker/releases/tag/v1.0.0)
![license](https://img.shields.io/badge/license-MIT-2ea44f)
![python](https://img.shields.io/badge/python-%E2%89%A53.10-3776ab)
![tests](https://img.shields.io/badge/tests-390%20passing-2ea44f)
![dependencies](https://img.shields.io/badge/runtime%20dependencies-0-2ea44f)
![rules](https://img.shields.io/badge/rules-54-2ea44f)

![本地 Web 界面：载入示例机器人并检查，结果显示出来 —— 一个评分、九条严重问题，以及第一条问题连同引用的政策原文和修复建议](docs/hero.gif)

[▶ demo.mp4](docs/demo.mp4) · 22.2 s · 1180x760 · H.264 · no audio
[⚖ 与其他方案对比](docs/COMPARISON.md)

*录自实际运行的 Web 界面，不是模拟：`python3 -m wapc serve`，载入示例，检查，然后看到结果。*

## 为什么有这个项目

Meta 的 WhatsApp Business Messaging Policy 是一大段文字。模板被拒，或者号码被限制，原因往往是其中一条条款，而你要在一份不是写给写机器人的人看的文件里自己把它找出来。

这个工具读你已有的机器人 —— 流程、模板、opt-in 记录，或者它实际产生的 webhook 日志 —— 把条款放到违反它的那行旁边，并把修复写出来。它在你自己的机器上、对你自己的文件运行。它看不到你的账号、质量评级或模板历史，并且它写出的每一页都会说明这一点。

它不是 Meta 的裁决，也不是法律意见。它是在发送之前，对公开政策做的一次仔细阅读。

## 安装

一条命令，只用 Python 标准库，不需要安装任何东西：

```bash
git clone https://github.com/Saferico/whatsapp-policy-checker.git && cd whatsapp-policy-checker && python3 -m wapc check samples/nile-home-bot.json
```

需要 Python 3.10 或更新。没有 `pip install`，没有要下载的依赖，没有构建步骤：检查器、PDF 写入、字体子集和 Web 界面都来自标准库。想要包？`pip install .` 会给你 `wa-policy-check` 命令，`docker build -t wa-policy-check .` 会给你镜像。

## 它看起来是什么样

| 截图 | 它展示什么 |
| --- | --- |
| <img src="docs/screenshot-wizard.png" width="420" alt="载入示例机器人后的 Web 界面"> | **Web 界面。** 粘贴描述、上传文件或载入示例；没有任何东西离开浏览器。`python3 -m wapc serve`，或者在网址后加 `?demo=1` 立刻看它工作。 |
| <img src="docs/screenshot-report.png" width="420" alt="报告：评分、严重度计数，以及带条款和修复的问题"> | **报告。** 0-100 的评分和等级，按严重度排列的问题，每一条都有：位置、违规的那行、逐字引用的条款和链接、以及修复。这是示例机器人：20 条问题，其中 9 条严重。 |
| <img src="docs/screenshot-finding.png" width="420" alt="一条问题的详情"> | **一条完整的问题。** 严重度、来自哪个流程、确切的文案（包括阿拉伯语）、政策原文、条款链接，以及写成可执行步骤的修复。 |
| <img src="docs/screenshot-wizard-ar.png" width="420" alt="同一份报告的阿拉伯语版本，从右到左"> | **阿拉伯语，从右到左。** 整个界面、问题和修复都是阿拉伯语；引用的条款保持官方英文原文，因为那才是你要回应的文本。 |
| <img src="docs/screenshot-cli.png" width="420" alt="终端里的命令行检查"> | **命令行。** `wa-policy-check check bot.json`：严重度计数、评分、模板审核预测，然后每条问题连同它的条款。有严重问题时退出码为 1，CI 可以直接用它设闸门。 |
| <img src="docs/screenshot-traffic.png" width="420" alt="扫描 webhook 日志"> | **真实流量。** 指向 Cloud API webhook 日志或发送日志，它检查实际发出去的东西：客户退订后仍在发的消息、24 小时窗口之外的发送、Meta 自己的错误码。 |
| <img src="docs/screenshot-pdf.png" width="420" alt="PDF 报告"> | **PDF。** `--pdf report.pdf` 写出一份九页、内嵌字体的报告，在任何地方打开都一样，并且仍然可搜索。阿拉伯语会被连字并按从右到左排版。 |
| <img src="docs/screenshot-appeal.png" width="420" alt="申诉信面板"> | **申诉信。** 号码已经被限制时：你的问题变成那封信，每一项都引用条款，并链接 Meta 自己的申诉渠道。 |

## 里面有什么

| | 内容 | 细节 |
| --- | --- | --- |
| 📜 | **运行 54 条规则** | 43 条针对文案和描述，11 条针对真实流量日志。每条规则都点名它执行的政策条款、引用原文，并给出修复。 |
| 🧾 | **引用条款** | 每条问题都带着逐字的政策原文和该章节的链接，来自 2026 年 9 月 23 日更新的 WhatsApp Business Messaging Policy、Messaging Guidelines 或 Meta 的模板审核文档。 |
| 🧮 | **评分与预测** | 机器人得到 0-100 分和等级；每个模板得到通过 / 警告 / 失败、分数，以及 Meta 分类器很可能归入的类别。 |
| 🔁 | **`wapc fix`** | 重写可以安全重写的部分（变量、类别、停止语、退订和转人工流程、把自由格式群发变成模板草稿），并列出只有你能修的部分。它从不编造 opt-in 记录或隐私政策。 |
| 📥 | **读你已有的东西** | JSON 格式的机器人描述、从 WhatsApp Manager 或 `GET /<WABA_ID>/message_templates` 拿到的 Meta 模板 JSON、Cloud API webhook 日志、每次发送一行的日志，或纯文本。 |
| 🌍 | **七种语言** | 英语、阿拉伯语、法语、西班牙语、葡萄牙语、德语、土耳其语：文案规则在七种语言里找自己的术语，报告、PDF 和 Web 界面都有翻译。`en`、`ar`、`fr`、`es`、`pt`、`de`、`tr`。 |
| ✉️ | **申诉信** | 由你自己的问题构成，每一项都引用条款，并链接 Meta 的申诉渠道。 |
| 🎯 | **`wapc bench`：可以核对的准确率** | 在你自己从 `GET /<WABA_ID>/message_templates` 导出的模板上运行预测，隐藏 Meta 的决定，然后按拒绝原因列出预测到了多少次 Meta 的拒绝、误报和类别命中率。[docs/BENCHMARK.md](docs/BENCHMARK.md) |
| 🩺 | **`wapc health`：账户警报** | 读取 Meta 已经发给你的 webhook（限制、警报、模板状态、质量和类别变化、消息上限），列出当前未解决的问题。带有适合 cron 的退出码。 |
| 📝 | **`wapc quiz`：无需规格文件** | 15 个简单问题，支持本工具的七种语言，可在命令行或网页界面的 `/quiz` 回答。答案会变成规格，并用全部规则检查。 |
| 🧾 | **模板表格** | 含 `name`、`category`、`body` 及可选 `header`、`footer`、`buttons`、`examples` 列的 CSV（逗号、分号或制表符）会作为一组模板读取。 |
| ⚖️ | **各地的同意法律** | 面向欧盟、欧洲经济区和英国、巴西或印度的营销中，没有记录的选择加入会被指出，并附上法律原文：GDPR 第 7(1) 条、LGPD 第 8 条第 2 款、DPDP 法第 6(10) 条。 |
| 🔀 | **`wapc diff`** | 显示两个版本之间已修复、新增和仍未解决的问题，适合拉取请求；Action 中用 `base-ref`。预计会被拒的模板还会给出 Meta 最可能使用的拒绝代码。 |
| ✍️ | **模板编辑器** | 网页界面的 `/editor`：边输入边在手机样式中预览，下方显示预测、Meta 可能归入的类别和拒绝代码、每个问题及修复、更安全的改写，以及可直接发送到 Meta `POST /<WABA_ID>/message_templates` 的 JSON。 |
| 🇮🇳 | **印地语文案** | 文案规则也能读印地语：优惠、诈骗、威胁、索要银行卡或 Aadhaar、退订说明。报告仍使用七种语言。 |
| 🎠 | **轮播和限时优惠模板** | 读取并检查卡片轮播（2 到 10 张、每张结构相同、正文 160 字符、按钮 25 字符）和限时优惠（优惠行 16 字符、正文 600 字符、无页脚）。 |
| 📡 | **自己的 webhook 接收器** | `wapc serve --webhook-log hooks.jsonl` 响应 Meta 的订阅验证，用应用密钥校验每个请求的 `X-Hub-Signature-256`，把日志保存在你的磁盘上，并在 `/dashboard` 显示账户状态。 |
| 🔕 | **退订名单** | `wapc optouts hooks.jsonl -o suppress.csv` 列出所有要求停止的号码：STOP 回复、WhatsApp 自身的营销开关（`user_preferences`）和 Meta 错误 131050。之后的 START 或 `resume` 会把号码移出。仪表板可下载同一份 CSV。 |
| 🔔 | **告警与指标** | 设置 `WAPC_ALERT_URL` 后，Meta 一发来限制、封禁或暂停模板，接收器就推送到 Slack 或 Discord，不含客户信息。`/metrics` 提供 Prometheus 计数。 |
| 📈 | **质量模型** | 从流量日志看账号在往哪个方向走：质量、限额和驱动因素 —— 处处标明是模型，不是 Meta 的裁决。 |
| 🖥️ | **四种输出** | 终端文本、JSON、用于 PR 评论的 Markdown、用于 GitHub 代码扫描的 SARIF，外加独立的 HTML 报告和 PDF。 |
| 🧪 | **390 个测试** | 规则、引擎、PDF、流量、翻译、Web 界面，以及一个在 README 与代码的规则数不一致时失败的测试。 |

规则目录由规则生成，并有一个在该章节失去规则时失败的测试：[docs/rule-catalogue.md](docs/rule-catalogue.md)。

## 实测数字

下表中每个数字都在这份代码上、在表格下方的机器上测得。

| 项目 | 数字 | 测量方法 |
| --- | --- | --- |
| 测试套件 | **390 个测试，10.0 秒** | `python3 -m unittest discover -s tests` 自己的计时 |
| 检查示例机器人 | **73 毫秒**（5 次中位数） | `python3 -m wapc check samples/nile-home-bot.json`，墙钟时间，冷解释器 |
| 扫描 webhook 日志 | **55 毫秒**（5 次中位数） | `python3 -m wapc scan samples/webhook-log.jsonl` |
| PDF 报告 | **105 毫秒**，117,090 字节 | `--pdf`，墙钟时间；九页，含内嵌字体子集 |
| 规则 | **54** —— 43 条文案规则和 11 条流量规则 | 由测试套件从 `wapc/rules.py` 与 `wapc/traffic_rules.py` 数出 |
| 语言 | **7** | `wapc/i18n.py`；申诉信也说这七种 |
| 代码量 | `wapc/` 中 **12,830 行** Python，3,574 行测试 | 分别 `wc -l` |
| 运行时依赖 | **0** | `pyproject.toml` 的 `dependencies` 为空；没有 `pip install` 步骤 |

机器：4 个 vCPU（Intel Xeon 2.30 GHz），15 GB 内存，Linux 6.18，Python 3.10.20。

## 工作原理

下图由 `docs/gen_architecture.py` 从模块树生成：节点是本仓库的文件，箭头是它们之间真实存在的引用。同一张图连同每个模块的行数在 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。

```mermaid
flowchart TD
  subgraph wapc["wapc"]
    wapc___init___py["__init__.py"]
    wapc___main___py["__main__.py"]
    wapc_appeal_py["appeal.py"]
    wapc_bench_py["bench.py"]
    wapc_catalogue_py["catalogue.py"]
    wapc_cli_py["cli.py"]
    wapc_diff_py["diff.py"]
    wapc_editor_py["editor.py"]
    wapc_engine_py["engine.py"]
    wapc_fixer_py["fixer.py"]
    wapc_health_py["health.py"]
    wapc_i18n_py["i18n.py"]
    wapc_lexicons_py["lexicons.py"]
    wapc_model_py["model.py"]
    wapc_optouts_py["optouts.py"]
    wapc_pdf_py["pdf.py"]
    wapc_policy_py["policy.py"]
    wapc_quiz_py["quiz.py"]
    wapc_receiver_py["receiver.py"]
    wapc_report_py["report.py"]
    wapc_risk_py["risk.py"]
    wapc_rules_py["rules.py"]
    wapc_server_py["server.py"]
    wapc_templates_py["templates.py"]
    wapc_traffic_py["traffic.py"]
    wapc_traffic_rules_py["traffic_rules.py"]
    wapc_verticals_py["verticals.py"]
    wapc_webui_py["webui.py"]
  end
  wapc___main___py --> wapc_cli_py
  wapc_appeal_py --> wapc___init___py
  wapc_appeal_py --> wapc_engine_py
  wapc_appeal_py --> wapc_i18n_py
  wapc_appeal_py --> wapc_pdf_py
  wapc_appeal_py --> wapc_policy_py
  wapc_appeal_py --> wapc_report_py
  wapc_bench_py --> wapc___init___py
  wapc_bench_py --> wapc_engine_py
  wapc_bench_py --> wapc_model_py
  wapc_bench_py --> wapc_templates_py
  wapc_catalogue_py --> wapc___init___py
  wapc_catalogue_py --> wapc_policy_py
  wapc_catalogue_py --> wapc_report_py
  wapc_catalogue_py --> wapc_rules_py
  wapc_catalogue_py --> wapc_traffic_rules_py
  wapc_cli_py --> wapc___init___py
  wapc_cli_py --> wapc_appeal_py
  wapc_cli_py --> wapc_bench_py
  wapc_cli_py --> wapc_diff_py
  wapc_cli_py --> wapc_engine_py
  wapc_cli_py --> wapc_fixer_py
  wapc_cli_py --> wapc_health_py
  wapc_cli_py --> wapc_model_py
  wapc_cli_py --> wapc_optouts_py
  wapc_cli_py --> wapc_pdf_py
  wapc_cli_py --> wapc_policy_py
  wapc_cli_py --> wapc_quiz_py
  wapc_cli_py --> wapc_receiver_py
  wapc_cli_py --> wapc_report_py
  wapc_cli_py --> wapc_rules_py
  wapc_cli_py --> wapc_server_py
  wapc_cli_py --> wapc_traffic_py
  wapc_cli_py --> wapc_traffic_rules_py
  wapc_diff_py --> wapc___init___py
  wapc_diff_py --> wapc_cli_py
  wapc_diff_py --> wapc_engine_py
  wapc_diff_py --> wapc_model_py
  wapc_diff_py --> wapc_traffic_py
  wapc_editor_py --> wapc___init___py
  wapc_editor_py --> wapc_engine_py
  wapc_editor_py --> wapc_fixer_py
  wapc_editor_py --> wapc_i18n_py
  wapc_editor_py --> wapc_model_py
  wapc_editor_py --> wapc_report_py
  wapc_engine_py --> wapc___init___py
  wapc_engine_py --> wapc_model_py
  wapc_engine_py --> wapc_policy_py
  wapc_engine_py --> wapc_risk_py
  wapc_engine_py --> wapc_rules_py
  wapc_engine_py --> wapc_templates_py
  wapc_engine_py --> wapc_traffic_py
  wapc_engine_py --> wapc_traffic_rules_py
  wapc_fixer_py --> wapc___init___py
  wapc_fixer_py --> wapc_engine_py
  wapc_fixer_py --> wapc_model_py
  wapc_fixer_py --> wapc_rules_py
  wapc_fixer_py --> wapc_templates_py
  wapc_lexicons_py --> wapc_rules_py
  wapc_optouts_py --> wapc___init___py
  wapc_optouts_py --> wapc_traffic_py
  wapc_pdf_py --> wapc___init___py
  wapc_pdf_py --> wapc_i18n_py
  wapc_pdf_py --> wapc_policy_py
  wapc_pdf_py --> wapc_report_py
  wapc_receiver_py --> wapc___init___py
  wapc_receiver_py --> wapc_engine_py
  wapc_receiver_py --> wapc_health_py
  wapc_receiver_py --> wapc_optouts_py
  wapc_receiver_py --> wapc_report_py
  wapc_receiver_py --> wapc_traffic_py
  wapc_report_py --> wapc___init___py
  wapc_report_py --> wapc_engine_py
  wapc_report_py --> wapc_i18n_py
  wapc_report_py --> wapc_policy_py
  wapc_report_py --> wapc_rules_py
  wapc_rules_py --> wapc___init___py
  wapc_rules_py --> wapc_lexicons_py
  wapc_rules_py --> wapc_model_py
  wapc_rules_py --> wapc_policy_py
  wapc_rules_py --> wapc_templates_py
  wapc_rules_py --> wapc_verticals_py
  wapc_server_py --> wapc___init___py
  wapc_server_py --> wapc_appeal_py
  wapc_server_py --> wapc_bench_py
  wapc_server_py --> wapc_editor_py
  wapc_server_py --> wapc_engine_py
  wapc_server_py --> wapc_fixer_py
  wapc_server_py --> wapc_health_py
  wapc_server_py --> wapc_i18n_py
  wapc_server_py --> wapc_model_py
  wapc_server_py --> wapc_pdf_py
  wapc_server_py --> wapc_policy_py
  wapc_server_py --> wapc_quiz_py
  wapc_server_py --> wapc_receiver_py
  wapc_server_py --> wapc_report_py
  wapc_server_py --> wapc_rules_py
  wapc_server_py --> wapc_traffic_py
  wapc_server_py --> wapc_webui_py
  wapc_templates_py --> wapc_model_py
  wapc_templates_py --> wapc_rules_py
  wapc_traffic_rules_py --> wapc_model_py
  wapc_traffic_rules_py --> wapc_rules_py
  wapc_traffic_rules_py --> wapc_traffic_py
  wapc_webui_py --> wapc___init___py
  wapc_webui_py --> wapc_i18n_py
  wapc_webui_py --> wapc_policy_py
  wapc_webui_py --> wapc_report_py
```

## 架构

一个包，只用标准库，没有要跑的服务。

```
wapc/
├── cli.py          check、scan、fix、serve、appeal、bench、health、quiz、diff、optouts、rules
├── model.py        机器人描述、Meta 模板 JSON、日志和纯文本的统一形状
├── engine.py       运行规则并构建结果
├── rules.py        43 条文案与描述规则，各带条款和修复
├── traffic_rules.py 11 条针对真实发送与 webhook 日志的规则
├── policy.py       条款原文和链接，集中在一处
├── fixer.py        哪些可以安全重写，哪些不能
├── risk.py         评分、等级和质量模型
├── report.py       文本、JSON、Markdown、SARIF 和 HTML
├── pdf.py          PDF 写入，含字体子集、连字和从右到左排版
├── appeal.py       申诉信，七种语言
├── bench.py        以 Meta 的决定衡量预测
├── health.py       来自 Meta webhook 的账户和模板警报
├── quiz.py         把问卷转换成规格
├── diff.py         两次运行之间的变化
├── editor.py       模板编辑器与手机预览
├── receiver.py     自己的 webhook 接收器与面板
├── optouts.py      退订名单
├── i18n.py         七种语言，各一个字典
├── server.py       本地 Web 界面
└── catalogue.py    规则目录，由规则生成
```

三条规则支撑整个设计：

1. **每条问题都指向一个条款。** 引不出它所执行的政策原文的规则不会发布；某个政策章节失去规则时，目录测试会失败。
2. **不上传任何东西。** 工具读本地文件、写本地文件。Web 界面在浏览器里完成工作，并在页面上说明这一点。
3. **工具说明它看不到什么。** 它无法访问你的账号、质量评级或模板历史，每份报告都这么说，而不是暗示一个它给不出的裁决。

## 这不是什么

- **不是 Meta 的裁决。** 通过不等于批准，发现问题也不等于拒绝。只有 Meta 批准模板，只有 Meta 限制号码。
- **不是法律意见。** 它是对公开政策的仔细阅读，条款被引用出来供你自行核对。
- **不扫描你的账号。** 没有 API 访问、没有令牌、没有账号数据。它读你给它的文件。
- **不保证 24 小时窗口。** 日志里没有发送类型时不会计算窗口，输出会这么说，而不是猜。
- **不是政策翻译器。** 每种语言里条款都保持官方英文原文；只有工具自己的话被翻译。
- **不替代阅读政策。** 它覆盖每一条有规则的章节，目录会显示具体是哪些章节。

## 路线图

下面没有一项被声称为已完成。

- [ ] 用你提供的令牌直接读取 Meta 的模板列表（只读），让预测使用你真实的审核历史
- [ ] 规则编辑器：带着条款和测试添加一条规则，不用碰引擎
- [ ] 一个 GitHub Action，在改动文案的 pull request 上评论问题
- [ ] 在文案规则里加入更多阿拉伯语方言，保持同样的证据标准

更长的指南——快速开始、一个完整示例、常见问题和故障排查——在 [docs/GUIDE.md](docs/GUIDE.md)。

## 贡献

```bash
python3 -m unittest discover -s tests -v   # 390 个测试，约 11 秒
python3 scripts/gen_catalogue.py           # 重写 docs/rule-catalogue.md
```

一条新规则需要它执行的政策条款、引文、修复和测试。如果你改动了本 README 声明的数字，在同一个 pull request 里重新测量；`tests/test_docs.py` 会在 README 与代码不一致时告诉你。完整规则见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 社区

- **Issues：** <https://github.com/Saferico/whatsapp-policy-checker/issues> 是唯一渠道。没有 Discord、没有聊天群、没有邮件列表。
- **安全：** 开一个描述影响但不含可用利用代码的 issue，我们会安排私下渠道。

## 许可

MIT，见 [LICENSE](LICENSE)。

---

为我们自己在 [Talkixa](https://talkixa.com) 的 WhatsApp 自动化而做。它是独立工具：Talkixa 不替你运行这些检查。
