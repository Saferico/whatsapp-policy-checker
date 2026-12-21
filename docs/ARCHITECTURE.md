# Architecture

Generated from the module tree by `python3 docs/gen_architecture.py`.
The nodes and the arrows below are the files in this repository and the imports that exist between them; nothing here is drawn by hand.

```mermaid
flowchart TD
  subgraph wapc["wapc"]
    wapc___init___py["__init__.py"]
    wapc___main___py["__main__.py"]
    wapc_appeal_py["appeal.py"]
    wapc_catalogue_py["catalogue.py"]
    wapc_cli_py["cli.py"]
    wapc_engine_py["engine.py"]
    wapc_fixer_py["fixer.py"]
    wapc_i18n_py["i18n.py"]
    wapc_lexicons_py["lexicons.py"]
    wapc_model_py["model.py"]
    wapc_pdf_py["pdf.py"]
    wapc_policy_py["policy.py"]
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
  wapc_catalogue_py --> wapc___init___py
  wapc_catalogue_py --> wapc_policy_py
  wapc_catalogue_py --> wapc_report_py
  wapc_catalogue_py --> wapc_rules_py
  wapc_catalogue_py --> wapc_traffic_rules_py
  wapc_cli_py --> wapc___init___py
  wapc_cli_py --> wapc_appeal_py
  wapc_cli_py --> wapc_engine_py
  wapc_cli_py --> wapc_fixer_py
  wapc_cli_py --> wapc_model_py
  wapc_cli_py --> wapc_pdf_py
  wapc_cli_py --> wapc_policy_py
  wapc_cli_py --> wapc_report_py
  wapc_cli_py --> wapc_rules_py
  wapc_cli_py --> wapc_server_py
  wapc_cli_py --> wapc_traffic_py
  wapc_cli_py --> wapc_traffic_rules_py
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
  wapc_pdf_py --> wapc___init___py
  wapc_pdf_py --> wapc_i18n_py
  wapc_pdf_py --> wapc_policy_py
  wapc_pdf_py --> wapc_report_py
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
  wapc_server_py --> wapc_engine_py
  wapc_server_py --> wapc_fixer_py
  wapc_server_py --> wapc_i18n_py
  wapc_server_py --> wapc_model_py
  wapc_server_py --> wapc_pdf_py
  wapc_server_py --> wapc_policy_py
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
| `wapc/appeal.py` | 500 | `wapc/__init__.py`<br>`wapc/engine.py`<br>`wapc/i18n.py`<br>`wapc/pdf.py`<br>`wapc/policy.py`<br>`wapc/report.py` |
| `wapc/catalogue.py` | 213 | `wapc/__init__.py`<br>`wapc/policy.py`<br>`wapc/report.py`<br>`wapc/rules.py`<br>`wapc/traffic_rules.py` |
| `wapc/cli.py` | 323 | `wapc/__init__.py`<br>`wapc/appeal.py`<br>`wapc/engine.py`<br>`wapc/fixer.py`<br>`wapc/model.py`<br>`wapc/pdf.py`<br>`wapc/policy.py`<br>`wapc/report.py`<br>`wapc/rules.py`<br>`wapc/server.py`<br>`wapc/traffic.py`<br>`wapc/traffic_rules.py` |
| `wapc/engine.py` | 227 | `wapc/__init__.py`<br>`wapc/model.py`<br>`wapc/policy.py`<br>`wapc/risk.py`<br>`wapc/rules.py`<br>`wapc/templates.py`<br>`wapc/traffic.py`<br>`wapc/traffic_rules.py` |
| `wapc/fixer.py` | 378 | `wapc/__init__.py`<br>`wapc/engine.py`<br>`wapc/model.py`<br>`wapc/rules.py`<br>`wapc/templates.py` |
| `wapc/i18n.py` | 891 | — |
| `wapc/lexicons.py` | 213 | `wapc/rules.py` |
| `wapc/model.py` | 499 | — |
| `wapc/pdf.py` | 691 | `wapc/__init__.py`<br>`wapc/i18n.py`<br>`wapc/policy.py`<br>`wapc/report.py` |
| `wapc/policy.py` | 520 | — |
| `wapc/report.py` | 496 | `wapc/__init__.py`<br>`wapc/engine.py`<br>`wapc/i18n.py`<br>`wapc/policy.py`<br>`wapc/rules.py` |
| `wapc/risk.py` | 147 | — |
| `wapc/rules.py` | 1923 | `wapc/__init__.py`<br>`wapc/lexicons.py`<br>`wapc/model.py`<br>`wapc/policy.py`<br>`wapc/templates.py`<br>`wapc/verticals.py` |
| `wapc/server.py` | 490 | `wapc/__init__.py`<br>`wapc/appeal.py`<br>`wapc/engine.py`<br>`wapc/fixer.py`<br>`wapc/i18n.py`<br>`wapc/model.py`<br>`wapc/pdf.py`<br>`wapc/policy.py`<br>`wapc/report.py`<br>`wapc/rules.py`<br>`wapc/traffic.py`<br>`wapc/webui.py` |
| `wapc/templates.py` | 198 | `wapc/model.py`<br>`wapc/rules.py` |
| `wapc/traffic.py` | 731 | — |
| `wapc/traffic_rules.py` | 401 | `wapc/model.py`<br>`wapc/rules.py`<br>`wapc/traffic.py` |
| `wapc/verticals.py` | 416 | — |
| `wapc/webui.py` | 355 | `wapc/__init__.py`<br>`wapc/i18n.py`<br>`wapc/policy.py`<br>`wapc/report.py` |

21 modules, 9,625 lines of Python outside `tests/`, `docs/`, `samples/` and `scripts/`.

Generated 2026-12-21.
