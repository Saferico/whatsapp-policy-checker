# wa-policy-check

[English](README.md) · [العربية](README.ar.md) · [中文](README.zh-CN.md) · [Español](README.es.md) · [日本語](README.ja.md) · **한국어** · [Português (BR)](README.pt-BR.md)

**WhatsApp 봇을 붙여 넣으세요. 어기는 정책 조항, 다시 쓴 문구, 고친 사본이 나옵니다. 오프라인으로, 계정도 API 키도 없이.**

[![version](https://img.shields.io/badge/version-1.0.0-2ea44f)](https://github.com/Saferico/whatsapp-policy-checker/releases/tag/v1.0.0)
![license](https://img.shields.io/badge/license-MIT-2ea44f)
![python](https://img.shields.io/badge/python-%E2%89%A53.10-3776ab)
![tests](https://img.shields.io/badge/tests-390%20passing-2ea44f)
![dependencies](https://img.shields.io/badge/runtime%20dependencies-0-2ea44f)
![rules](https://img.shields.io/badge/rules-54-2ea44f)

![로컬 웹 UI: 예제 봇을 불러오고 검사하면 결과가 나옵니다. 점수, 심각 9건, 그리고 정책 본문을 인용한 첫 지적과 수정](docs/hero.gif)

[▶ demo.mp4](docs/demo.mp4) · 22.2 s · 1180x760 · H.264 · no audio
[⚖ 대안과의 비교](docs/COMPARISON.md)

*모형이 아니라 실행 중인 웹 UI에서 녹화했습니다: `python3 -m wapc serve`, 예제 불러오기, 검사, 그리고 지적.*

## 왜 이것이 있는가

Meta의 WhatsApp Business Messaging Policy는 산문입니다. 템플릿이 거부되고 번호가 제한되는데, 그 이유는 조항 하나이고, 봇을 쓴 사람을 위해 쓰이지 않은 문서에서 직접 찾아야 합니다.

이 도구는 이미 가지고 있는 봇을 읽습니다: 플로, 템플릿, 옵트인 기록, 또는 그것이 만드는 webhook 로그. 그리고 조항을 어기는 줄 옆에 놓고 수정도 씁니다. 당신의 기계에서, 당신의 파일에 대해 돕니다. 당신의 계정, 품질 평가, 템플릿 이력은 보이지 않으며, 그것이 쓰는 모든 페이지에 그렇게 적습니다.

Meta의 판정도 법률 자문도 아닙니다. 보내기 전에 공개된 정책을 꼼꼼히 읽는 일입니다.

## 설치

명령 한 줄, 파이썬 표준 라이브러리만, 설치할 것 없음:

```bash
git clone https://github.com/Saferico/whatsapp-policy-checker.git && cd whatsapp-policy-checker && python3 -m wapc check samples/nile-home-bot.json
```

Python 3.10 이상. `pip install`도, 내려받을 의존성도, 빌드 단계도 없습니다: 검사기, PDF 작성기, 폰트 서브셋, 웹 UI가 모두 표준 라이브러리입니다. 패키지가 좋다면 `pip install .`로 `wa-policy-check` 명령이 생기고, `docker build -t wa-policy-check .`로 이미지를 만듭니다.

## 어떻게 보이는가

| 스크린샷 | 보여 주는 것 |
| --- | --- |
| <img src="docs/screenshot-wizard.png" width="420" alt="예제 봇을 불러온 웹 UI"> | **웹 UI.** 설명을 붙이거나, 파일을 올리거나, 예제를 불러옵니다. 브라우저 밖으로 나가는 것은 없습니다. `python3 -m wapc serve`, 또는 URL에 `?demo=1`을 붙이면 바로 동작하는 모습을 봅니다. |
| <img src="docs/screenshot-report.png" width="420" alt="보고서: 점수, 심각도 건수, 조항과 수정이 있는 지적"> | **보고서.** 0~100 점수와 등급, 심각도별 지적, 그리고 각 지적마다: 위치, 문제의 줄, 조항의 그대로 인용과 링크, 수정. 이것이 예제 봇입니다: 지적 20건, 그중 심각 9건. |
| <img src="docs/screenshot-finding.png" width="420" alt="지적 하나의 상세"> | **지적 하나를 전부.** 심각도, 어느 플로에서 왔는지, 문제의 문구 자체(아랍어 포함), 정책 본문, 조항 링크, 그리고 실행할 수 있는 단계로 쓴 수정. |
| <img src="docs/screenshot-wizard-ar.png" width="420" alt="같은 보고서의 아랍어판, 오른쪽에서 왼쪽"> | **아랍어, 오른쪽에서 왼쪽.** 화면, 지적, 수정이 모두 아랍어입니다. 인용되는 조항은 공식 영어 원문 그대로입니다. 그것이 당신이 답해야 할 문장이기 때문입니다. |
| <img src="docs/screenshot-cli.png" width="420" alt="터미널에서의 CLI 검사"> | **CLI.** `wa-policy-check check bot.json`: 심각도 건수, 점수, 템플릿 심사 예측, 그리고 각 지적과 그 조항. 심각한 지적이 있으면 종료 코드 1이라 CI 게이트로 쓸 수 있습니다. |
| <img src="docs/screenshot-traffic.png" width="420" alt="webhook 로그 스캔"> | **실제 트래픽.** Cloud API webhook 로그나 발송 로그를 향하게 하면 실제로 나간 것을 검사합니다: 옵트아웃 이후 발송, 24시간 창 밖 발송, Meta 자체의 오류 코드. |
| <img src="docs/screenshot-pdf.png" width="420" alt="PDF 보고서"> | **PDF.** `--pdf report.pdf`는 폰트를 내장한 아홉 쪽 보고서를 씁니다. 어디서 열어도 같고 검색도 됩니다. 아랍어는 글자를 잇고 오른쪽에서 왼쪽으로 조판합니다. |
| <img src="docs/screenshot-appeal.png" width="420" alt="이의 제기 편지 패널"> | **이의 제기 편지.** 이미 제한된 번호를 위해: 당신의 지적이 그 편지가 되고, 항목마다 조항이 인용되며 Meta 자체의 이의 제기 경로가 링크됩니다. |

## 무엇이 들어 있나

| | 무엇 | 세부 |
| --- | --- | --- |
| 📜 | **54개 규칙 실행** | 43개는 문구와 설명에, 11개는 실제 트래픽 로그에. 모든 규칙이 적용하는 조항을 지목하고 인용하며 수정을 제시합니다. |
| 🧾 | **조항 인용** | 모든 지적이 정책 본문을 그대로, 그 절의 링크와 함께 가집니다. 출처는 2026년 9월 23일 갱신된 WhatsApp Business Messaging Policy, Messaging Guidelines, 또는 Meta의 템플릿 심사 문서입니다. |
| 🧮 | **점수와 예측** | 봇은 0~100과 등급을 받습니다. 각 템플릿은 통과/경고/실패, 점수, 그리고 Meta 분류기가 붙일 가능성이 높은 카테고리를 받습니다. |
| 🔁 | **`wapc fix`** | 안전하게 다시 쓸 수 있는 것(변수, 카테고리, 중지 문구, 옵트아웃과 사람 인계 플로, 자유 형식 대량 발송을 템플릿 초안으로)을 다시 쓰고, 당신만 고칠 수 있는 것을 나열합니다. 옵트인 기록이나 개인정보 처리방침을 만들어 내지 않습니다. |
| 📥 | **이미 있는 것을 읽음** | JSON 봇 설명, WhatsApp Manager나 `GET /<WABA_ID>/message_templates`에서 오는 Meta 템플릿 JSON, Cloud API webhook 로그, 발송 한 건당 한 줄 로그, 또는 일반 텍스트. |
| 🌍 | **일곱 언어** | 영어, 아랍어, 프랑스어, 스페인어, 포르투갈어, 독일어, 터키어: 문구 규칙이 일곱 언어에서 용어를 찾고, 보고서와 PDF와 웹 UI도 번역됩니다. `en`, `ar`, `fr`, `es`, `pt`, `de`, `tr`. |
| ✉️ | **이의 제기 편지** | 당신의 지적으로 만들어지고, 항목마다 조항이 인용되며 Meta의 이의 제기 경로가 링크됩니다. |
| 🎯 | **`wapc bench`: 확인할 수 있는 정확도** | `GET /<WABA_ID>/message_templates`로 내보낸 자신의 템플릿에 Meta의 결정을 숨긴 채 예측을 돌리고, Meta가 거절한 것 중 몇 개를 맞혔는지, 오경보, 카테고리 적중률을 거절 사유별로 보여 줍니다. [docs/BENCHMARK.md](docs/BENCHMARK.md) |
| 🩺 | **`wapc health`: 계정 경고** | Meta가 이미 보내는 웹훅(제한, 알림, 템플릿 상태·품질·카테고리 변경, 메시지 한도)을 읽고 지금 열려 있는 문제를 나열합니다. cron용 종료 코드 포함. |
| 📝 | **`wapc quiz`: 명세 없이** | 도구의 일곱 언어로 된 15개의 쉬운 질문. CLI나 웹 UI의 `/quiz`에서 답하면 답이 명세가 되고 모든 규칙으로 검사됩니다. |
| 🧾 | **템플릿 시트** | `name`, `category`, `body`와 선택 열 `header`, `footer`, `buttons`, `examples`가 있는 CSV(쉼표, 세미콜론, 탭)를 템플릿 묶음으로 읽습니다. |
| ⚖️ | **각국의 동의 법** | EU·EEA·영국, 브라질, 인도 대상 마케팅에서 기록 없는 옵트인을 법 조문과 함께 지적합니다: GDPR 제7조 1항, LGPD 제8조 2항, DPDP법 제6조 10항. |
| 🔀 | **`wapc diff`** | 두 버전 사이에 고쳐진, 새로 생긴, 아직 남은 지적을 풀 리퀘스트용으로 보여 줍니다. Action에서는 `base-ref`로 씁니다. 거절이 예상되는 템플릿에는 Meta가 줄 법한 거절 코드도 표시합니다. |
| ✍️ | **템플릿 편집기** | 웹 UI의 `/editor`: 입력하는 동안 휴대폰 화면으로 보이고, 그 아래에 예측, Meta가 매길 법한 카테고리와 거절 코드, 지적과 수정, 더 안전한 다시 쓰기, Meta의 `POST /<WABA_ID>/message_templates`에 그대로 보낼 JSON이 나옵니다. |
| 🇮🇳 | **힌디어 문구** | 문구 규칙이 힌디어도 읽습니다: 혜택, 사기, 협박, 카드 번호나 Aadhaar 요구, 수신 거부 안내. 보고서는 일곱 언어 그대로입니다. |
| 🎠 | **캐러셀과 기간 한정 오퍼 템플릿** | 카드 캐러셀(2~10장, 모든 카드 같은 구성, 본문 160자, 버튼 25자)과 기간 한정 오퍼(오퍼 문구 16자, 본문 600자, 푸터 없음)를 읽고 검사합니다. |
| 📡 | **자체 웹훅 수신기** | `wapc serve --webhook-log hooks.jsonl`이 Meta의 구독 확인에 응답하고, 각 페이로드의 `X-Hub-Signature-256`을 앱 시크릿으로 검증하며, 로그를 내 디스크에 두고 `/dashboard`에서 계정 상태를 보여 줍니다. |
| 🔕 | **수신 거부 목록** | `wapc optouts hooks.jsonl -o suppress.csv`가 중단을 요청한 번호를 모두 뽑습니다. STOP 답장, WhatsApp 자체 마케팅 설정(`user_preferences`), Meta 오류 131050. 이후 START나 `resume`이 오면 빠집니다. 대시보드에서 같은 CSV를 받을 수 있습니다. |
| 🔔 | **알림과 지표** | `WAPC_ALERT_URL`을 설정하면 제한, 차단, 일시 중지된 템플릿을 Meta가 보내는 즉시 Slack이나 Discord로 알립니다. 고객 정보는 넣지 않습니다. `/metrics`는 Prometheus 형식입니다. |
| 📈 | **품질 모델** | 트래픽 로그에서: 계정이 어느 쪽으로 움직이는지, 품질, 한도, 요인. 어디서나 모델이라고 표시하고 Meta의 판정이라고 쓰지 않습니다. |
| 🖥️ | **네 가지 출력** | 터미널 텍스트, JSON, PR 코멘트용 Markdown, GitHub 코드 스캔용 SARIF, 그리고 독립 HTML 보고서와 PDF. |
| 🧪 | **390개 테스트** | 규칙, 엔진, PDF, 트래픽, 번역, 웹 UI, 그리고 README와 코드의 규칙 수가 어긋나면 실패하는 테스트. |

규칙 카탈로그는 규칙에서 생성되며, 어떤 절이 규칙을 잃으면 실패하는 테스트가 있습니다: [docs/rule-catalogue.md](docs/rule-catalogue.md).

## 실측 수치

아래 모든 수치는 이 트리에서, 표 아래 적은 기계에서 측정했습니다.

| 항목 | 수치 | 측정 방법 |
| --- | --- | --- |
| 테스트 묶음 | **390개 테스트, 10.0초** | `python3 -m unittest discover -s tests` 자체 측정 |
| 예제 봇 검사 | **73 ms** (5회 중앙값) | `python3 -m wapc check samples/nile-home-bot.json`, 실제 시간, 차가운 인터프리터 |
| webhook 로그 스캔 | **55 ms** (5회 중앙값) | `python3 -m wapc scan samples/webhook-log.jsonl` |
| PDF 보고서 | **105 ms**, 117,090바이트 | `--pdf`, 실제 시간. 내장 폰트 서브셋을 포함한 아홉 쪽 |
| 규칙 | **54** — 문구 규칙 43, 트래픽 규칙 11 | 테스트 묶음이 `wapc/rules.py`와 `wapc/traffic_rules.py`에서 셈 |
| 언어 | **7** | `wapc/i18n.py`. 이의 제기 편지도 같은 일곱 언어 |
| 코드 | `wapc/`에 **12,830줄** 파이썬, 테스트 3,574줄 | 각각 `wc -l` |
| 실행 시 의존성 | **0** | `pyproject.toml`의 `dependencies`가 비어 있음. `pip install` 단계 없음 |

기계: Intel Xeon 2.30 GHz 4 vCPU, 메모리 15 GB, Linux 6.18, Python 3.10.20.

## 동작 방식

아래 그림은 `docs/gen_architecture.py`가 모듈 트리에서 생성한 것입니다. 노드는 이 저장소의 파일이고 화살표는 그들 사이에 실제로 있는 import입니다. 모듈별 줄 수가 담긴 같은 그래프는 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)에 있습니다.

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

## 구조

패키지 하나, 표준 라이브러리만, 돌릴 서비스 없음.

```
wapc/
├── cli.py          check, scan, fix, serve, appeal, bench, health, quiz, diff, optouts, rules
├── model.py        봇 설명, Meta 템플릿 JSON, 로그, 일반 텍스트를 하나의 형태로
├── engine.py       규칙을 돌려 결과를 만듦
├── rules.py        문구와 설명에 대한 43개 규칙, 각각 조항과 수정 포함
├── traffic_rules.py 실제 발송·webhook 로그에 대한 11개 규칙
├── policy.py       조항 본문과 링크를 한곳에
├── fixer.py        안전하게 다시 쓸 수 있는 것과 없는 것
├── risk.py         점수, 등급, 품질 모델
├── report.py       텍스트, JSON, Markdown, SARIF, HTML
├── pdf.py          PDF 작성기. 폰트 서브셋, 글자 잇기, RTL
├── appeal.py       편지, 일곱 언어
├── bench.py        Meta의 결정에 대한 예측 측정
├── health.py       Meta 웹훅에서 나오는 계정과 템플릿 경고
├── quiz.py         질문지를 명세로 변환
├── diff.py         두 실행 사이의 변화
├── editor.py       템플릿 편집기와 휴대폰 미리보기
├── receiver.py     자체 웹훅 수신기와 대시보드
├── optouts.py      수신 거부 목록
├── i18n.py         일곱 언어, 언어마다 사전 하나
├── server.py       로컬 웹 UI
└── catalogue.py    규칙 카탈로그, 규칙에서 생성
```

설계를 떠받치는 세 가지 규칙:

1. **모든 지적이 조항을 가리킨다.** 적용하는 정책 본문을 인용할 수 없는 규칙은 출시하지 않습니다. 어떤 절이 규칙을 잃으면 카탈로그 테스트가 실패합니다.
2. **아무것도 업로드하지 않는다.** 로컬 파일을 읽고 로컬 파일을 씁니다. 웹 UI는 브라우저 안에서 처리하고, 그 페이지에 그렇게 적습니다.
3. **도구는 보이지 않는 것을 말한다.** 계정, 품질 평가, 템플릿 이력에 접근할 수 없고 모든 보고서가 그렇게 적습니다. 낼 수 없는 판정을 암시하지 않습니다.

## 이것이 아닌 것

- **Meta의 결정이 아닙니다.** 여기서의 통과는 승인이 아니고, 여기서의 지적은 거부가 아닙니다. 템플릿을 승인하고 번호를 제한하는 것은 Meta뿐입니다.
- **법률 자문이 아닙니다.** 공개 정책을 꼼꼼히 읽은 것이고, 조항을 인용해 두었으니 직접 확인할 수 있습니다.
- **당신의 계정을 스캔하지 않습니다.** API 접근도 토큰도 계정 데이터도 없습니다. 준 파일을 읽습니다.
- **24시간 창을 보장하지 않습니다.** 로그에 발송 유형이 없으면 창을 계산하지 않고, 추측하는 대신 그렇게 적습니다.
- **정책의 번역기가 아닙니다.** 조항은 어느 언어에서도 공식 영어 원문 그대로입니다. 번역되는 것은 도구 자신의 말뿐입니다.
- **정책 읽기를 대신하지 않습니다.** 규칙이 있는 모든 절을 다루고, 카탈로그가 어느 절인지 정확히 보여 줍니다.

## 로드맵

아래 어느 것도 완료라고 주장하지 않습니다.

- [ ] 당신이 주는 토큰으로 Meta의 템플릿 목록을 직접 읽기(읽기 전용). 예측이 실제 승인 이력을 쓰도록
- [ ] 규칙 편집기: 조항과 테스트를 붙여 규칙을 추가하고 엔진은 건드리지 않기
- [ ] 문구를 바꾼 pull request에 지적을 코멘트하는 GitHub Action
- [ ] 문구 규칙의 아랍어 방언 늘리기, 증거 기준은 그대로

더 긴 안내서(빠른 시작, 실제 예, FAQ, 문제 해결)는 [docs/GUIDE.md](docs/GUIDE.md)에 있습니다.

## 기여

```bash
python3 -m unittest discover -s tests -v   # 390개 테스트, 약 11초
python3 scripts/gen_catalogue.py           # docs/rule-catalogue.md를 다시 씀
```

새 규칙에는 적용하는 조항, 인용, 수정, 테스트가 필요합니다. 이 README가 말하는 수치를 바꾸면 같은 pull request에서 다시 재세요. README와 코드가 어긋나면 `tests/test_docs.py`가 알려 줍니다. 전체 규칙은 [CONTRIBUTING.md](CONTRIBUTING.md)에 있습니다.

## 커뮤니티

- **Issues:** <https://github.com/Saferico/whatsapp-policy-checker/issues>가 유일한 창구입니다. Discord도, 채팅방도, 메일링 리스트도 없습니다.
- **보안:** 동작하는 공격 코드 없이 영향을 적은 이슈를 열어 주세요. 비공개 창구를 마련합니다.

## 라이선스

MIT. [LICENSE](LICENSE)를 보세요.

---

[Talkixa](https://talkixa.com)의 우리 자신의 WhatsApp 자동화를 위해 만들었습니다. 독립 도구입니다: Talkixa가 이 검사를 대신 실행하지 않습니다.
