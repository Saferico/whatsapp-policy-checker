# wa-policy-check

[English](README.md) · [العربية](README.ar.md) · [中文](README.zh-CN.md) · **Español**

**Pega tu bot de WhatsApp. Obtén el artículo de la política que incumple, la reescritura y una copia corregida — sin conexión, sin cuenta y sin clave de API.**

[![version](https://img.shields.io/badge/version-1.0.0-2ea44f)](https://github.com/Saferico/whatsapp-policy-checker/releases/tag/v1.0.0)
![license](https://img.shields.io/badge/license-MIT-2ea44f)
![python](https://img.shields.io/badge/python-%E2%89%A53.10-3776ab)
![tests](https://img.shields.io/badge/tests-390%20passing-2ea44f)
![dependencies](https://img.shields.io/badge/runtime%20dependencies-0-2ea44f)
![rules](https://img.shields.io/badge/rules-54-2ea44f)

![La interfaz web local: se carga el bot de ejemplo, se comprueba y aparecen los resultados — una puntuación, nueve hallazgos críticos y el primer hallazgo con el texto de la política citado y la corrección](docs/hero.gif)

[▶ demo.mp4](docs/demo.mp4) · 22.2 s · 1180x760 · H.264 · no audio
[⚖ Comparación con las alternativas](docs/COMPARISON.md)

*Grabado de la interfaz web en funcionamiento, no de una maqueta: `python3 -m wapc serve`, cargar el ejemplo, comprobar, y los hallazgos.*

## Por qué existe esto

La política de WhatsApp Business Messaging de Meta es prosa. Una plantilla se rechaza, o un número se restringe, y la razón es un artículo que tienes que encontrar tú en un documento que no está escrito para quien escribió el bot.

Esta herramienta lee el bot que ya tienes — sus flujos, plantillas, registros de opt-in, o el log de webhook que produce — y pone el artículo junto a la línea que lo incumple, con la corrección escrita. Se ejecuta en tu máquina, sobre tus archivos. No puede ver tu cuenta, tu calificación de calidad ni tu historial de plantillas, y lo dice en cada página que escribe.

No es un veredicto de Meta ni asesoramiento legal. Es una lectura cuidadosa de la política publicada, antes de enviar.

## Instalación

Un comando, solo la biblioteca estándar de Python, nada que instalar:

```bash
git clone https://github.com/Saferico/whatsapp-policy-checker.git && cd whatsapp-policy-checker && python3 -m wapc check samples/nile-home-bot.json
```

Python 3.10 o superior. No hay `pip install`, ni dependencia que descargar, ni paso de compilación: el comprobador, el escritor de PDF, el subconjunto de fuentes y la interfaz web son biblioteca estándar. ¿Prefieres un paquete? `pip install .` te da el comando `wa-policy-check`, y `docker build -t wa-policy-check .` te da la imagen.

## Cómo se ve

| Captura | Qué muestra |
| --- | --- |
| <img src="docs/screenshot-wizard.png" width="420" alt="La interfaz web con el bot de ejemplo cargado"> | **La interfaz web.** Pega una descripción, sube un archivo o carga el ejemplo; nada sale del navegador. `python3 -m wapc serve`, o añade `?demo=1` para verla funcionar de inmediato. |
| <img src="docs/screenshot-report.png" width="420" alt="El informe: puntuación, recuentos por severidad y hallazgos con el artículo y la corrección"> | **El informe.** Una puntuación de 0 a 100 y una calificación, los hallazgos por severidad y, para cada uno: dónde está, la línea infractora, el artículo citado palabra por palabra con su enlace y la corrección. Este es el bot de ejemplo: 20 hallazgos, 9 críticos. |
| <img src="docs/screenshot-finding.png" width="420" alt="Un hallazgo en detalle"> | **Un hallazgo, completo.** Severidad, el flujo del que viene, el texto exacto del mensaje (árabe incluido), el texto de la política, el enlace al artículo y una corrección escrita como pasos que puedes ejecutar. |
| <img src="docs/screenshot-wizard-ar.png" width="420" alt="El mismo informe en árabe, de derecha a izquierda"> | **Árabe, de derecha a izquierda.** Toda la interfaz, los hallazgos y las correcciones en árabe; el artículo citado se queda en su redacción oficial en inglés, porque es el texto al que tienes que responder. |
| <img src="docs/screenshot-cli.png" width="420" alt="La comprobación por línea de comandos"> | **La línea de comandos.** `wa-policy-check check bot.json`: recuentos por severidad, la puntuación, la previsión de revisión de plantillas y después cada hallazgo con su artículo. Sale con 1 cuando hay un hallazgo crítico, así que CI puede usarlo como puerta. |
| <img src="docs/screenshot-traffic.png" width="420" alt="Escaneando un log de webhook"> | **Tráfico real.** Apúntalo a un log de webhook de la Cloud API o a un log de envíos y comprueba lo que realmente salió: mensajes después de una baja, envíos fuera de la ventana de 24 horas, los propios códigos de error de Meta. |
| <img src="docs/screenshot-pdf.png" width="420" alt="El informe en PDF"> | **El PDF.** `--pdf report.pdf` escribe un informe de nueve páginas con la fuente incrustada, así que se abre igual en cualquier sitio y sigue siendo buscable. El árabe se liga y se compone de derecha a izquierda. |
| <img src="docs/screenshot-appeal.png" width="420" alt="El panel de la carta de apelación"> | **La carta de apelación.** Para un número ya restringido: tus hallazgos se convierten en la carta, con el artículo citado en cada punto y los enlaces a las vías de apelación de Meta. |

## Qué contiene

| | Qué | Detalle |
| --- | --- | --- |
| 📜 | **Ejecuta 54 reglas** | 43 sobre el texto y la descripción, 11 sobre logs de tráfico real. Cada regla nombra el artículo que aplica, lo cita y da una corrección. |
| 🧾 | **El artículo, citado** | Cada hallazgo lleva el texto de la política palabra por palabra y un enlace a la sección, de la política de WhatsApp Business Messaging actualizada el 23 de septiembre de 2026, las Messaging Guidelines o los documentos de revisión de plantillas de Meta. |
| 🧮 | **Una puntuación y una previsión** | El bot recibe 0-100 y una calificación; cada plantilla recibe pasa / aviso / falla, una puntuación y la categoría en la que el clasificador de Meta probablemente la archive. |
| 🔁 | **`wapc fix`** | Reescribe lo que se puede reescribir con seguridad (variables, categorías, líneas de baja, flujos de opt-out y de paso a humano, difusiones libres convertidas en borradores de plantilla) y enumera lo que solo tú puedes corregir. Nunca inventa un registro de opt-in ni una política de privacidad. |
| 📥 | **Lee lo que ya tienes** | Una descripción del bot en JSON, las plantillas de Meta tal como llegan de WhatsApp Manager o de `GET /<WABA_ID>/message_templates`, un log de webhook de la Cloud API, un log de una línea por envío, o texto plano. |
| 🌍 | **Siete idiomas** | Inglés, árabe, francés, español, portugués, alemán y turco: las reglas de texto buscan sus términos en los siete, y el informe, el PDF y la interfaz web están traducidos. `en`, `ar`, `fr`, `es`, `pt`, `de`, `tr`. |
| ✉️ | **La carta de apelación** | Construida con tus propios hallazgos, con el artículo citado en cada punto y las vías de apelación de Meta enlazadas. |
| 🎯 | **`wapc bench`: una precisión que puedes comprobar** | Ejecuta la previsión sobre tu propia exportación de `GET /<WABA_ID>/message_templates` con la decisión de Meta oculta, e imprime cuántos rechazos de Meta anticipó, las falsas alarmas y el acierto de categoría, por motivo de rechazo. [docs/BENCHMARK.md](docs/BENCHMARK.md) |
| 🩺 | **`wapc health`: alertas de la cuenta** | Lee los webhooks que Meta ya te envía (restricciones, alertas, estado, calidad y categoría de plantillas, límite de mensajes) y lista lo que está abierto ahora. Con código de salida para cron. |
| 📝 | **`wapc quiz`: sin especificación** | 15 preguntas sencillas, en los siete idiomas de la herramienta, en la CLI o en `/quiz`. Las respuestas se convierten en una especificación y se aplican todas las reglas. |
| 🧾 | **Hojas de plantillas** | Un CSV (coma, punto y coma o tabulador) con columnas `name`, `category`, `body` y opcionales `header`, `footer`, `buttons`, `examples` se lee como un conjunto de plantillas. |
| ⚖️ | **Ley local de consentimiento** | Para marketing en la UE, el EEE y el Reino Unido, Brasil o India, un opt-in sin registro se señala con el texto de la ley: RGPD art. 7(1), LGPD art. 8 §2, DPDP sección 6(10). |
| 🔀 | **`wapc diff`** | Hallazgos corregidos, nuevos y abiertos entre dos versiones, para un pull request; la Action lo muestra con `base-ref`. Cada plantilla que fallaría indica el código de rechazo más probable de Meta. |
| ✍️ | **El editor de plantillas** | `/editor` en la interfaz web: escribe una plantilla y mírala en un teléfono mientras escribes. Debajo: la previsión, la categoría probable, el código de rechazo probable, cada hallazgo con su corrección, una versión más segura y el JSON exacto para `POST /<WABA_ID>/message_templates` de Meta. |
| 🇮🇳 | **Texto en hindi** | Las reglas de texto también leen hindi: ofertas, estafas, amenazas, pedidos de tarjeta o Aadhaar, líneas de baja. Los informes siguen en los siete idiomas. |
| 🎠 | **Plantillas de carrusel y de oferta por tiempo limitado** | Se leen y revisan los carruseles de tarjetas (de 2 a 10, las mismas partes, cuerpo de 160 caracteres, botones de 25) y las ofertas limitadas (línea de 16 caracteres, cuerpo de 600, sin pie). |
| 📡 | **Tu propio receptor de webhooks** | `wapc serve --webhook-log hooks.jsonl` responde la verificación de Meta, comprueba `X-Hub-Signature-256` con el secreto de tu app, guarda el log en tu disco y muestra la salud de la cuenta en `/dashboard`. |
| 🔕 | **La lista de exclusión** | `wapc optouts hooks.jsonl -o suppress.csv` lista cada número que pidió parar: una respuesta STOP, el interruptor de marketing de WhatsApp (`user_preferences`) y el error 131050 de Meta. Un START o `resume` posterior lo saca. El panel ofrece el mismo CSV. |
| 🔔 | **Alertas y métricas** | Con `WAPC_ALERT_URL`, el receptor avisa en Slack o Discord de una restricción, un bloqueo o una plantilla pausada en cuanto Meta lo envía, sin datos de clientes. `/metrics` da contadores Prometheus. |
| 📈 | **Un modelo de calidad** | Desde un log de tráfico: hacia dónde va la cuenta, la calidad, el límite y los factores — etiquetado en todas partes como modelo, no como veredicto de Meta. |
| 🖥️ | **Cuatro salidas** | Texto para la terminal, JSON, Markdown para un comentario de PR, SARIF para el escaneo de código de GitHub, más un informe HTML independiente y un PDF. |
| 🧪 | **390 pruebas** | Reglas, motor, PDF, tráfico, traducciones, la interfaz web y una prueba que falla cuando el README y el código no coinciden en el número de reglas. |

El catálogo de reglas, generado desde las reglas y con una prueba que falla cuando una sección pierde la suya: [docs/rule-catalogue.md](docs/rule-catalogue.md).

## Cifras medidas

Cada cifra de abajo se midió sobre este árbol, en la máquina indicada bajo la tabla.

| Qué | Cifra | Cómo se midió |
| --- | --- | --- |
| Suite de pruebas | **390 pruebas, 10,0 s** | el propio tiempo de `python3 -m unittest discover -s tests` |
| Comprobar el bot de ejemplo | **73 ms** (mediana de 5) | `python3 -m wapc check samples/nile-home-bot.json`, tiempo de reloj, intérprete en frío |
| Escanear un log de webhook | **55 ms** (mediana de 5) | `python3 -m wapc scan samples/webhook-log.jsonl` |
| Informe PDF | **105 ms**, 117.090 bytes | `--pdf`, tiempo de reloj; nueve páginas con el subconjunto de fuente incrustado |
| Reglas | **54** — 43 reglas de texto y 11 de tráfico | contadas por la suite desde `wapc/rules.py` y `wapc/traffic_rules.py` |
| Idiomas | **7** | `wapc/i18n.py`; la carta de apelación habla los mismos siete |
| Código | **9.625 líneas** de Python en `wapc/`, 2.432 de pruebas | `wc -l` sobre cada uno |
| Dependencias de ejecución | **0** | la lista `dependencies` de `pyproject.toml` está vacía; no hay paso de `pip install` |

Máquina: cuatro vCPU Intel Xeon a 2,30 GHz, 15 GB de RAM, Linux 6.18, Python 3.10.20.

## Cómo funciona

El diagrama de abajo se genera desde el árbol de módulos con `docs/gen_architecture.py`: los nodos son los archivos de este repositorio y las flechas son las importaciones que existen de verdad entre ellos. El mismo grafo, con el número de líneas por módulo, está en [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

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

## Arquitectura

Un paquete, solo la biblioteca estándar, ningún servicio que ejecutar.

```
wapc/
├── cli.py          check, scan, fix, serve, appeal, bench, health, quiz, diff, optouts, rules
├── model.py        una forma para la descripción del bot, las plantillas de Meta, logs y texto
├── engine.py       ejecuta las reglas y construye el resultado
├── rules.py        43 reglas de texto y descripción, cada una con su artículo y su corrección
├── traffic_rules.py 11 reglas sobre logs de envío y de webhook
├── policy.py       el texto del artículo y sus enlaces, en un solo lugar
├── fixer.py        qué se puede reescribir con seguridad y qué no
├── risk.py         la puntuación, la calificación y el modelo de calidad
├── report.py       texto, JSON, Markdown, SARIF y HTML
├── pdf.py          el escritor de PDF, con subconjunto de fuente, ligaduras y RTL
├── appeal.py       la carta, en siete idiomas
├── bench.py        la previsión medida contra las decisiones de Meta
├── health.py       alertas de cuenta y plantillas desde los webhooks de Meta
├── quiz.py         el cuestionario, convertido en especificación
├── diff.py         qué cambió entre dos ejecuciones
├── editor.py       el editor de plantillas y su vista de teléfono
├── receiver.py     tu receptor de webhooks y su panel
├── optouts.py      la lista de exclusión
├── i18n.py         los siete idiomas, un diccionario cada uno
├── server.py       la interfaz web local
└── catalogue.py    el catálogo de reglas, generado desde las reglas
```

Tres reglas sostienen el diseño:

1. **Cada hallazgo apunta a un artículo.** Una regla que no puede citar el texto de la política que aplica no se publica; la prueba del catálogo falla cuando una sección pierde su regla.
2. **No se sube nada.** La herramienta lee archivos locales y escribe archivos locales. La interfaz web hace el trabajo en el navegador, y lo dice en la página.
3. **La herramienta dice lo que no puede ver.** No tiene acceso a tu cuenta, tu calificación de calidad ni tu historial de plantillas, y cada informe lo dice en lugar de insinuar un veredicto que no puede dar.

## Lo que esto no es

- **No es una decisión de Meta.** Un aprobado aquí no es una aprobación, y un hallazgo aquí no es un rechazo. Solo Meta aprueba plantillas y solo Meta restringe números.
- **No es asesoramiento legal.** Es una lectura cuidadosa de la política publicada, con el artículo citado para que lo compruebes tú.
- **No escanea tu cuenta.** Sin acceso a la API, sin token, sin datos de cuenta. Lee los archivos que le das.
- **No garantiza nada sobre la ventana de 24 horas.** Sin tipos de envío en el log, la ventana no se calcula, y la salida lo dice en lugar de adivinar.
- **No es un traductor de la política.** El artículo se cita en su redacción oficial en inglés en todos los idiomas; solo se traducen las palabras de la herramienta.
- **No sustituye a leer la política.** Cubre cada sección para la que tiene una regla, y el catálogo muestra exactamente cuáles son.

## Hoja de ruta

Nada de lo de abajo se declara hecho.

- [ ] Leer la lista de plantillas de Meta directamente con un token que tú aportes, solo lectura, para que la previsión use tu historial real de aprobaciones
- [ ] Un editor de reglas: añadir una regla con su artículo y su prueba sin tocar el motor
- [ ] Una GitHub Action que comente los hallazgos en el pull request que cambió el texto
- [ ] Más dialectos árabes en las reglas de texto, con el mismo estándar de evidencia

Una guía más larga — inicio rápido, un ejemplo trabajado, las preguntas frecuentes y la resolución de problemas — está en [docs/GUIDE.md](docs/GUIDE.md).

## Contribuir

```bash
python3 -m unittest discover -s tests -v   # 390 pruebas, unos 11 segundos
python3 scripts/gen_catalogue.py           # reescribe docs/rule-catalogue.md
```

Una regla nueva necesita el artículo que aplica, la cita, una corrección y una prueba. Si cambias una cifra que este README declara, vuelve a medirla en el mismo pull request; `tests/test_docs.py` te dirá cuando el README y el código no coincidan. Las reglas completas están en [CONTRIBUTING.md](CONTRIBUTING.md).

## Comunidad

- **Issues:** <https://github.com/Saferico/whatsapp-policy-checker/issues> es el único canal. No hay Discord, ni sala de chat, ni lista de correo.
- **Seguridad:** abre un issue que describa el impacto sin un exploit funcional, y se acordará un canal privado.

## Licencia

MIT. Ver [LICENSE](LICENSE).

---

Hecho para nuestra propia automatización de WhatsApp en [Talkixa](https://talkixa.com). Es una herramienta independiente: Talkixa no ejecuta estas comprobaciones por ti.
