# wa-policy-check

[English](README.md) · **العربية** · [中文](README.zh-CN.md) · [Español](README.es.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Português (BR)](README.pt-BR.md)

**ألصق بوت واتساب الخاص بك. احصل على بند السياسة الذي يخالفه، والصياغة البديلة، ونسخة مُصلَحة — بلا اتصال، وبلا حساب وبلا مفتاح API.**

[![version](https://img.shields.io/badge/version-1.0.0-2ea44f)](https://github.com/Saferico/whatsapp-policy-checker/releases/tag/v1.0.0)
![license](https://img.shields.io/badge/license-MIT-2ea44f)
![python](https://img.shields.io/badge/python-%E2%89%A53.10-3776ab)
![tests](https://img.shields.io/badge/tests-390%20passing-2ea44f)
![dependencies](https://img.shields.io/badge/runtime%20dependencies-0-2ea44f)
![rules](https://img.shields.io/badge/rules-54-2ea44f)

![واجهة الويب المحلية: يُحمَّل البوت النموذجي ويُفحص، فتظهر النتائج — درجة، وتسع ملاحظات حرجة، وأول ملاحظة مع نص السياسة المقتبس والإصلاح](docs/hero.gif)

[▶ demo.mp4](docs/demo.mp4) · 22.2 s · 1180x760 · H.264 · no audio
[⚖ المقارنة مع البدائل](docs/COMPARISON.md)

*مسجَّل من واجهة الويب وهي تعمل، لا محاكاة: `python3 -m wapc serve`، ثم تحميل النموذج، ثم الفحص، ثم النتائج.*

## لماذا يوجد هذا

سياسة WhatsApp Business Messaging من Meta نصٌّ طويل. يُرفض قالب، أو يُقيَّد رقم، والسبب بند واحد عليك أن تجده بنفسك في مستند لم يُكتب لمن كتب البوت.

هذه الأداة تقرأ البوت الذي لديك بالفعل — تدفقاته وقالبه وسجلات الموافقة، أو سجل الـwebhook الذي ينتجه — وتضع البند بجانب السطر الذي يخالفه، ومعه الإصلاح مكتوبًا. تعمل على جهازك، على ملفاتك. لا ترى حسابك ولا تقييم جودتك ولا سجل قوالبك، وتقول ذلك في كل صفحة تكتبها.

إنها ليست حكم Meta وليست استشارة قانونية. إنها قراءة دقيقة للسياسة المنشورة، قبل أن ترسل.

## التركيب

أمر واحد، بمكتبة بايثون القياسية فقط، بلا أي تثبيت:

```bash
git clone https://github.com/Saferico/whatsapp-policy-checker.git && cd whatsapp-policy-checker && python3 -m wapc check samples/nile-home-bot.json
```

بايثون 3.10 أو أحدث. لا `pip install` ولا اعتماد يُنزَّل ولا خطوة بناء: الفاحص، وكاتب PDF، ومجموعة الخطوط الفرعية، وواجهة الويب — كلها من المكتبة القياسية. تفضّل حزمة؟ `pip install .` يمنحك الأمر `wa-policy-check`، و`docker build -t wa-policy-check .` يمنحك الصورة.

## كيف يبدو

| لقطة | ما تُظهره |
| --- | --- |
| <img src="docs/screenshot-wizard.png" width="420" alt="واجهة الويب مع تحميل البوت النموذجي"> | **واجهة الويب.** ألصق وصفًا، ارفع ملفًا أو حمّل النموذج؛ ولا شيء يخرج من المتصفح. `python3 -m wapc serve`، أو أضف `?demo=1` لتراها تعمل فورًا. |
| <img src="docs/screenshot-report.png" width="420" alt="التقرير: الدرجة وأعداد الخطورة والملاحظات مع البند والإصلاح"> | **التقرير.** درجة من 100 وتقدير، والملاحظات بحسب الخطورة، ولكل واحدة: موضعها، والسطر المخالف، والبند مقتبسًا كلمة بكلمة مع رابط، والإصلاح. هذا البوت النموذجي: 20 ملاحظة، تسع منها حرجة. |
| <img src="docs/screenshot-finding.png" width="420" alt="ملاحظة واحدة بالتفصيل"> | **ملاحظة واحدة كاملة.** الخطورة، والتدفق الذي جاءت منه، ونص الرسالة نفسه (بالعربية أيضًا)، ونص السياسة، ورابط البند، وإصلاح مكتوب كخطوات تنفّذها. |
| <img src="docs/screenshot-wizard-ar.png" width="420" alt="التقرير نفسه بالعربية من اليمين إلى اليسار"> | **بالعربية، من اليمين إلى اليسار.** الواجهة والملاحظات والإصلاحات بالعربية؛ والنص المقتبس يبقى بصياغته الإنجليزية الرسمية، لأنه النص الذي تُسأل عنه. |
| <img src="docs/screenshot-cli.png" width="420" alt="الفحص من سطر الأوامر"> | **سطر الأوامر.** `wa-policy-check check bot.json`: أعداد الخطورة، والدرجة، وتوقع مراجعة القوالب، ثم كل ملاحظة مع بندها. يخرج بالرمز 1 عند وجود ملاحظة حرجة، فتُبوِّب عليه CI. |
| <img src="docs/screenshot-traffic.png" width="420" alt="فحص سجل webhook"> | **حركة حقيقية.** وجّهها إلى سجل webhook من Cloud API أو سجل إرسال، وتفحص ما خرج فعلًا: رسائل بعد إلغاء الاشتراك، وإرسال خارج نافذة الـ24 ساعة، وأكواد أخطاء Meta نفسها. |
| <img src="docs/screenshot-pdf.png" width="420" alt="تقرير PDF"> | **PDF.** `--pdf report.pdf` يكتب تقريرًا من تسع صفحات بخط مضمَّن، فيُفتح كما هو في كل مكان ويبقى قابلًا للبحث. والعربية تُشكَّل وتُنسَّق من اليمين إلى اليسار. |
| <img src="docs/screenshot-appeal.png" width="420" alt="لوحة خطاب الاعتراض"> | **خطاب الاعتراض.** لرقم مُقيَّد بالفعل: ملاحظاتك تصبح الخطاب، مع اقتباس البند لكل بند من بنوده وروابط مسارات الاعتراض الرسمية لدى Meta. |

## ما يحتويه

| | ما | التفصيل |
| --- | --- | --- |
| 📜 | **يشغّل 54 قاعدة** | 43 على النص والوصف، و11 على سجلات الحركة. كل قاعدة تسمّي البند الذي تفرضه، وتقتبسه، وتعطي إصلاحًا. |
| 🧾 | **البند مقتبسًا** | كل ملاحظة تحمل نص السياسة كلمة بكلمة ورابطًا إلى البند، من سياسة WhatsApp Business Messaging المحدَّثة في 23 سبتمبر 2026، أو إرشادات المراسلة، أو مستندات مراجعة القوالب. |
| 🧮 | **درجة وتوقع** | البوت يأخذ درجة من 100 وتقديرًا؛ وكل قالب يأخذ نجاح / تحذير / فشل، ودرجة، والتصنيف الذي سيسجّله مصنّف Meta على الأرجح. |
| 🔁 | **`wapc fix`** | يعيد كتابة ما يمكن إعادة كتابته بأمان (المتغيّرات، والتصنيفات، وأسطر الإيقاف، وتدفقات إلغاء الاشتراك والتحويل لإنسان، والبث الحر الذي يصبح مسودة قالب) ويسرد ما لا يستطيع أحد غيرك إصلاحه. لا يخترع سجل موافقة ولا سياسة خصوصية. |
| 📥 | **يقرأ ما لديك** | وصف بوت بصيغة JSON، أو قالب Meta كما يصل من WhatsApp Manager أو `GET /<WABA_ID>/message_templates`، أو سجل webhook من Cloud API، أو سجل سطر لكل إرسال، أو نص عادي. |
| 🌍 | **سبع لغات** | الإنجليزية والعربية والفرنسية والإسبانية والبرتغالية والألمانية والتركية: قواعد النص تبحث عن مصطلحاتها في السبع، والتقرير والـPDF وواجهة الويب مترجمة. `en`، `ar`، `fr`، `es`، `pt`، `de`، `tr`. |
| ✉️ | **خطاب الاعتراض** | يُبنى من ملاحظاتك، مع اقتباس البند لكل بند وروابط مسارات الاعتراض. |
| 🎯 | **`wapc bench`: دقة يمكنك التحقق منها** | يشغّل توقع القوالب على تصديرك من `GET /<WABA_ID>/message_templates` مع إخفاء قرار Meta، ثم يطبع كم رفضًا من رفضات Meta توقعه، والإنذارات الخاطئة، ودقة الفئة، لكل سبب رفض. قوالبك، ورقمك، وتعيد تشغيله متى شئت. [docs/BENCHMARK.md](docs/BENCHMARK.md) |
| 🩺 | **`wapc health`: تنبيهات الحساب** | يقرأ الـwebhooks التي ترسلها Meta لك أصلًا (تقييد الحساب، التنبيهات، حالة القوالب وجودتها وتغيير فئتها، حد الرسائل) ويعرض المفتوح الآن: تقييد ومتى ينتهي، حظر، قالب موقوف أو أحمر، نقل فئة قادم. برمز خروج يناسب المهام المجدولة. |
| 📝 | **`wapc quiz`: بدون ملف بوت** | 15 سؤالًا بسيطًا بلغات الأداة السبع، من سطر الأوامر أو من `/quiz` في واجهة الويب. تتحول الإجابات إلى وصف للبوت ويُفحص بكل القواعد، فتقتبس النتيجة البند مثل أي تقرير. |
| 🧾 | **جداول القوالب** | ملف CSV (بفاصلة أو فاصلة منقوطة أو Tab) فيه أعمدة `name` و`category` و`body` واختياريًا `header` و`footer` و`buttons` و`examples` يُقرأ كمجموعة قوالب: المكتبة كلها في تشغيل واحد، من الجدول الذي يحتفظ به الفريق أصلًا. |
| ⚖️ | **قوانين الموافقة المحلية** | للتسويق في الاتحاد الأوروبي والمملكة المتحدة والبرازيل والهند، يُشار إلى الموافقة التي لا سجل لها بنص القانون نفسه: المادة 7(1) من GDPR، والمادة 8 §2 من LGPD، والقسم 6(10) من قانون DPDP. |
| 🔀 | **`wapc diff`** | الملاحظات التي أُصلحت والجديدة والتي ما زالت مفتوحة بين نسختين من الوصف أو الجدول أو السجل، لطلب الدمج، ويعرضها الـAction في ملخص المهمة مع `base-ref`. ويذكر كل قالب يُتوقَّع رفضه رمز الرفض الذي يُرجَّح أن تعطيه Meta. |
| ✍️ | **محرر القوالب** | `/editor` في واجهة الويب: اكتب القالب وشاهده على شاشة هاتف أثناء الكتابة، بتنسيق واتساب والقيم التجريبية. وتحت الهاتف: التوقع، والفئة التي يُرجَّح أن تصنّفه Meta فيها، ورمز الرفض المرجَّح، وكل ملاحظة مع إصلاحها، ونسخة أكثر أمانًا، وJSON الجاهز لطلب Meta `POST /<WABA_ID>/message_templates`. |
| 🇮🇳 | **النص بالهندية** | تقرأ قواعد النص الهندية أيضًا: العروض والاحتيال والتهديد وطلب أرقام البطاقات وبطاقة آدهار وسطر الإيقاف. وتبقى التقارير باللغات السبع. |
| 🎠 | **قوالب الكاروسيل والعروض لفترة محدودة** | تُقرأ وتُفحص كاروسيلات البطاقات (من 2 إلى 10 بطاقات، بنفس الأجزاء، ونص بطاقة حتى 160 حرفًا، وأزرار حتى 25 حرفًا) وقوالب العروض المحدودة (سطر عرض حتى 16 حرفًا، ونص حتى 600، وبلا تذييل)، ويدخل نص البطاقات والعرض في كل قواعد النص. |
| 📡 | **مستقبِل webhooks خاص بك** | `wapc serve --webhook-log hooks.jsonl` يجيب على تحقق الاشتراك من Meta، ويتحقق من توقيع `X-Hub-Signature-256` لكل رسالة بسر تطبيقك، ويحفظ السجل على جهازك، ويعرض صحة الحساب وقواعد الحركة في `/dashboard`. تُقرأ الأسرار من متغيرات البيئة فقط. |
| 🔕 | **قائمة الإيقاف** | `wapc optouts hooks.jsonl -o suppress.csv` يطلع كل رقم طلب الإيقاف: رد STOP بأي لغة من الثماني، وإيقاف التسويق من إعدادات واتساب نفسه (webhook `user_preferences`)، وخطأ Meta رقم 131050. لو الرقم رجع بـSTART أو `resume` يتشال من القائمة. ونفس ملف الـCSV موجود للتحميل في اللوحة. |
| 🔔 | **تنبيهات ومقاييس** | لو ضبطت `WAPC_ALERT_URL`، المستقبِل يبعت لـSlack أو Discord أول ما Meta تقيّد الحساب أو توقف قالب أو تقلّل الحد. التنبيه بيذكر القالب وما بيذكرش أي عميل. و`/metrics` بيدي أرقام Prometheus لـGrafana. |
| 📈 | **نموذج جودة** | من سجل حركة: إلى أين يتجه الحساب، والجودة، والحد، والأسباب — موسومًا في كل مكان كنموذج، لا كحكم من Meta. |
| 🖥️ | **أربعة مخرجات** | نص للطرفية، وJSON، وMarkdown لتعليق PR، وSARIF لفحص كود GitHub، مع تقرير HTML مستقل وPDF. |
| 🧪 | **390 اختبارًا** | القواعد والمحرك والـPDF والحركة والترجمة وواجهة الويب، واختبار يفشل عندما يختلف الـREADME والكود في عدد القواعد. |

كتالوج القواعد، مولَّد من القواعد مع اختبار يفشل عندما يفقد بندٌ قاعدته: [docs/rule-catalogue.md](docs/rule-catalogue.md).

## أرقام مقيسة

كل رقم أدناه قيس على هذه الشجرة، على الجهاز المذكور تحت الجدول.

| ما | الرقم | كيف قيس |
| --- | --- | --- |
| حزمة الاختبارات | **390 اختبارًا، 10.0 ثانية** | `python3 -m unittest discover -s tests`، بتوقيت المشغّل نفسه |
| فحص البوت النموذجي | **73 مللي ثانية** (وسيط 5) | `python3 -m wapc check samples/nile-home-bot.json`، زمن الحائط، بمفسّر بارد |
| فحص سجل webhook | **55 مللي ثانية** (وسيط 5) | `python3 -m wapc scan samples/webhook-log.jsonl` |
| تقرير PDF | **105 مللي ثانية**، 117,090 بايت | `--pdf`، زمن الحائط؛ تسع صفحات بمجموعة الخطوط المضمَّنة |
| القواعد | **54** — 43 قاعدة نص و11 قاعدة حركة | تُعدّ من `wapc/rules.py` و`wapc/traffic_rules.py` بواسطة حزمة الاختبارات |
| اللغات | **7** | `wapc/i18n.py`؛ وخطاب الاعتراض يتحدث السبع نفسها |
| الكود | **12,830 سطرًا** بايثون في `wapc/`، و3,574 سطرًا من الاختبارات | `wc -l` على كل منها |
| اعتمادات التشغيل | **0** | قائمة `dependencies` في `pyproject.toml` فارغة؛ ولا خطوة `pip install` |

الجهاز: أربع أنوية على Intel Xeon بتردد 2.30 جيجاهرتز، ذاكرة 15 جيجابايت، Linux 6.18، Python 3.10.20.

## كيف يعمل

المخطط أدناه مولَّد من شجرة الوحدات بواسطة `docs/gen_architecture.py`: العُقد هي ملفات هذا المستودع والأسهم هي الاستيرادات الموجودة فعلًا بينها. والمخطط نفسه، مع عدد أسطر كل وحدة، في [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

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

## البنية

حزمة واحدة، بمكتبة بايثون القياسية فقط، وبلا خدمة تُشغَّل.

```
wapc/
├── cli.py          check وscan وfix وserve وappeal وbench وhealth وquiz وdiff وoptouts وrules
├── model.py        شكل واحد لوصف بوت وقالب Meta والسجلات والنص العادي
├── engine.py       يشغّل القواعد ويبني النتيجة
├── rules.py        43 قاعدة نص ووصف، لكل منها بندها وإصلاحها
├── traffic_rules.py 11 قاعدة على سجلات الإرسال والـwebhook
├── policy.py       نص البند وروابطه في مكان واحد
├── fixer.py        ما يمكن إعادة كتابته بأمان، وما لا يمكن
├── risk.py         الدرجة والتقدير ونموذج الجودة
├── report.py       نص وJSON وMarkdown وSARIF وHTML
├── pdf.py          كاتب الـPDF، مع مجموعة خطوط فرعية وتشكيل واتجاه
├── appeal.py       الخطاب، بسبع لغات
├── bench.py        التوقع مقيسًا على قرارات Meta نفسها
├── health.py       تنبيهات الحساب والقوالب من webhooks Meta
├── quiz.py         الاستبيان، محوَّلًا إلى وصف بوت
├── diff.py         ما تغيّر بين تشغيلين
├── editor.py       محرر القوالب ومعاينة الهاتف
├── receiver.py     مستقبِل الـwebhooks ولوحته
├── optouts.py      قائمة الإيقاف من ردود STOP وإعدادات واتساب وخطأ 131050
├── i18n.py         اللغات السبع، قاموس لكل لغة
├── server.py       واجهة الويب المحلية
└── catalogue.py    كتالوج القواعد، مولَّد من القواعد
```

ثلاث قواعد تحمل التصميم:

1. **كل ملاحظة تشير إلى بند.** قاعدة لا تستطيع اقتباس نص السياسة الذي تفرضه لا تُشحَن؛ واختبار الكتالوج يفشل عندما يفقد بندٌ قاعدته.
2. **لا شيء يُرفع.** الأداة تقرأ ملفات محلية وتكتب ملفات محلية. واجهة الويب تنفّذ العمل في المتصفح، وتقول ذلك في الصفحة.
3. **الأداة تقول ما لا تراه.** لا وصول إلى حسابك أو تقييم جودتك أو سجل قوالبك، وكل تقرير يقول ذلك بدلًا من الإيحاء بحكم لا تستطيع إصداره.

## ما ليس هذا

- **ليس حكمًا من Meta.** النجاح هنا ليس موافقة، والملاحظة هنا ليست رفضًا. Meta وحدها توافق على القوالب ووحدها تقيّد الأرقام.
- **ليس استشارة قانونية.** إنها قراءة دقيقة لسياسة منشورة، والبند مقتبس كي تتحقق بنفسك.
- **لا يفحص حسابك.** لا وصول API ولا رمز ولا بيانات حساب. يقرأ الملفات التي تعطيها.
- **لا يضمن شيئًا عن نافذة الـ24 ساعة.** بدون أنواع الإرسال في السجل لا تُحسب النافذة، والمخرجات تقول ذلك بدلًا من التخمين.
- **ليس مترجمًا للسياسة.** البند يُقتبس بصياغته الإنجليزية الرسمية في كل لغة؛ ولا تُترجم إلا كلمات الأداة نفسها.
- **ليس بديلًا عن قراءة السياسة.** يغطي كل بند له قاعدة، والكتالوج يُظهر بالضبط أي البنود هي.

## خطة العمل

لا شيء أدناه يُدَّعى إنجازه.

- [ ] قراءة قائمة قوالب Meta مباشرة برمز تقدّمه أنت، للقراءة فقط، فيستخدم التوقع سجل الموافقات الحقيقي
- [ ] محرّر قواعد: تضيف قاعدة ببندها واختبارها دون لمس المحرك
- [ ] إجراء GitHub يعلّق بالملاحظات على الـpull request الذي غيّر النص
- [ ] مزيد من اللهجات العربية في قواعد النص، بمعيار الأدلة نفسه

دليل أطول — بداية سريعة، ومثال عملي، والأسئلة الشائعة، وحل المشكلات — في [docs/GUIDE.md](docs/GUIDE.md).

## المساهمة

```bash
python3 -m unittest discover -s tests -v   # 390 اختبارًا، نحو 11 ثانية
python3 scripts/gen_catalogue.py           # يعيد كتابة docs/rule-catalogue.md
```

القاعدة الجديدة تحتاج البند الذي تفرضه، والاقتباس، وإصلاحًا، واختبارًا. وإن غيّرت رقمًا يذكره هذا الـREADME، أعد قياسه في الـpull request نفسه؛ `tests/test_docs.py` سيخبرك عندما يختلف الـREADME والكود. القواعد كاملة في [CONTRIBUTING.md](CONTRIBUTING.md).

## المجتمع

- **Issues:** <https://github.com/Saferico/whatsapp-policy-checker/issues> هو القناة الوحيدة. لا Discord ولا غرفة محادثة ولا قائمة بريدية.
- **الأمان:** افتح Issue يصف الأثر دون استغلال عامل، وسيُرتَّب قناة خاصة.

## الرخصة

MIT. انظر [LICENSE](LICENSE).

---

بُني لأتمتة واتساب الخاصة بنا في [Talkixa](https://talkixa.com). إنه أداة مستقلة: Talkixa لا ينفّذ هذه الفحوص نيابة عنك.
