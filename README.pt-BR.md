# wa-policy-check

[English](README.md) · [العربية](README.ar.md) · [中文](README.zh-CN.md) · [Español](README.es.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **Português (BR)**

**Cole seu bot de WhatsApp. Receba o artigo da política que ele viola, a reescrita e uma cópia corrigida — offline, sem conta e sem chave de API.**

[![version](https://img.shields.io/badge/version-1.0.0-2ea44f)](https://github.com/Saferico/whatsapp-policy-checker/releases/tag/v1.0.0)
![license](https://img.shields.io/badge/license-MIT-2ea44f)
![python](https://img.shields.io/badge/python-%E2%89%A53.10-3776ab)
![tests](https://img.shields.io/badge/tests-390%20passing-2ea44f)
![dependencies](https://img.shields.io/badge/runtime%20dependencies-0-2ea44f)
![rules](https://img.shields.io/badge/rules-54-2ea44f)

![A interface web local: o bot de exemplo é carregado, verificado, e os resultados aparecem — uma pontuação, nove achados críticos e o primeiro achado com o texto da política citado e a correção](docs/hero.gif)

[▶ demo.mp4](docs/demo.mp4) · 22.2 s · 1180x760 · H.264 · no audio
[⚖ Comparação com as alternativas](docs/COMPARISON.md)

*Gravado da interface web rodando, não é maquete: `python3 -m wapc serve`, carregar o exemplo, verificar, e os achados.*

## Por que isto existe

A política de WhatsApp Business Messaging da Meta é prosa. Um template é rejeitado, ou um número é restrito, e o motivo é um artigo que você precisa encontrar sozinho num documento que não foi escrito para quem escreveu o bot.

Esta ferramenta lê o bot que você já tem — seus fluxos, templates, registros de opt-in, ou o log de webhook que ele produz — e coloca o artigo ao lado da linha que o viola, com a correção escrita. Roda na sua máquina, nos seus arquivos. Não consegue ver sua conta, sua nota de qualidade nem seu histórico de templates, e diz isso em cada página que escreve.

Não é um veredito da Meta nem aconselhamento jurídico. É uma leitura cuidadosa da política publicada, antes de enviar.

## Instalação

Um comando, só a biblioteca padrão do Python, nada para instalar:

```bash
git clone https://github.com/Saferico/whatsapp-policy-checker.git && cd whatsapp-policy-checker && python3 -m wapc check samples/nile-home-bot.json
```

Python 3.10 ou superior. Sem `pip install`, sem dependência para baixar, sem etapa de build: o verificador, o escritor de PDF, o subconjunto de fontes e a interface web são biblioteca padrão. Prefere pacote? `pip install .` dá o comando `wa-policy-check`, e `docker build -t wa-policy-check .` dá a imagem.

## Como é

| Captura | O que mostra |
| --- | --- |
| <img src="docs/screenshot-wizard.png" width="420" alt="A interface web com o bot de exemplo carregado"> | **A interface web.** Cole uma descrição, envie um arquivo ou carregue o exemplo; nada sai do navegador. `python3 -m wapc serve`, ou acrescente `?demo=1` para ver funcionando na hora. |
| <img src="docs/screenshot-report.png" width="420" alt="O relatório: pontuação, contagens por severidade e achados com o artigo e a correção"> | **O relatório.** Uma pontuação de 0 a 100 e uma nota, os achados por severidade e, para cada um: onde está, a linha infratora, o artigo citado palavra por palavra com link e a correção. Este é o bot de exemplo: 20 achados, 9 críticos. |
| <img src="docs/screenshot-finding.png" width="420" alt="Um achado em detalhe"> | **Um achado, completo.** Severidade, o fluxo de onde veio, o texto exato da mensagem (árabe incluído), o texto da política, o link do artigo e uma correção escrita como passos que você pode executar. |
| <img src="docs/screenshot-wizard-ar.png" width="420" alt="O mesmo relatório em árabe, da direita para a esquerda"> | **Árabe, da direita para a esquerda.** Toda a interface, os achados e as correções em árabe; o artigo citado fica na redação oficial em inglês, porque é o texto ao qual você tem que responder. |
| <img src="docs/screenshot-cli.png" width="420" alt="A verificação pela linha de comando"> | **A linha de comando.** `wa-policy-check check bot.json`: contagens por severidade, a pontuação, a previsão de revisão de templates e depois cada achado com seu artigo. Sai com 1 quando há achado crítico, então o CI pode usar como portão. |
| <img src="docs/screenshot-traffic.png" width="420" alt="Escaneando um log de webhook"> | **Tráfego real.** Aponte para um log de webhook da Cloud API ou um log de envios e ele checa o que realmente saiu: mensagens depois de um opt-out, envios fora da janela de 24 horas, os próprios códigos de erro da Meta. |
| <img src="docs/screenshot-pdf.png" width="420" alt="O relatório em PDF"> | **O PDF.** `--pdf report.pdf` escreve um relatório de nove páginas com a fonte embutida, então abre igual em qualquer lugar e continua pesquisável. O árabe é ligado e composto da direita para a esquerda. |
| <img src="docs/screenshot-appeal.png" width="420" alt="O painel da carta de recurso"> | **A carta de recurso.** Para um número já restrito: seus achados viram a carta, com o artigo citado em cada item e os caminhos de recurso da Meta linkados. |

## O que tem dentro

| | O quê | Detalhe |
| --- | --- | --- |
| 📜 | **Executa 54 regras** | 43 sobre o texto e a descrição, 11 sobre logs de tráfego real. Cada regra nomeia o artigo que aplica, cita e dá uma correção. |
| 🧾 | **O artigo, citado** | Cada achado carrega o texto da política palavra por palavra e um link para a seção, da política de WhatsApp Business Messaging atualizada em 23 de setembro de 2026, das Messaging Guidelines ou dos documentos de revisão de templates da Meta. |
| 🧮 | **Uma pontuação e uma previsão** | O bot recebe 0-100 e uma nota; cada template recebe passa / aviso / falha, uma pontuação e a categoria em que o classificador da Meta provavelmente vai arquivá-la. |
| 🔁 | **`wapc fix`** | Reescreve o que é seguro reescrever (variáveis, categorias, linhas de parada, fluxos de opt-out e de passagem para humano, disparos em texto livre virados rascunho de template) e lista o que só você pode corrigir. Nunca inventa um registro de opt-in nem uma política de privacidade. |
| 📥 | **Lê o que você já tem** | Uma descrição do bot em JSON, os templates da Meta como vêm do WhatsApp Manager ou de `GET /<WABA_ID>/message_templates`, um log de webhook da Cloud API, um log de uma linha por envio, ou texto puro. |
| 🌍 | **Sete idiomas** | Inglês, árabe, francês, espanhol, português, alemão e turco: as regras de texto procuram seus termos nos sete, e o relatório, o PDF e a interface web são traduzidos. `en`, `ar`, `fr`, `es`, `pt`, `de`, `tr`. |
| ✉️ | **A carta de recurso** | Construída com seus próprios achados, com o artigo citado em cada item e os caminhos de recurso da Meta linkados. |
| 🎯 | **`wapc bench`: uma precisão que você pode conferir** | Roda a previsão na sua própria exportação de `GET /<WABA_ID>/message_templates` com a decisão da Meta escondida e mostra quantas rejeições da Meta ela previu, os alarmes falsos e o acerto de categoria, por motivo de rejeição. [docs/BENCHMARK.md](docs/BENCHMARK.md) |
| 🩺 | **`wapc health`: alertas da conta** | Lê os webhooks que a Meta já envia (restrições, alertas, status, qualidade e categoria de modelos, limite de mensagens) e lista o que está aberto agora. Com código de saída para cron. |
| 📝 | **`wapc quiz`: sem especificação** | 15 perguntas simples, nos sete idiomas da ferramenta, na CLI ou em `/quiz`. As respostas viram uma especificação e todas as regras são aplicadas. |
| 🧾 | **Planilhas de modelos** | Um CSV (vírgula, ponto e vírgula ou tab) com colunas `name`, `category`, `body` e opcionais `header`, `footer`, `buttons`, `examples` é lido como um conjunto de modelos. |
| ⚖️ | **Lei local de consentimento** | Para marketing na UE, no EEE e no Reino Unido, no Brasil ou na Índia, um opt-in sem registro é apontado com o texto da lei: GDPR art. 7(1), LGPD art. 8º §2º, DPDP seção 6(10). |
| 🔀 | **`wapc diff`** | Achados corrigidos, novos e ainda abertos entre duas versões, para um pull request; a Action mostra com `base-ref`. Cada modelo que seria rejeitado indica o código de rejeição mais provável da Meta. |
| ✍️ | **O editor de modelos** | `/editor` na interface web: escreva um modelo e veja-o num celular enquanto digita. Abaixo: a previsão, a categoria provável, o código de rejeição provável, cada achado com a correção, uma versão mais segura e o JSON exato para o `POST /<WABA_ID>/message_templates` da Meta. |
| 🇮🇳 | **Texto em hindi** | As regras de texto também leem hindi: ofertas, golpes, ameaças, pedidos de cartão ou Aadhaar, linhas de saída. Os relatórios continuam nos sete idiomas. |
| 🎠 | **Modelos de carrossel e de oferta por tempo limitado** | Carrosséis de cartões (2 a 10, as mesmas partes, corpo de 160 caracteres, botões de 25) e ofertas limitadas (linha de 16 caracteres, corpo de 600, sem rodapé) são lidos e verificados. |
| 📡 | **Seu próprio receptor de webhooks** | `wapc serve --webhook-log hooks.jsonl` responde à verificação da Meta, confere `X-Hub-Signature-256` com o segredo do seu app, guarda o log no seu disco e mostra a saúde da conta em `/dashboard`. |
| 🔕 | **A lista de supressão** | `wapc optouts hooks.jsonl -o suppress.csv` lista cada número que pediu para parar: uma resposta STOP, a chave de marketing do WhatsApp (`user_preferences`) e o erro 131050 da Meta. Um START ou `resume` depois o retira. O painel oferece o mesmo CSV. |
| 🔔 | **Alertas e métricas** | Com `WAPC_ALERT_URL`, o receptor avisa no Slack ou Discord sobre restrição, banimento ou modelo pausado assim que a Meta envia, sem dados de clientes. `/metrics` dá contadores Prometheus. |
| 📈 | **Um modelo de qualidade** | A partir de um log de tráfego: para onde a conta está indo, a qualidade, o limite e os fatores — rotulado em toda parte como modelo, não como veredito da Meta. |
| 🖥️ | **Quatro saídas** | Texto para o terminal, JSON, Markdown para comentário de PR, SARIF para o code scanning do GitHub, mais um relatório HTML independente e um PDF. |
| 🧪 | **390 testes** | Regras, motor, PDF, tráfego, traduções, a interface web e um teste que falha quando o README e o código discordam do número de regras. |

O catálogo de regras, gerado a partir das regras e com um teste que falha quando uma seção perde a sua: [docs/rule-catalogue.md](docs/rule-catalogue.md).

## Números medidos

Cada número abaixo foi medido nesta árvore, na máquina indicada sob a tabela.

| O quê | Número | Como foi medido |
| --- | --- | --- |
| Suíte de testes | **390 testes, 10,0 s** | a própria medição do `python3 -m unittest discover -s tests` |
| Verificar o bot de exemplo | **73 ms** (mediana de 5) | `python3 -m wapc check samples/nile-home-bot.json`, tempo de relógio, interpretador frio |
| Escanear um log de webhook | **55 ms** (mediana de 5) | `python3 -m wapc scan samples/webhook-log.jsonl` |
| Relatório PDF | **105 ms**, 117.090 bytes | `--pdf`, tempo de relógio; nove páginas com o subconjunto de fonte embutido |
| Regras | **54** — 43 regras de texto e 11 de tráfego | contadas pela suíte a partir de `wapc/rules.py` e `wapc/traffic_rules.py` |
| Idiomas | **7** | `wapc/i18n.py`; a carta de recurso fala os mesmos sete |
| Código | **9.625 linhas** de Python em `wapc/`, 2.432 de testes | `wc -l` sobre cada um |
| Dependências de execução | **0** | a lista `dependencies` do `pyproject.toml` está vazia; não há etapa de `pip install` |

Máquina: quatro vCPUs Intel Xeon a 2,30 GHz, 15 GB de RAM, Linux 6.18, Python 3.10.20.

## Como funciona

O diagrama abaixo é gerado a partir da árvore de módulos por `docs/gen_architecture.py`: os nós são os arquivos deste repositório e as setas são as importações que existem de verdade entre eles. O mesmo grafo, com o número de linhas por módulo, está em [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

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

## Arquitetura

Um pacote, só a biblioteca padrão, nenhum serviço para rodar.

```
wapc/
├── cli.py          check, scan, fix, serve, appeal, bench, health, quiz, diff, optouts, rules
├── model.py        uma forma para a descrição do bot, os templates da Meta, logs e texto
├── engine.py       executa as regras e monta o resultado
├── rules.py        43 regras de texto e descrição, cada uma com seu artigo e sua correção
├── traffic_rules.py 11 regras sobre logs de envio e de webhook
├── policy.py       o texto do artigo e seus links, num só lugar
├── fixer.py        o que pode ser reescrito com segurança e o que não pode
├── risk.py         a pontuação, a nota e o modelo de qualidade
├── report.py       texto, JSON, Markdown, SARIF e HTML
├── pdf.py          o escritor de PDF, com subconjunto de fonte, ligaduras e RTL
├── appeal.py       a carta, em sete idiomas
├── bench.py        a previsão medida contra as decisões da Meta
├── health.py       alertas de conta e de modelos a partir dos webhooks da Meta
├── quiz.py         o questionário, convertido em especificação
├── diff.py         o que mudou entre duas execuções
├── editor.py       o editor de modelos e a prévia no celular
├── receiver.py     seu receptor de webhooks e o painel
├── optouts.py      a lista de supressão
├── i18n.py         os sete idiomas, um dicionário cada
├── server.py       a interface web local
└── catalogue.py    o catálogo de regras, gerado a partir das regras
```

Três regras sustentam o desenho:

1. **Todo achado aponta para um artigo.** Uma regra que não consegue citar o texto da política que aplica não é publicada; o teste do catálogo falha quando uma seção perde sua regra.
2. **Nada é enviado.** A ferramenta lê arquivos locais e escreve arquivos locais. A interface web faz o trabalho no navegador, e diz isso na página.
3. **A ferramenta diz o que não consegue ver.** Não tem acesso à sua conta, à sua nota de qualidade nem ao seu histórico de templates, e cada relatório diz isso em vez de insinuar um veredito que não pode dar.

## O que isto não é

- **Não é uma decisão da Meta.** Um passa aqui não é uma aprovação, e um achado aqui não é uma rejeição. Só a Meta aprova templates e só a Meta restringe números.
- **Não é aconselhamento jurídico.** É uma leitura cuidadosa da política publicada, com o artigo citado para você conferir.
- **Não escaneia sua conta.** Sem acesso à API, sem token, sem dados de conta. Lê os arquivos que você dá.
- **Não garante nada sobre a janela de 24 horas.** Sem tipos de envio num log, a janela não é calculada, e a saída diz isso em vez de adivinhar.
- **Não é um tradutor da política.** O artigo é citado na redação oficial em inglês em todos os idiomas; só as palavras da ferramenta são traduzidas.
- **Não substitui ler a política.** Cobre cada seção para a qual tem uma regra, e o catálogo mostra exatamente quais são.

## Roteiro

Nada abaixo é declarado pronto.

- [ ] Ler a lista de templates da Meta diretamente com um token que você fornece, só leitura, para a previsão usar seu histórico real de aprovações
- [ ] Um editor de regras: adicionar uma regra com seu artigo e seu teste sem tocar no motor
- [ ] Uma GitHub Action que comenta os achados no pull request que mudou o texto
- [ ] Mais dialetos árabes nas regras de texto, com o mesmo padrão de evidência

Um guia mais longo — início rápido, um exemplo trabalhado, as perguntas frequentes e a solução de problemas — está em [docs/GUIDE.md](docs/GUIDE.md).

## Contribuindo

```bash
python3 -m unittest discover -s tests -v   # 390 testes, cerca de 11 segundos
python3 scripts/gen_catalogue.py           # reescreve docs/rule-catalogue.md
```

Uma regra nova precisa do artigo que aplica, da citação, de uma correção e de um teste. Se mudar um número que este README declara, meça de novo no mesmo pull request; `tests/test_docs.py` avisa quando o README e o código discordam. As regras completas estão em [CONTRIBUTING.md](CONTRIBUTING.md).

## Comunidade

- **Issues:** <https://github.com/Saferico/whatsapp-policy-checker/issues> é o único canal. Não há Discord, nem sala de chat, nem lista de e-mail.
- **Segurança:** abra uma issue descrevendo o impacto sem um exploit funcional, e um canal privado será combinado.

## Licença

MIT. Veja [LICENSE](LICENSE).

---

Feito para nossa própria automação de WhatsApp na [Talkixa](https://talkixa.com). É uma ferramenta independente: a Talkixa não executa estas verificações por você.
