# wa-policy-check

[English](README.md) · [العربية](README.ar.md) · [中文](README.zh-CN.md) · [Español](README.es.md) · **日本語** · [한국어](README.ko.md) · [Português (BR)](README.pt-BR.md)

**WhatsApp ボットを貼り付ける。破っているポリシー条項、書き直し、修正済みのコピーが返ってくる。オフラインで、アカウントも API キーもなし。**

[![version](https://img.shields.io/badge/version-1.0.0-2ea44f)](https://github.com/Saferico/whatsapp-policy-checker/releases/tag/v1.0.0)
![license](https://img.shields.io/badge/license-MIT-2ea44f)
![python](https://img.shields.io/badge/python-%E2%89%A53.10-3776ab)
![tests](https://img.shields.io/badge/tests-390%20passing-2ea44f)
![dependencies](https://img.shields.io/badge/runtime%20dependencies-0-2ea44f)
![rules](https://img.shields.io/badge/rules-54-2ea44f)

![ローカルの Web UI：サンプルのボットを読み込み、チェックすると結果が出る。スコア、重大 9 件、そしてポリシー本文を引用した最初の指摘と修正](docs/hero.gif)

[▶ demo.mp4](docs/demo.mp4) · 22.2 s · 1180x760 · H.264 · no audio
[⚖ 代替案との比較](docs/COMPARISON.md)

*モックアップではなく、実行中の Web UI から録画しました：`python3 -m wapc serve`、サンプルを読み込み、チェック、そして指摘。*

## なぜこれがあるのか

Meta の WhatsApp Business Messaging Policy は散文です。テンプレートが却下され、番号が制限され、その理由は 1 つの条項なのに、ボットを書いた人のためには書かれていない文書の中から自分で探さなければなりません。

このツールは、あなたがすでに持っているボットを読みます：フロー、テンプレート、オプトインの記録、あるいはそれが生成する webhook ログ。そして条項を、それを破っている行の隣に置き、修正も書きます。あなたのマシンで、あなたのファイルに対して動きます。あなたのアカウント、品質評価、テンプレート履歴は見えず、それが書き出すすべてのページにそう書きます。

Meta の判定でも法的助言でもありません。公開されているポリシーを、送る前に丁寧に読むことです。

## インストール

コマンド 1 行、Python 標準ライブラリだけで、インストールするものはありません：

```bash
git clone https://github.com/Saferico/whatsapp-policy-checker.git && cd whatsapp-policy-checker && python3 -m wapc check samples/nile-home-bot.json
```

Python 3.10 以上。`pip install` も、ダウンロードする依存も、ビルド手順もありません：チェッカー、PDF ライター、フォントのサブセット、Web UI はすべて標準ライブラリです。パッケージがよければ `pip install .` で `wa-policy-check` コマンドが入り、`docker build -t wa-policy-check .` でイメージができます。

## どんな見た目か

| スクリーンショット | 示しているもの |
| --- | --- |
| <img src="docs/screenshot-wizard.png" width="420" alt="サンプルのボットを読み込んだ Web UI"> | **Web UI。** 仕様を貼るか、ファイルを上げるか、サンプルを読み込みます。何もブラウザの外に出ません。`python3 -m wapc serve`、または URL に `?demo=1` を付けるとすぐ動くところが見られます。 |
| <img src="docs/screenshot-report.png" width="420" alt="レポート：スコア、深刻度の件数、条項と修正付きの指摘"> | **レポート。** 0〜100 のスコアと評価、深刻度別の指摘、そして各指摘について：場所、問題の行、条項の逐語引用とリンク、修正。これはサンプルのボット：指摘 20 件、うち重大 9 件。 |
| <img src="docs/screenshot-finding.png" width="420" alt="指摘 1 件の詳細"> | **指摘 1 件を全部。** 深刻度、どのフローから来たか、問題の文面そのもの（アラビア語も）、ポリシー本文、条項へのリンク、そして実行できる手順として書かれた修正。 |
| <img src="docs/screenshot-wizard-ar.png" width="420" alt="同じレポートのアラビア語版、右から左"> | **アラビア語、右から左。** 画面、指摘、修正がすべてアラビア語。引用される条項は公式の英語原文のままです。それがあなたの答え先の文だからです。 |
| <img src="docs/screenshot-cli.png" width="420" alt="ターミナルでの CLI チェック"> | **CLI。** `wa-policy-check check bot.json`：深刻度の件数、スコア、テンプレート審査の予測、そして各指摘とその条項。重大な指摘があると終了コード 1 なので、CI のゲートに使えます。 |
| <img src="docs/screenshot-traffic.png" width="420" alt="webhook ログのスキャン"> | **実際のトラフィック。** Cloud API の webhook ログや送信ログに向けると、実際に出ていったものを検査します：オプトアウト後の送信、24 時間ウィンドウ外の送信、Meta 自身のエラーコード。 |
| <img src="docs/screenshot-pdf.png" width="420" alt="PDF レポート"> | **PDF。** `--pdf report.pdf` はフォントを埋め込んだ 9 ページのレポートを書き、どこで開いても同じに見え、検索もできます。アラビア語は字形を結合し右から左に組まれます。 |
| <img src="docs/screenshot-appeal.png" width="420" alt="異議申し立ての手紙のパネル"> | **異議申し立ての手紙。** すでに制限された番号のために：あなたの指摘がその手紙になり、各項目に条項が引用され、Meta 自身の申し立て窓口がリンクされます。 |

## 中身

| | 何 | 詳細 |
| --- | --- | --- |
| 📜 | **54 のルールを実行** | 43 は文面と仕様に、11 は実際のトラフィックログに。どのルールも、適用する条項を名指しし、引用し、修正を示します。 |
| 🧾 | **条項を引用** | 各指摘はポリシー本文を逐語で、その節へのリンク付きで持ちます。出典は 2026 年 9 月 23 日更新の WhatsApp Business Messaging Policy、Messaging Guidelines、または Meta のテンプレート審査文書です。 |
| 🧮 | **スコアと予測** | ボットは 0〜100 と評価を得ます。各テンプレートは通過／警告／失敗、スコア、そして Meta の分類器がおそらく付けるカテゴリを得ます。 |
| 🔁 | **`wapc fix`** | 安全に書き換えられるもの（プレースホルダ、カテゴリ、停止語、オプトアウトと人への引き継ぎのフロー、自由文の一斉配信をテンプレート草案に）を書き換え、あなたにしか直せないものを列挙します。オプトインの記録やプライバシーポリシーを捏造することはありません。 |
| 📥 | **すでにあるものを読む** | JSON のボット記述、WhatsApp Manager や `GET /<WABA_ID>/message_templates` から来る Meta のテンプレート JSON、Cloud API の webhook ログ、1 送信 1 行のログ、またはプレーンテキスト。 |
| 🌍 | **7 言語** | 英語、アラビア語、フランス語、スペイン語、ポルトガル語、ドイツ語、トルコ語：文面ルールは 7 言語で用語を探し、レポート、PDF、Web UI も翻訳されます。`en`、`ar`、`fr`、`es`、`pt`、`de`、`tr`。 |
| ✉️ | **異議申し立ての手紙** | あなたの指摘から組み立て、各項目に条項を引用し、Meta の申し立て窓口をリンクします。 |
| 🎯 | **`wapc bench`：確かめられる精度** | `GET /<WABA_ID>/message_templates` から書き出した自分のテンプレートで、Meta の判定を隠したまま予測を実行し、Meta が却下したもののうちいくつを予測できたか、誤警報、カテゴリーの一致率を却下理由ごとに表示します。[docs/BENCHMARK.md](docs/BENCHMARK.md) |
| 🩺 | **`wapc health`：アカウントの警告** | Meta がすでに送っている webhook（制限、アラート、テンプレートの状態・品質・カテゴリー変更、送信上限）を読み、今開いている問題を一覧にします。cron 用の終了コード付き。 |
| 📝 | **`wapc quiz`：仕様ファイル不要** | ツールの 7 言語で 15 の簡単な質問。CLI でもウェブ UI の `/quiz` でも答えられ、回答が仕様になり、すべてのルールで確認されます。 |
| 🧾 | **テンプレートの表** | `name`、`category`、`body` と任意の `header`、`footer`、`buttons`、`examples` 列を持つ CSV（カンマ、セミコロン、タブ）をテンプレート一式として読みます。 |
| ⚖️ | **各国の同意に関する法律** | EU・EEA・英国、ブラジル、インド向けのマーケティングで記録のないオプトインを、法律の条文とともに指摘します：GDPR 第 7 条 1 項、LGPD 第 8 条 2 項、DPDP 法第 6 条 10 項。 |
| 🔀 | **`wapc diff`** | 2 つの版の間で直った指摘、新しい指摘、残っている指摘をプルリクエスト向けに表示。Action では `base-ref` で使えます。却下予測のテンプレートには、Meta が付けそうな却下コードも示します。 |
| ✍️ | **テンプレートエディター** | ウェブ UI の `/editor`：入力しながらスマホ表示で確認でき、その下に予測、Meta が付けそうなカテゴリーと却下コード、指摘と修正、より安全な書き換え、Meta の `POST /<WABA_ID>/message_templates` にそのまま送れる JSON を表示します。 |
| 🇮🇳 | **ヒンディー語の文面** | 文面ルールはヒンディー語も読みます：特典、詐欺、脅し、カード番号や Aadhaar の要求、配信停止の案内。レポートは 7 言語のままです。 |
| 🎠 | **カルーセルと期間限定オファーのテンプレート** | カードカルーセル（2〜10 枚、全カード同じ構成、本文 160 文字、ボタン 25 文字）と期間限定オファー（オファー行 16 文字、本文 600 文字、フッターなし）を読み取って確認します。 |
| 📡 | **自前の webhook 受信** | `wapc serve --webhook-log hooks.jsonl` が Meta の購読確認に応答し、各ペイロードの `X-Hub-Signature-256` をアプリシークレットで検証、ログを手元のディスクに保存し、`/dashboard` でアカウントの状態を表示します。 |
| 🔕 | **配信停止リスト** | `wapc optouts hooks.jsonl -o suppress.csv` が停止を求めた番号をすべて出します。STOP の返信、WhatsApp 自身のマーケティング設定（`user_preferences`）、Meta のエラー 131050。後の START や `resume` で外れます。ダッシュボードから同じ CSV を取得できます。 |
| 🔔 | **アラートとメトリクス** | `WAPC_ALERT_URL` を設定すると、制限・停止・一時停止されたテンプレートを Meta が送った瞬間に Slack や Discord へ通知します。顧客情報は含みません。`/metrics` は Prometheus 形式です。 |
| 📈 | **品質モデル** | トラフィックログから：アカウントがどちらへ動いているか、品質、上限、要因。どこでもモデルと明記し、Meta の判定とは書きません。 |
| 🖥️ | **4 つの出力** | ターミナル用テキスト、JSON、PR コメント用 Markdown、GitHub コードスキャン用 SARIF、さらに単体の HTML レポートと PDF。 |
| 🧪 | **390 のテスト** | ルール、エンジン、PDF、トラフィック、翻訳、Web UI、そして README とコードでルール数が食い違うと失敗するテスト。 |

ルールのカタログはルールから生成し、ある節がルールを失うと失敗するテストがあります：[docs/rule-catalogue.md](docs/rule-catalogue.md)。

## 実測値

下のすべての数値は、このツリー上で、表の下に書いたマシンで測ったものです。

| 項目 | 数値 | 測り方 |
| --- | --- | --- |
| テストスイート | **390 テスト、10.0 秒** | `python3 -m unittest discover -s tests` 自身の計測 |
| サンプルボットのチェック | **73 ms**（5 回の中央値） | `python3 -m wapc check samples/nile-home-bot.json`、実時間、冷えたインタプリタ |
| webhook ログのスキャン | **55 ms**（5 回の中央値） | `python3 -m wapc scan samples/webhook-log.jsonl` |
| PDF レポート | **105 ms**、117,090 バイト | `--pdf`、実時間。埋め込みフォントのサブセットを含む 9 ページ |
| ルール | **54** — 文面ルール 43、トラフィックルール 11 | テストスイートが `wapc/rules.py` と `wapc/traffic_rules.py` から数えた |
| 言語 | **7** | `wapc/i18n.py`。異議申し立ての手紙も同じ 7 言語 |
| コード | `wapc/` に **12,830 行**の Python、テスト 3,574 行 | それぞれ `wc -l` |
| 実行時依存 | **0** | `pyproject.toml` の `dependencies` は空。`pip install` の手順はありません |

マシン：Intel Xeon 2.30 GHz の 4 vCPU、メモリ 15 GB、Linux 6.18、Python 3.10.20。

## 仕組み

下の図は `docs/gen_architecture.py` がモジュールツリーから生成したものです。ノードはこのリポジトリのファイル、矢印はそれらの間に実際にある import です。モジュールごとの行数を含む同じ図は [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) にあります。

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

## アーキテクチャ

1 パッケージ、標準ライブラリのみ、動かすサービスなし。

```
wapc/
├── cli.py          check、scan、fix、serve、appeal、bench、health、quiz、diff、optouts、rules
├── model.py        ボット仕様、Meta のテンプレート JSON、ログ、プレーンテキストを 1 つの形に
├── engine.py       ルールを走らせて結果を組み立てる
├── rules.py        文面と仕様の 43 ルール、それぞれ条項と修正付き
├── traffic_rules.py 実際の送信ログと webhook ログに対する 11 ルール
├── policy.py       条項の本文とリンクを 1 か所に
├── fixer.py        安全に書き換えられるもの、できないもの
├── risk.py         スコア、評価、品質モデル
├── report.py       テキスト、JSON、Markdown、SARIF、HTML
├── pdf.py          PDF ライター。フォントサブセット、字形結合、RTL
├── appeal.py       手紙、7 言語
├── bench.py        Meta の判定に対する予測の測定
├── health.py       Meta の webhook からのアカウントとテンプレートの警告
├── quiz.py         質問票を仕様に変換
├── diff.py         2 回の実行の差分
├── editor.py       テンプレートエディターとスマホ表示
├── receiver.py     自前の webhook 受信とダッシュボード
├── optouts.py      配信停止リスト
├── i18n.py         7 言語、言語ごとに 1 つの辞書
├── server.py       ローカル Web UI
└── catalogue.py    ルールカタログ、ルールから生成
```

設計を支える 3 つのルール：

1. **どの指摘も条項を指す。** 適用するポリシー本文を引用できないルールは出荷しません。ある節がルールを失うとカタログのテストが失敗します。
2. **何もアップロードしない。** ローカルのファイルを読み、ローカルのファイルを書きます。Web UI はブラウザの中で処理し、そのページにそう書きます。
3. **ツールは見えないものを言う。** アカウント、品質評価、テンプレート履歴にはアクセスできず、すべてのレポートがそう書きます。出せない判定をほのめかすことはしません。

## これは何ではないか

- **Meta の決定ではありません。** ここでの通過は承認ではなく、ここでの指摘は却下ではありません。テンプレートを承認するのも番号を制限するのも Meta だけです。
- **法的助言ではありません。** 公開ポリシーの丁寧な読解で、条項を引用してありますから自分で確認できます。
- **あなたのアカウントをスキャンしません。** API アクセスもトークンもアカウントデータもありません。渡したファイルを読みます。
- **24 時間ウィンドウを保証しません。** ログに送信種別がなければウィンドウは計算せず、推測せずにそう書きます。
- **ポリシーの翻訳者ではありません。** 条項はどの言語でも公式の英語原文のままです。翻訳されるのはツール自身の言葉だけです。
- **ポリシーを読む代わりにはなりません。** ルールのある節はすべて覆い、カタログがどの節かを正確に示します。

## ロードマップ

下のどれも完了したとは主張していません。

- [ ] あなたが渡すトークンで Meta のテンプレート一覧を直接読む（読み取り専用）。予測が実際の承認履歴を使えるように
- [ ] ルールエディター：条項とテストを添えてルールを追加し、エンジンには触れない
- [ ] 文面を変えた pull request に指摘をコメントする GitHub Action
- [ ] 文面ルールのアラビア語方言を増やす。証拠の基準は同じまま

より詳しいガイド（クイックスタート、実例、FAQ、トラブルシューティング）は [docs/GUIDE.md](docs/GUIDE.md) にあります。

## コントリビュート

```bash
python3 -m unittest discover -s tests -v   # 390 テスト、約 11 秒
python3 scripts/gen_catalogue.py           # docs/rule-catalogue.md を書き換え
```

新しいルールには、適用する条項、引用、修正、テストが必要です。この README が述べる数値を変えたら、同じ pull request で測り直してください。README とコードが食い違えば `tests/test_docs.py` が教えてくれます。ルールの全文は [CONTRIBUTING.md](CONTRIBUTING.md) にあります。

## コミュニティ

- **Issues：** <https://github.com/Saferico/whatsapp-policy-checker/issues> が唯一の窓口です。Discord もチャットルームもメーリングリストもありません。
- **セキュリティ：** 動くエクスプロイトを含めずに影響を書いた issue を開いてください。非公開の窓口を用意します。

## ライセンス

MIT。[LICENSE](LICENSE) を参照。

---

[Talkixa](https://talkixa.com) の私たち自身の WhatsApp 自動化のために作りました。独立したツールです：Talkixa がこれらのチェックを代わりに実行することはありません。
