# Architecture

Generated from the module tree by `python3 docs/gen_architecture.py`.
The nodes and the arrows below are the files in this repository and the imports that exist between them; nothing here is drawn by hand.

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

## Modules

| File | Lines | Imports from this repository |
| --- | ---: | --- |
| `wapc/__init__.py` | 3 | — |
| `wapc/__main__.py` | 10 | `wapc/cli.py` |
| `wapc/appeal.py` | 544 | `wapc/__init__.py`<br>`wapc/engine.py`<br>`wapc/i18n.py`<br>`wapc/pdf.py`<br>`wapc/policy.py`<br>`wapc/report.py` |
| `wapc/bench.py` | 502 | `wapc/__init__.py`<br>`wapc/engine.py`<br>`wapc/model.py`<br>`wapc/templates.py` |
| `wapc/catalogue.py` | 213 | `wapc/__init__.py`<br>`wapc/policy.py`<br>`wapc/report.py`<br>`wapc/rules.py`<br>`wapc/traffic_rules.py` |
| `wapc/cli.py` | 511 | `wapc/__init__.py`<br>`wapc/appeal.py`<br>`wapc/bench.py`<br>`wapc/diff.py`<br>`wapc/engine.py`<br>`wapc/fixer.py`<br>`wapc/health.py`<br>`wapc/model.py`<br>`wapc/optouts.py`<br>`wapc/pdf.py`<br>`wapc/policy.py`<br>`wapc/quiz.py`<br>`wapc/receiver.py`<br>`wapc/report.py`<br>`wapc/rules.py`<br>`wapc/server.py`<br>`wapc/traffic.py`<br>`wapc/traffic_rules.py` |
| `wapc/diff.py` | 133 | `wapc/__init__.py`<br>`wapc/cli.py`<br>`wapc/engine.py`<br>`wapc/model.py`<br>`wapc/traffic.py` |
| `wapc/editor.py` | 386 | `wapc/__init__.py`<br>`wapc/engine.py`<br>`wapc/fixer.py`<br>`wapc/i18n.py`<br>`wapc/model.py`<br>`wapc/report.py` |
| `wapc/engine.py` | 227 | `wapc/__init__.py`<br>`wapc/model.py`<br>`wapc/policy.py`<br>`wapc/risk.py`<br>`wapc/rules.py`<br>`wapc/templates.py`<br>`wapc/traffic.py`<br>`wapc/traffic_rules.py` |
| `wapc/fixer.py` | 380 | `wapc/__init__.py`<br>`wapc/engine.py`<br>`wapc/model.py`<br>`wapc/rules.py`<br>`wapc/templates.py` |
| `wapc/health.py` | 390 | — |
| `wapc/i18n.py` | 948 | — |
| `wapc/lexicons.py` | 254 | `wapc/rules.py` |
| `wapc/model.py` | 691 | — |
| `wapc/optouts.py` | 140 | `wapc/__init__.py`<br>`wapc/traffic.py` |
| `wapc/pdf.py` | 721 | `wapc/__init__.py`<br>`wapc/i18n.py`<br>`wapc/policy.py`<br>`wapc/report.py` |
| `wapc/policy.py` | 592 | — |
| `wapc/quiz.py` | 437 | — |
| `wapc/receiver.py` | 252 | `wapc/__init__.py`<br>`wapc/engine.py`<br>`wapc/health.py`<br>`wapc/optouts.py`<br>`wapc/report.py`<br>`wapc/traffic.py` |
| `wapc/report.py` | 497 | `wapc/__init__.py`<br>`wapc/engine.py`<br>`wapc/i18n.py`<br>`wapc/policy.py`<br>`wapc/rules.py` |
| `wapc/risk.py` | 150 | — |
| `wapc/rules.py` | 2178 | `wapc/__init__.py`<br>`wapc/lexicons.py`<br>`wapc/model.py`<br>`wapc/policy.py`<br>`wapc/templates.py`<br>`wapc/verticals.py` |
| `wapc/server.py` | 776 | `wapc/__init__.py`<br>`wapc/appeal.py`<br>`wapc/bench.py`<br>`wapc/editor.py`<br>`wapc/engine.py`<br>`wapc/fixer.py`<br>`wapc/health.py`<br>`wapc/i18n.py`<br>`wapc/model.py`<br>`wapc/pdf.py`<br>`wapc/policy.py`<br>`wapc/quiz.py`<br>`wapc/receiver.py`<br>`wapc/report.py`<br>`wapc/rules.py`<br>`wapc/traffic.py`<br>`wapc/webui.py` |
| `wapc/templates.py` | 234 | `wapc/model.py`<br>`wapc/rules.py` |
| `wapc/traffic.py` | 745 | — |
| `wapc/traffic_rules.py` | 401 | `wapc/model.py`<br>`wapc/rules.py`<br>`wapc/traffic.py` |
| `wapc/verticals.py` | 416 | — |
| `wapc/webui.py` | 378 | `wapc/__init__.py`<br>`wapc/i18n.py`<br>`wapc/policy.py`<br>`wapc/report.py` |

28 modules, 13,109 lines of Python outside `tests/`, `docs/`, `samples/` and `scripts/`.

Generated 2026-12-24.
