"""Arabic wording for reports, so an Arabic-speaking owner can act on a finding
without reading English. The policy quotes stay in English: they are Meta's own
words, and the point of a quote is that it matches the page a reviewer reads."""

from __future__ import annotations

SEVERITY_AR = {"critical": "حرج", "high": "عالي", "medium": "متوسط", "low": "منخفض"}

RISK_AR = {
    "critical": "خطر تقييد الرقم: صلّح البنود الحرجة قبل أي إرسال جديد",
    "high": "خطر مرتفع: فيه بنود من السياسة بتتكسر",
    "medium": "محتاج مراجعة: ثغرات المراجع هيسأل عنها",
    "low": "مفيش حاجة توقف الإرسال في الفحص ده",
    "none": "مفيش ملاحظات. ولا حاجة في الملف ده كسرت القواعد اللي بنفحصها",
}

UI_AR = {
    "title": "فحص سياسة واتساب",
    "score": "الدرجة",
    "grade": "التقييم",
    "where": "المكان",
    "found": "اللي لقيناه",
    "policy": "نص السياسة",
    "fix": "الحل",
    "note": "ملاحظة",
    "templates": "توقع مراجعة القوالب",
    "template": "القالب",
    "declared": "الفئة المعلنة",
    "predicted": "الفئة المتوقعة من Meta",
    "verdict": "النتيجة",
    "pass": "هيتقبل غالبًا",
    "warn": "محتاج تعديل",
    "fail": "هيترفض غالبًا",
    "no_findings": "مفيش ملاحظات",
    "more_findings": "فيه {n} ملاحظة كمان مش مطبوعة هنا، وتقرير JSON وHTML فيهم كلهم.",
    "quiz_link": "مفيش ملف للبوت؟ جاوب على 15 سؤال وخد نفس التقرير",
    "editor_link": "محرر القوالب: اكتب القالب وشوفه على الموبايل وتوقع مراجعة Meta وانت بتكتب",
    "traffic": "حركة الرسائل",
    "summary_doc": "ملخص من توثيق Meta",
    "disclaimer": (
        "ده قراءة للسياسة المنشورة، مش قرار من Meta. الأداة مش شايفة حسابك ولا تقييم الجودة "
        "ولا تاريخ القوالب. مش تابعين لـ Meta ولا معتمدين منها."
    ),
    "paste": 'الصق ملف البوت أو القوالب أو نص الرسائل',
    "upload": 'ارفع ملف',
    "check": 'افحص',
    "download_pdf": 'حمّل PDF',
    "download_json": 'حمّل JSON',
    "fix_button": 'صلّح اللي ينفع يتصلح',
    "appeal": 'اكتب خطاب الاعتراض',
    "findings": 'الملاحظات',
    "sample": 'حمّل النموذج',
    "copy": 'انسخ',
    "appeal_title": 'خطاب الاعتراض',
    "number": 'الرقم المقيّد',
    "waba": 'رقم حساب WABA',
    "email": 'إيميل التواصل',
    "restricted_on": 'تاريخ التقييد',
    "reason": 'السبب اللي Meta قالته',
    "clear": 'نظّف',
    "risk": 'اتجاه الخطر (نموذج، مش حكم من Meta)',
    "upload_hint": 'JSON أو JSONL أو CSV أو نص عادي. الملف بيتقرأ في المتصفح، مش بيترفع لأي مكان.',
    "empty": 'مفيش حاجة للفحص. الصق حاجة أو حمّل النموذج.',
}

# rule id -> (title, fix). Short on purpose: the English detail stays in the report.
RULES_AR: dict[str, tuple[str, str]] = {
    "regulated_verticals": (
        "قطاع منظّم بالقانون",
        "اتأكد من البلد والسن وتصريح Meta قبل أي كلام عن المنتج ده، والقواعد بتختلف من بلد لبلد.",
    ),
    "opt_in_missing": (
        "إرسال لناس مفيش موافقة مسجلة منهم",
        "وقّف الإرسال للقائمة دي لحد ما يكون لكل رقم موافقة مسجلة (الوقت والمكان والنص اللي وافق عليه). "
        "القوائم المشتراة أو المستوردة ممنوعة.",
    ),
    "opt_in_scope": (
        "الموافقة المسجلة مش بتغطي الرسائل التسويقية",
        "ابعت بس اللي الموافقة بتغطيه، أو اطلب موافقة منفصلة على العروض.",
    ),
    "opt_out_missing": (
        "مفيش طريقة للعميل يلغي الاشتراك",
        "اعمل فلو بيشتغل على STOP وإلغاء وتوقف، يشيل الرقم من كل القوائم ويرد مرة واحدة بتأكيد الإلغاء.",
    ),
    "freeform_outside_window": (
        "رسالة حرة خارج نافذة الـ 24 ساعة",
        "أي رسالة في فلو بيبدأ من عندك (برودكاست أو جدولة أو API) لازم تكون قالب معتمد، أو تتبعت بعد رد العميل.",
    ),
    "template_purpose": (
        "قالب متسجل خدمي أو تحقق وهو بيبيع",
        "شيل العرض وسيب التحديث الخدمي بس، أو سجّل القالب كتسويقي.",
    ),
    "escalation_missing": (
        "البوت مفيهوش طريق لموظف حقيقي",
        "زوّد خيار \"كلم موظف\" من أول رد، ومعاه رقم أو إيميل الدعم.",
    ),
    "payment_data": (
        "البوت بيطلب بيانات كارت أو حساب بنكي في الشات",
        "شيل الطلب ده، وابعت لينك دفع من شركة الدفع بدل ما الكارت يتكتب في الشات.",
    ),
    "id_data": (
        "البوت بيطلب رقم أو صورة بطاقة أو جواز سفر",
        "انقل التحقق من الهوية لصفحة رفع آمنة فيها موافقة ومدة حفظ واضحة، مش في الشات.",
    ),
    "privacy_policy": (
        "مفيش سياسة خصوصية منشورة",
        "انشر سياسة خصوصية بتذكر واتساب، وحط لينكها في البروفايل وفي أول رسالة بتجمع بيانات.",
    ),
    "data_reuse": (
        "الكلام بيقول إن بيانات واتساب هتستخدم في الإعلانات",
        "امسح الجملة دي. بيانات واتساب للمحادثة بس، مش للإعلانات أو بناء جماهير.",
    ),
    "health_data": (
        "طلب أو إرسال معلومات صحية في الشات",
        "خلي الحجز يطلب الاسم والميعاد بس، والتفاصيل الطبية تبقى في نظام معمول لكده.",
    ),
    "cross_customer": (
        "بيانات عميل بتوصل لعميل تاني",
        "افصل كل محادثة عن التانية، وماتعملش فورورد لرسالة أو سكرين شوت عميل لحد تاني.",
    ),
    "prohibited_vertical": (
        "ترويج لمنتج ممنوع على واتساب للأعمال",
        "شيل المنتج ده من رسائل واتساب والكتالوج. الحظر ده بيطبق حتى لو معاك ترخيص محلي.",
    ),
    "regulated_country": (
        "مجال منظّم بيتبعت لدول مش مسموحة",
        "وقّف رسائل المجال ده للدول المذكورة، وراجع قائمة الدول المسموحة قبل كل حملة.",
    ),
    "regulated_age": (
        "مفيش تحقق من السن قبل رسائل مجال منظّم",
        "اسأل عن السن مرة قبل أول رسالة تسويقية، واحفظ الإجابة، واستبعد أي حد تحت 18.",
    ),
    "regulated_business_app": (
        "مجال منظّم على تطبيق واتساب بيزنس",
        "انقل الرسائل دي لـ WhatsApp Business Platform (Cloud API)، أو خلي التطبيق للدعم بس.",
    ),
    "gambling_permission": (
        "ترويج قمار من غير إذن Meta",
        "ماتروّجش للقمار قبل ما Meta توافق من خلال الفورم الرسمي ومعاك ترخيص لكل دولة.",
    ),
    "impersonation": (
        "الكلام بيقول إنك واتساب أو Meta",
        "قول انت مين بوضوح وحط لينك موقعك. ماينفعش تقدم نفسك على إنك واتساب أو Meta.",
    ),
    "deceptive_copy": (
        "كلام ضغط أو جوايز بيبان زي النصب",
        "اكتب الحقيقة بالتاريخ الحقيقي، من غير عد تنازلي أو \"آخر فرصة\" أو جوايز وهمية.",
    ),
    "offensive_content": ("محتوى جنسي أو عري", "امسحه. ممنوع على واتساب للأعمال في أي حال."),
    "discrimination": (
        "الكلام بيستبعد ناس بسبب الجنسية أو النوع أو الدين أو السن",
        "استهدف حسب الاحتياج، مش حسب صفات شخصية، إلا لو القانون بيطلب شرط زي السن القانوني.",
    ),
    "political_use": (
        "استخدام سياسي أو انتخابي أو أمني",
        "امسحه. الأحزاب والمرشحين والحملات والجهات الأمنية ممنوعين من المنصة.",
    ),
    "news_page": (
        "ناشر أخبار محتاج تسجيل",
        "لو نشر الأخبار هو شغلك الأساسي، سجّل الصفحة كـ News Page على فيسبوك الأول.",
    ),
    "profile_contact": (
        "بروفايل البيزنس مفيهوش وسيلة تواصل",
        "زوّد إيميل دعم وموقعك ورقم تليفون في البروفايل وخليهم محدثين.",
    ),
    "bulk_risk": (
        "إرسال لآلاف الناس من غير موافقة مثبتة",
        "ابعت على دفعات صغيرة للناس اللي موافقتهم مسجلة، وراقب نسبة البلوك بين كل دفعة.",
    ),
    "unofficial_client": (
        "الإرسال من تطبيق معدل أو أداة أوتوماتيك غير رسمية",
        "انقل الإرسال لـ Cloud API الرسمي. التطبيقات المعدلة وسكريبتات واتساب ويب أكتر سبب للحظر النهائي.",
    ),
    "quality_signals": (
        "تقييم جودة الرقم أو نسبة البلوك في خطر",
        "وقّف التسويق كام يوم، وابعت بس للي كلموك آخر 30 يوم، وصلّح باقي الملاحظات قبل ما ترجع.",
    ),
    "template_variables": (
        "أخطاء في المتغيرات {{1}} هتخلي القالب يترفض",
        "رقّم المتغيرات {{1}} و{{2}} بالترتيب من غير فراغات، وحط كلام حوالين كل متغير، "
        "وماتبدأش أو تنهي الرسالة بمتغير.",
    ),
    "template_samples": (
        "متغيرات من غير أمثلة",
        "حط مثال واقعي لكل متغير (اسم ورقم أوردر حقيقي الشكل)، المراجع بيحكم بالأمثلة.",
    ),
    "template_limits": (
        "القالب عدّى حدود الطول أو عدد الزراير",
        "قصّر الجزء الزيادة: الهيدر والفوتر 60 حرف، الرسالة 1024، الزرار 40، وأقصى زرارين لينك وزرار تليفون واحد.",
    ),
    "template_format": (
        "تنسيق في القالب بيترفض",
        "خلي الهيدر والفوتر سطر واحد من غير إيموجي، واسم القالب حروف صغيرة وأرقام و_ بس، وقفّل علامات التنسيق.",
    ),
    "template_links": (
        "لينك مختصر في القالب",
        "استخدم اللينك الكامل على دومينك. اللينكات المختصرة شكلها زي رسائل النصب.",
    ),
    "template_category": (
        "فئة القالب غلط",
        "كود التحقق بيتبعت في قالب Authentication بس، والقالب الخدمي لازم يكون عن طلب أو حساب العميل نفسه.",
    ),
    "template_duplicate": (
        "قالب مكرر",
        "Meta بترفض قالب نصه زي قالب موجود. استخدم القديم أو غيّر الكلام.",
    ),
    "template_opt_out_hint": (
        "قالب تسويقي من غير زرار إيقاف",
        "زوّد زرار رد سريع \"Stop promotions\" أو فوتر \"للإلغاء اكتب إلغاء\". ده بيقلل البلوك.",
    ),
    "template_status": (
        "الفلو بيستخدم قالب مش معتمد",
        "ابعت بقوالب معتمدة بس. صلّح القالب وقدمه تاني أو بدّله بقالب معتمد.",
    ),
    "traffic_window_violation": (
        "رسائل حرة اتبعتت بعد ما نافذة الـ 24 ساعة قفلت",
        "أي رسالة بعد 24 ساعة من آخر رسالة من العميل لازم تكون قالب معتمد. ضيف شرط في الكود يرفض الرسالة الحرة لو آخر رسالة من العميل أقدم من 24 ساعة.",
    ),
    "traffic_reengagement": (
        "Meta رفضت رسائل لأن النافذة كانت مقفولة (خطأ 131047)",
        "بدّل الرسائل دي بقوالب معتمدة، وضيف شرط يمنع الرسالة الحرة بعد 24 ساعة.",
    ),
    "traffic_opt_out_ignored": (
        "رسائل فضلت تتبعت بعد ما العميل طلب يوقف",
        "شيل الرقم من كل القوايم لحظة ما يكتب STOP أو إلغاء. رسالة تأكيد واحدة خلال 5 دقايق بس.",
    ),
    "traffic_policy_block": (
        "الحساب عليه حظر بسبب مخالفة سياسة (خطأ 368)",
        "وقّف الإرسال وافتح WhatsApp Manager تشوف المخالفة وتطلب مراجعة لو متاحة.",
    ),
    "traffic_repeat_no_reply": (
        "نفس الأرقام اتبعتلها كتير ومحدش رد",
        "حط حد أقصى للرسائل لرقم مبيردش، ووقف عنده. ده اللي بيجيب بلوك وريبورت.",
    ),
    "traffic_cold_audience": (
        "أغلب اللي اتبعتلهم تسويق عمرهم ما كلموك",
        "اتأكد الأرقام دي جت منين. لو الموافقة متسجلة في مكان تاني احتفظ بالإثبات، ولو لأ ابعت قالب تأكيد واحد.",
    ),
    "traffic_undeliverable": (
        "نسبة كبيرة من الرسائل مش بتوصل (خطأ 131026)",
        "اتأكد من الأرقام وقت جمعها، وشيل الأرقام اللي بتفشل على طول.",
    ),
    "traffic_rate_limit": (
        "الإرسال بيخبط في حدود سرعة واتساب",
        "هدّي الإرسال ووزّعه، ورسالة واحدة في المرة لنفس الرقم.",
    ),
    "traffic_marketing_opt_out": (
        "تسويق بيتبعت لناس قفلوه من جوه واتساب (خطأ 131050)",
        "اعتبر الخطأ ده زي STOP بالظبط: شيل الرقم من كل قوايم التسويق أول ما يرجع.",
    ),
    "traffic_template_errors": (
        "قوالب اترفضت بسبب الجودة أو السياسة",
        "افتح القالب في WhatsApp Manager. المتوقف بسبب الجودة محتاج تقلل البلوك، والمقفول نهائي محتاج قالب جديد.",
    ),
    "traffic_frequency_cap": (
        "Meta وقفت رسائل تسويق عشان الناس مش بتتفاعل (خطأ 131049)",
        "ماتعيدش الإرسال على طول، وقلل التسويق للي ماقروش الحملة اللي فاتت.",
    ),
    "commerce_terms": (
        "تدفق بيع من غير شروط واضحة للمشتري",
        "قبل الدفع اكتب السعر والعملة، ومدة التوصيل أو الاستلام، وشروط الاسترجاع، وراجع المنتج على سياسة التجارة بتاعة Meta.",
    ),
    "commerce_prohibited": (
        "منتجات ممنوعة في التجارة",
        "شيل المنتجات دي من الكتالوج ومن الكلام: مقلدة أو مسروقة أو حيوانات حية أو مسحوبة من السوق. المخالفة بتحصل على الرقم كله مش على الإعلان بس.",
    ),
    "opt_in_best_practice": (
        "موافقة من غير تحديد الفئات",
        "سجّل الموافقة بالفئات اللي هيوصله: تحديثات الطلبات، عروض، تذكيرات. وقول له إنه يقدر يوقف فئة ويسيب الباقي.",
    ),
    "legal_gating": (
        "من غير تحقق من السن أو البلد",
        "ضيف خطوة تحقق من تاريخ الميلاد قبل أول رسالة عن المنتج، وحدد البلدان اللي بتبعت لها في الملف.",
    ),
    "template_purpose_drift": (
        "قالب واحد لغرضين",
        "افصل القالب: واحد للحملة وواحد للرد على العميل، وسيب قوالب utility للمعاملة بس.",
    ),
    "template_utility_specific": (
        "قالب utility من غير معاملة",
        "حدد رقم الطلب أو المبلغ أو التاريخ جوه القالب، وإلا هيتراجع كتسويق.",
    ),
    "spam_fraud": (
        "كلام نصب أو إغراء",
        "اشيل السطر ده. جوائز وأرباح مضمونة وطلب بيانات كارت أو حساب بنكي هي اللي بتخلي الناس تعمل بلوك وريبورت، والريبورت هو اللي Meta بتتحرك عليه الأول.",
    ),
    "threatening_content": (
        "تهديد بقضية أو فضيحة",
        "قول الحقيقة والخطوة الجاية من غير تهديد: \"المبلغ {{1}} كان مستحق يوم {{2}}. ادفع من هنا أو رد علينا نتفق على ميعاد.\" مراجعة Meta بترفض التهديد بالقضايا أو التشهير.",
    ),
    "template_carousel": (
        "قالب كاروسيل مخالف لقواعد البطاقات",
        "خلي كل البطاقات بنفس الأجزاء وبنفس الترتيب: صورة أو فيديو بملف مثال، ونص بطاقة لحد 160 حرف، ونفس زرار أو اتنين (رد سريع أو لينك أو تليفون، 25 حرف بالكتير). من 2 لـ 10 بطاقات وفئة marketing.",
    ),
    "template_offer": (
        "قالب عرض لفترة محدودة مخالف لقواعد العرض",
        "سطر العرض لحد 16 حرف، والنص لحد 600، وكود الخصم في المثال لحد 15، واسم زرار اللينك لحد 25. فئة marketing، من غير تذييل، والعنوان صورة أو فيديو لو موجود.",
    ),
    "consent_proof": (
        "موافقة من غير سجل في بلد لازم تثبتها فيه",
        "احتفظ بسجل لكل موافقة: الرقم والتاريخ والوقت والمكان اللي اتاخدت منه وتغطي إيه، وميعاد أي إلغاء. القانون بيحط الإثبات عليك مش على العميل.",
    ),
}


def rule_text(rule_id: str, title: str, fix: str) -> tuple[str, str]:
    return RULES_AR.get(rule_id, (title, fix))


# --------------------------------------------------------------------------
# French, Spanish and Portuguese: the same tables as the Arabic ones above.
# --------------------------------------------------------------------------

SEVERITY_FR = {"critical": "critique", "high": "élevé", "medium": "moyen", "low": "faible"}
SEVERITY_ES = {"critical": "crítico", "high": "alto", "medium": "medio", "low": "bajo"}
SEVERITY_PT = {"critical": "crítico", "high": "alto", "medium": "médio", "low": "baixo"}

RISK_FR = {
    "critical": "Risque de restriction : corrigez les points critiques avant le prochain envoi",
    "high": "Risque élevé : des clauses de la politique sont enfreintes",
    "medium": "À revoir : des manques qu'un relecteur signalerait",
    "low": "Aucun point bloquant sur ce passage",
    "none": "Aucune remarque. Rien dans ce fichier ne déclenche les règles vérifiées",
}
RISK_ES = {
    "critical": "Riesgo de restricción: corrige lo crítico antes del próximo envío",
    "high": "Riesgo alto: se están incumpliendo cláusulas de la política",
    "medium": "Requiere atención: huecos que un revisor señalará",
    "low": "Sin hallazgos bloqueantes en esta pasada",
    "none": "Sin hallazgos. Nada en este archivo activa las reglas que comprobamos",
}
RISK_PT = {
    "critical": "Risco de restrição: corrija os pontos críticos antes do próximo envio",
    "high": "Risco alto: há cláusulas da política a ser violadas",
    "medium": "Precisa de atenção: falhas que um revisor vai apontar",
    "low": "Nenhum achado bloqueante nesta passagem",
    "none": "Nenhum achado. Nada neste ficheiro aciona as regras que verificamos",
}

UI_FR = {
    "title": "Contrôle de politique WhatsApp",
    "score": "Score",
    "grade": "Note",
    "where": "Où",
    "found": "Ce qui a été trouvé",
    "policy": "Texte de la politique",
    "fix": "Correction",
    "note": "Note",
    "templates": "Pronostic de revue des modèles",
    "template": "Modèle",
    "declared": "Catégorie déclarée",
    "predicted": "Catégorie probable selon Meta",
    "verdict": "Verdict",
    "pass": "Devrait passer",
    "warn": "À corriger",
    "fail": "Sera probablement refusé",
    "no_findings": "Aucune remarque",
    "more_findings": "{n} autres remarques ne sont pas imprimées ici ; les rapports JSON et HTML les listent toutes.",
    "quiz_link": "Pas de fichier de bot ? Répondez à 15 questions et obtenez le même rapport",
    "editor_link": "Éditeur de modèles : écrivez, voyez le téléphone et la prévision de Meta pendant la saisie",
    "summary_doc": "Résumé de la documentation Meta",
    "traffic": "Trafic",
    "disclaimer": (
        "Ceci est une lecture de la politique publiée, pas une décision de Meta. L'outil ne voit "
        "ni votre compte, ni votre note de qualité, ni l'historique de vos modèles. Nous ne sommes "
        "ni affiliés à Meta ni approuvés par elle."
    ),
    "paste": 'Collez votre spec, vos modèles ou votre copie',
    "upload": 'Importer un fichier',
    "check": 'Vérifier',
    "download_pdf": 'Télécharger le PDF',
    "download_json": 'Télécharger le JSON',
    "fix_button": "Corriger ce qui peut l'être",
    "appeal": "Rédiger la lettre d'appel",
    "findings": 'Constats',
    "sample": "Charger l'exemple",
    "copy": 'Copier',
    "appeal_title": "Lettre d'appel",
    "number": 'Numéro restreint',
    "waba": 'Identifiant WABA',
    "email": 'E-mail de contact',
    "restricted_on": 'Restreint le',
    "reason": 'Motif donné par Meta',
    "clear": 'Effacer',
    "risk": 'Direction du risque (modèle, pas un verdict de Meta)',
    "upload_hint": "JSON, JSONL, CSV ou texte. Le fichier est lu dans votre navigateur, rien n'est envoyé.",
    "empty": "Rien à vérifier. Collez du contenu ou chargez l'exemple.",
}
UI_ES = {
    "title": "Revisión de política de WhatsApp",
    "score": "Puntuación",
    "grade": "Nota",
    "where": "Dónde",
    "found": "Lo que se encontró",
    "policy": "Texto de la política",
    "fix": "Corrección",
    "note": "Nota",
    "templates": "Pronóstico de revisión de plantillas",
    "template": "Plantilla",
    "declared": "Categoría declarada",
    "predicted": "Categoría probable según Meta",
    "verdict": "Veredicto",
    "pass": "Debería pasar",
    "warn": "Necesita cambios",
    "fail": "Probablemente se rechace",
    "no_findings": "Sin hallazgos",
    "more_findings": "Hay {n} hallazgos más que no se imprimen aquí; los informes JSON y HTML los listan todos.",
    "quiz_link": "¿No tienes el archivo del bot? Responde 15 preguntas y recibe el mismo informe",
    "editor_link": "Editor de plantillas: escribe y ve el teléfono y la previsión de Meta mientras escribes",
    "summary_doc": "Resumen de la documentación de Meta",
    "traffic": "Tráfico",
    "disclaimer": (
        "Esto es una lectura de la política publicada, no una decisión de Meta. La herramienta no "
        "ve tu cuenta, tu calificación de calidad ni el historial de plantillas. No estamos "
        "afiliados a Meta ni aprobados por ella."
    ),
    "paste": 'Pega tu spec, plantillas o copy',
    "upload": 'Subir un archivo',
    "check": 'Revisar',
    "download_pdf": 'Descargar PDF',
    "download_json": 'Descargar JSON',
    "fix_button": 'Corregir lo que se pueda',
    "appeal": 'Redactar la carta de apelación',
    "findings": 'Hallazgos',
    "sample": 'Cargar el ejemplo',
    "copy": 'Copiar',
    "appeal_title": 'Carta de apelación',
    "number": 'Número restringido',
    "waba": 'ID de WABA',
    "email": 'Correo de contacto',
    "restricted_on": 'Restringido el',
    "reason": 'Motivo que dio Meta',
    "clear": 'Limpiar',
    "risk": 'Dirección del riesgo (modelo, no un veredicto de Meta)',
    "upload_hint": 'JSON, JSONL, CSV o texto. El archivo se lee en tu navegador, no se sube a ningún sitio.',
    "empty": 'Nada que revisar todavía. Pega algo o carga el ejemplo.',
}
UI_PT = {
    "title": "Verificação de política do WhatsApp",
    "score": "Pontuação",
    "grade": "Nota",
    "where": "Onde",
    "found": "O que foi encontrado",
    "policy": "Texto da política",
    "fix": "Correção",
    "note": "Nota",
    "templates": "Previsão de revisão dos modelos",
    "template": "Modelo",
    "declared": "Categoria declarada",
    "predicted": "Categoria provável segundo a Meta",
    "verdict": "Veredicto",
    "pass": "Deve passar",
    "warn": "Precisa de ajustes",
    "fail": "Provavelmente será recusado",
    "no_findings": "Sem achados",
    "more_findings": "Há mais {n} achados que não são impressos aqui; os relatórios JSON e HTML listam todos.",
    "quiz_link": "Não tem o arquivo do bot? Responda a 15 perguntas e receba o mesmo relatório",
    "editor_link": "Editor de modelos: escreva e veja o celular e a previsão da Meta enquanto digita",
    "summary_doc": "Resumo da documentação da Meta",
    "traffic": "Tráfego",
    "disclaimer": (
        "Isto é uma leitura da política publicada, não uma decisão da Meta. A ferramenta não vê a "
        "sua conta, a sua classificação de qualidade nem o histórico de modelos. Não somos "
        "afiliados à Meta nem aprovados por ela."
    ),
    "paste": 'Cole a sua spec, modelos ou texto',
    "upload": 'Carregar ficheiro',
    "check": 'Verificar',
    "download_pdf": 'Descarregar PDF',
    "download_json": 'Descarregar JSON',
    "fix_button": 'Corrigir o que for possível',
    "appeal": 'Escrever a carta de recurso',
    "findings": 'Achados',
    "sample": 'Carregar o exemplo',
    "copy": 'Copiar',
    "appeal_title": 'Carta de recurso',
    "number": 'Número restringido',
    "waba": 'ID da WABA',
    "email": 'E-mail de contacto',
    "restricted_on": 'Restringido em',
    "reason": 'Motivo indicado pela Meta',
    "clear": 'Limpar',
    "risk": 'Direção do risco (modelo, não um veredicto da Meta)',
    "upload_hint": 'JSON, JSONL, CSV ou texto. O ficheiro é lido no navegador, nada é enviado.',
    "empty": 'Nada para verificar ainda. Cole algo ou carregue o exemplo.',
}

RULES_FR: dict[str, tuple[str, str]] = {
    "opt_in_missing": ("Envoi sans consentement enregistré", "Collectez un consentement horodaté par numéro, avec la source et les catégories, avant tout envoi."),
    "opt_out_missing": ("Aucun moyen de refuser les messages", "Ajoutez un bouton ou un mot-clé d'arrêt et branchez-le sur un vrai flux de désabonnement."),
    "freeform_outside_window": ("Message libre hors de la fenêtre de 24 heures", "Passez par un modèle approuvé pour rouvrir la conversation, ou attendez que la personne écrive."),
    "payment_data": ("Identifiants sensibles demandés", "Ne demandez jamais de numéro de carte, de compte ou de pièce d'identité dans le chat: utilisez une page de paiement."),
    "prohibited_vertical": ("Produits ou services interdits", "Retirez ces produits du chat et du catalogue: la politique les interdit quel que soit le pays."),
    "political_use": ("Usage politique", "Ne diffusez pas de contenu politique ou électoral sans autorisation de Meta et vérification légale."),
    "regulated_verticals": ("Secteur réglementé", "Vérifiez le pays, l'âge et l'autorisation Meta avant de parler de ce produit."),
    "template_purpose": ("Usage prévu du modèle", "Un modèle sert à un seul usage: séparez relance, transaction et service."),
    "escalation_missing": ("Aucun passage à un humain", "Ajoutez un chemin clair vers une personne (bouton, numéro, e-mail) dans la fenêtre de 24 heures."),
    "id_data": ("Documents d'identité collectés", "Retirez la collecte de pièces d'identité du chat, ou passez par un système vérifié."),
    "privacy_policy": ("Politique de confidentialité manquante", "Publiez une politique de confidentialité accessible et liez-la dans le profil et les messages."),
    "data_reuse": ("Données réutilisées hors du chat", "N'utilisez les données du fil que pour répondre à cette personne, sauf base légale claire."),
    "health_data": ("Informations de santé dans le chat", "Sortez le détail clinique du chat et ne collectez que ce qu'un rendez-vous demande."),
    "cross_customer": ("Données partagées entre clients", "Ne transmettez jamais le contenu d'une conversation à un autre client."),
    "impersonation": ("Usurpation d'identité", "Présentez-vous sous votre vraie marque et retirez toute allusion à une autre entreprise."),
    "deceptive_copy": ("Copie trompeuse", "Retirez les promesses que vous ne pouvez pas tenir et les fausses urgences."),
    "offensive_content": ("Contenu offensant", "Retirez ce passage: il suffit d'un signalement pour déclencher une revue."),
    "discrimination": ("Discrimination", "Retirez tout ciblage ou préférence fondée sur un caractère personnel."),
    "news_page": ("Éditeur d'actualités", "Inscrivez la page comme News Page auprès de Meta avant de diffuser de l'actualité."),
    "profile_contact": ("Profil professionnel incomplet", "Renseignez site, e-mail et adresse dans le profil: c'est ce qu'un relecteur vérifie."),
    "bulk_risk": ("Envoi de masse", "Réduisez le volume, segmentez par consentement et surveillez les blocages."),
    "unofficial_client": ("Méthode d'envoi non officielle", "Passez par l'API Cloud ou l'application officielle: les clients non officiels font bannir le numéro."),
    "quality_signals": ("Santé du compte", "Traitez les blocages et les signalements: ils font baisser la note de qualité et la limite d'envoi."),
    "template_variables": ("Variables du modèle", "Utilisez des paramètres numérotés, avec un exemple pour chacun, sans accolade vide."),
    "template_limits": ("Limites du modèle", "Respectez les limites de longueur et de boutons de Meta."),
    "template_category": ("Catégorie du modèle", "Déclarez la catégorie que Meta appliquera, sinon le modèle sera reclassé et facturé autrement."),
    "template_status": ("Statut du modèle", "Un modèle en pause pour qualité exige moins de blocages; un modèle désactivé doit être recréé."),
    "template_format": ("Mise en forme du modèle", "Retirez les caractères décoratifs et les majuscules criardes du texte."),
    "template_links": ("Liens du modèle", "Utilisez un domaine reconnu: les raccourcisseurs font refuser le modèle."),
    "template_duplicate": ("Modèles en double", "Fusionnez les modèles qui disent la même chose: les doublons sont refusés."),
    "template_samples": ("Exemples du modèle", "Fournissez un exemple réaliste pour chaque variable, jamais un texte vide."),
    "template_opt_out_hint": ("Bouton d'arrêt", "Ajoutez un bouton ou un pied de page d'arrêt dans les modèles marketing."),
    "commerce_terms": ("Vente sans conditions claires", "Avant le paiement, indiquez le prix et la devise, le délai de livraison et les retours."),
    "commerce_prohibited": ("Produits interdits à la vente", "Retirez contrefaçons, animaux vivants, produits volés ou rappelés du catalogue."),
    "opt_in_best_practice": ("Consentement sans catégories", "Enregistrez les catégories acceptées et dites comment n'en arrêter qu'une."),
    "legal_gating": ("Pas de contrôle d'âge ni de pays", "Ajoutez une vérification d'âge avant le produit et déclarez les pays visés."),
    "template_purpose_drift": ("Un modèle, deux usages", "Séparez la campagne du service: Meta approuve un modèle pour un usage précis."),
    "template_utility_specific": ("Modèle utilitaire sans transaction", "Nommez la commande, le montant ou la date, sinon il sera reclassé en marketing."),
    "spam_fraud": ("Message frauduleux", "Supprimez cette ligne: gains garantis et demandes de coordonnées bancaires font bloquer et signaler."),
    "threatening_content": ("Menace de poursuites ou d'humiliation", "Donnez le fait et l'étape suivante sans menace ; la revue de Meta rejette les menaces de poursuites ou d'exposition publique."),
    "template_carousel": ("Carrousel hors des règles des cartes", "Mêmes éléments sur chaque carte : image ou vidéo avec un fichier d'exemple, corps de 160 caractères au plus, mêmes boutons (25 caractères), 2 à 10 cartes, catégorie marketing."),
    "template_offer": ("Offre limitée hors des règles", "Offre de 16 caractères, corps de 600, code de 15, libellé URL de 25 ; catégorie marketing, sans pied de page."),
    "consent_proof": ("Consentement sans preuve là où la loi l'exige", "Conservez pour chaque consentement le numéro, la date, la source, la portée et tout retrait : la preuve vous incombe."),
}

RULES_ES: dict[str, tuple[str, str]] = {
    "opt_in_missing": ("Envío sin consentimiento registrado", "Recoge un consentimiento con fecha por número, con su origen y categorías, antes de enviar."),
    "opt_out_missing": ("No hay forma de darse de baja", "Añade un botón o palabra de baja y conéctalo a un flujo real de baja."),
    "freeform_outside_window": ("Mensaje libre fuera de la ventana de 24 horas", "Usa una plantilla aprobada para reabrir la conversación o espera a que la persona escriba."),
    "payment_data": ("Identificadores sensibles", "Nunca pidas número de tarjeta, cuenta o documento en el chat: usa una página de pago."),
    "prohibited_vertical": ("Productos o servicios prohibidos", "Retira esos productos del chat y del catálogo: la política los prohíbe en cualquier país."),
    "political_use": ("Uso político", "No envíes contenido político o electoral sin permiso de Meta y revisión legal."),
    "regulated_verticals": ("Sector regulado", "Comprueba país, edad y permiso de Meta antes de hablar de este producto."),
    "template_purpose": ("Uso previsto de la plantilla", "Cada plantilla sirve para un solo uso: separa campaña, transacción y atención."),
    "escalation_missing": ("Sin paso a una persona", "Añade un camino claro a una persona (botón, teléfono, correo) dentro de la ventana de 24 horas."),
    "id_data": ("Documentos de identidad", "Quita la recogida de documentos del chat o usa un sistema verificado."),
    "privacy_policy": ("Falta la política de privacidad", "Publica una política de privacidad accesible y enlázala en el perfil y en los mensajes."),
    "data_reuse": ("Datos usados fuera del chat", "Usa los datos del hilo solo para atender a esa persona, salvo base legal clara."),
    "health_data": ("Datos de salud en el chat", "Saca el detalle clínico del chat y recoge solo lo que necesita una cita."),
    "cross_customer": ("Datos compartidos entre clientes", "Nunca reenvíes el contenido de una conversación a otro cliente."),
    "impersonation": ("Suplantación de identidad", "Preséntate con tu marca real y quita cualquier referencia a otra empresa."),
    "deceptive_copy": ("Texto engañoso", "Quita las promesas que no puedes cumplir y las urgencias falsas."),
    "offensive_content": ("Contenido ofensivo", "Retira ese texto: un solo reporte basta para abrir una revisión."),
    "discrimination": ("Discriminación", "Quita cualquier segmentación o preferencia basada en un rasgo personal."),
    "news_page": ("Editor de noticias", "Registra la página como News Page en Meta antes de difundir noticias."),
    "profile_contact": ("Perfil de empresa incompleto", "Completa web, correo y dirección en el perfil: es lo que revisa Meta."),
    "bulk_risk": ("Envío masivo", "Baja el volumen, segmenta por consentimiento y vigila los bloqueos."),
    "unofficial_client": ("Método de envío no oficial", "Usa la API Cloud o la app oficial: los clientes no oficiales hacen que bloqueen el número."),
    "quality_signals": ("Salud de la cuenta", "Atiende bloqueos y reportes: bajan la calificación de calidad y el límite de envío."),
    "template_variables": ("Variables de la plantilla", "Usa parámetros numerados, con ejemplo en cada uno y sin llaves vacías."),
    "template_limits": ("Límites de la plantilla", "Respeta los límites de longitud y de botones de Meta."),
    "template_category": ("Categoría de la plantilla", "Declara la categoría que Meta aplicará, o la reclasificará y cambiará el precio."),
    "template_status": ("Estado de la plantilla", "Una plantilla pausada por calidad necesita menos bloqueos; una desactivada hay que crearla de nuevo."),
    "template_format": ("Formato de la plantilla", "Quita adornos y mayúsculas gritonas del texto."),
    "template_links": ("Enlaces de la plantilla", "Usa un dominio reconocido: los acortadores hacen que se rechace."),
    "template_duplicate": ("Plantillas duplicadas", "Fusiona las plantillas que dicen lo mismo: los duplicados se rechazan."),
    "template_samples": ("Ejemplos de la plantilla", "Da un ejemplo realista para cada variable, nunca un texto vacío."),
    "template_opt_out_hint": ("Botón de baja", "Añade un botón o pie de baja en las plantillas de marketing."),
    "commerce_terms": ("Venta sin condiciones claras", "Antes de pagar, indica precio y moneda, plazo de entrega y devoluciones."),
    "commerce_prohibited": ("Productos no vendibles", "Quita del catálogo falsificaciones, animales vivos, productos robados o retirados."),
    "opt_in_best_practice": ("Consentimiento sin categorías", "Registra las categorías aceptadas y explica cómo parar solo una."),
    "legal_gating": ("Sin control de edad ni país", "Añade verificación de edad antes del producto y declara los países."),
    "template_purpose_drift": ("Una plantilla, dos usos", "Separa la campaña de la atención: Meta aprueba una plantilla para un uso concreto."),
    "template_utility_specific": ("Plantilla utility sin transacción", "Nombra el pedido, el importe o la fecha, o la reclasificarán como marketing."),
    "spam_fraud": ("Mensaje fraudulento", "Borra esa línea: ganancias garantizadas y datos bancarios provocan bloqueos y reportes."),
    "threatening_content": ("Amenaza legal o de exposición pública", "Da el hecho y el siguiente paso sin amenazar; la revisión de Meta rechaza amenazas de acciones legales o de exponer al cliente."),
    "template_carousel": ("Carrusel fuera de las reglas de tarjetas", "Las mismas partes en cada tarjeta: imagen o video con archivo de ejemplo, cuerpo de hasta 160 caracteres, los mismos botones (25 caracteres), de 2 a 10 tarjetas, categoría marketing."),
    "template_offer": ("Oferta por tiempo limitado fuera de las reglas", "Oferta de 16 caracteres, cuerpo de 600, código de 15, etiqueta URL de 25; categoría marketing, sin pie."),
    "consent_proof": ("Consentimiento sin registro donde la ley exige probarlo", "Guarda por cada consentimiento el número, la fecha, el origen, el alcance y cualquier baja: la prueba te corresponde."),
}

RULES_PT: dict[str, tuple[str, str]] = {
    "opt_in_missing": ("Envio sem consentimento registado", "Recolha um consentimento com data por número, com origem e categorias, antes de enviar."),
    "opt_out_missing": ("Sem forma de cancelar", "Adicione um botão ou palavra de saída e ligue-o a um fluxo real de cancelamento."),
    "freeform_outside_window": ("Mensagem livre fora da janela de 24 horas", "Use um modelo aprovado para reabrir a conversa ou espere que a pessoa escreva."),
    "payment_data": ("Identificadores sensíveis", "Nunca peça número de cartão, conta ou documento no chat: use uma página de pagamento."),
    "prohibited_vertical": ("Produtos ou serviços proibidos", "Retire esses produtos do chat e do catálogo: a política proíbe-os em qualquer país."),
    "political_use": ("Uso político", "Não envie conteúdo político ou eleitoral sem autorização da Meta e revisão legal."),
    "regulated_verticals": ("Setor regulado", "Verifique país, idade e autorização da Meta antes de falar deste produto."),
    "template_purpose": ("Finalidade do modelo", "Cada modelo serve um uso: separe campanha, transação e atendimento."),
    "escalation_missing": ("Sem passagem para uma pessoa", "Adicione um caminho claro para uma pessoa (botão, telefone, e-mail) na janela de 24 horas."),
    "id_data": ("Documentos de identidade", "Retire a recolha de documentos do chat ou use um sistema verificado."),
    "privacy_policy": ("Falta a política de privacidade", "Publique uma política de privacidade acessível e ligue-a no perfil e nas mensagens."),
    "data_reuse": ("Dados usados fora do chat", "Use os dados do fio apenas para atender essa pessoa, salvo base legal clara."),
    "health_data": ("Dados de saúde no chat", "Tire o detalhe clínico do chat e recolha só o que uma marcação precisa."),
    "cross_customer": ("Dados partilhados entre clientes", "Nunca reenvie o conteúdo de uma conversa para outro cliente."),
    "impersonation": ("Impersonação", "Apresente-se com a sua marca real e retire qualquer referência a outra empresa."),
    "deceptive_copy": ("Texto enganador", "Retire promessas que não pode cumprir e urgências falsas."),
    "offensive_content": ("Conteúdo ofensivo", "Retire esse texto: uma denúncia basta para abrir revisão."),
    "discrimination": ("Discriminação", "Retire qualquer segmentação ou preferência baseada em característica pessoal."),
    "news_page": ("Editor de notícias", "Registe a página como News Page na Meta antes de difundir notícias."),
    "profile_contact": ("Perfil da empresa incompleto", "Preencha site, e-mail e endereço no perfil: é o que a Meta verifica."),
    "bulk_risk": ("Envio em massa", "Reduza o volume, segmente por consentimento e acompanhe os bloqueios."),
    "unofficial_client": ("Método de envio não oficial", "Use a API Cloud ou a app oficial: clientes não oficiais levam ao bloqueio do número."),
    "quality_signals": ("Saúde da conta", "Trate bloqueios e denúncias: baixam a classificação de qualidade e o limite de envio."),
    "template_variables": ("Variáveis do modelo", "Use parâmetros numerados, com exemplo em cada um e sem chaves vazias."),
    "template_limits": ("Limites do modelo", "Respeite os limites de comprimento e de botões da Meta."),
    "template_category": ("Categoria do modelo", "Declare a categoria que a Meta vai aplicar, ou será reclassificado e cobrado de outra forma."),
    "template_status": ("Estado do modelo", "Um modelo em pausa por qualidade precisa de menos bloqueios; um desativado tem de ser criado de novo."),
    "template_format": ("Formatação do modelo", "Retire adornos e maiúsculas aos gritos do texto."),
    "template_links": ("Ligações do modelo", "Use um domínio reconhecido: encurtadores fazem o modelo ser recusado."),
    "template_duplicate": ("Modelos duplicados", "Junte os modelos que dizem o mesmo: duplicados são recusados."),
    "template_samples": ("Exemplos do modelo", "Dê um exemplo realista para cada variável, nunca texto vazio."),
    "template_opt_out_hint": ("Botão de saída", "Adicione um botão ou rodapé de saída nos modelos de marketing."),
    "commerce_terms": ("Venda sem condições claras", "Antes do pagamento, indique preço e moeda, prazo de entrega e devoluções."),
    "commerce_prohibited": ("Produtos não vendáveis", "Retire do catálogo falsificações, animais vivos, produtos roubados ou recolhidos."),
    "opt_in_best_practice": ("Consentimento sem categorias", "Registe as categorias aceites e explique como parar apenas uma."),
    "legal_gating": ("Sem controlo de idade nem país", "Adicione verificação de idade antes do produto e declare os países."),
    "template_purpose_drift": ("Um modelo, dois usos", "Separe a campanha do atendimento: a Meta aprova um modelo para um uso concreto."),
    "template_utility_specific": ("Modelo utility sem transação", "Nomeie o pedido, o valor ou a data, ou será reclassificado como marketing."),
    "spam_fraud": ("Mensagem fraudulenta", "Apague essa linha: retornos garantidos e dados bancários geram bloqueios e denúncias."),
    "threatening_content": ("Ameaça judicial ou de exposição", "Diga o fato e o próximo passo sem ameaça; a revisão da Meta rejeita ameaças de ação judicial ou de expor o cliente."),
    "template_carousel": ("Carrossel fora das regras dos cartões", "As mesmas partes em cada cartão: imagem ou vídeo com arquivo de exemplo, corpo de até 160 caracteres, os mesmos botões (25 caracteres), de 2 a 10 cartões, categoria marketing."),
    "template_offer": ("Oferta por tempo limitado fora das regras", "Oferta de 16 caracteres, corpo de 600, código de 15, rótulo de URL de 25; categoria marketing, sem rodapé."),
    "consent_proof": ("Consentimento sem registro onde a lei exige prova", "Guarde para cada consentimento o número, a data, a origem, o escopo e qualquer revogação: o ônus da prova é seu."),
}


SEVERITY_DE = {"critical": "kritisch", "high": "hoch", "medium": "mittel", "low": "niedrig"}
SEVERITY_TR = {"critical": "kritik", "high": "yüksek", "medium": "orta", "low": "düşük"}

RISK_DE = {
    "critical": "Sperrrisiko: behebe die kritischen Punkte vor dem nächsten Versand",
    "high": "Erhöhtes Risiko: es werden Richtlinienklauseln verletzt",
    "medium": "Prüfen: Lücken, die eine Prüfung bemängeln würde",
    "low": "Keine blockierenden Befunde in diesem Durchlauf",
    "none": "Keine Befunde. Nichts in dieser Datei löst die geprüften Regeln aus",
}
RISK_TR = {
    "critical": "Kısıtlama riski: bir sonraki gönderimden önce kritik maddeleri düzelt",
    "high": "Yüksek risk: politika maddeleri ihlal ediliyor",
    "medium": "İnceleme gerekli: bir denetçinin soracağı boşluklar",
    "low": "Bu taramada engelleyici bulgu yok",
    "none": "Bulgu yok. Bu dosyada denetlediğimiz kuralları tetikleyen bir şey yok",
}

UI_DE = {
    "title": "WhatsApp-Richtlinienprüfung",
    "score": "Punkte",
    "grade": "Note",
    "where": "Wo",
    "found": "Was gefunden wurde",
    "policy": "Wortlaut der Richtlinie",
    "fix": "Korrektur",
    "note": "Hinweis",
    "templates": "Prognose zur Vorlagenprüfung",
    "template": "Vorlage",
    "declared": "Angegebene Kategorie",
    "predicted": "Wahrscheinliche Kategorie laut Meta",
    "verdict": "Ergebnis",
    "pass": "Sollte durchgehen",
    "warn": "Überarbeiten",
    "fail": "Wird wahrscheinlich abgelehnt",
    "no_findings": "Keine Befunde",
    "more_findings": "{n} weitere Befunde sind hier nicht gedruckt; die JSON- und HTML-Berichte listen alle auf.",
    "quiz_link": "Keine Bot-Datei? Beantworten Sie 15 Fragen und erhalten Sie denselben Bericht",
    "editor_link": "Vorlagen-Editor: schreiben und dabei Telefonansicht und Metas Prognose sehen",
    "summary_doc": "Zusammenfassung der Meta-Dokumentation",
    "traffic": "Traffic",
    "disclaimer": (
        "Das ist eine Lesart der veröffentlichten Richtlinie, keine Entscheidung von Meta. Das Werkzeug "
        "sieht weder dein Konto noch deine Qualitätsbewertung noch den Vorlagenverlauf. Wir sind weder "
        "mit Meta verbunden noch von Meta geprüft."
    ),
    "paste": 'Spec, Vorlagen oder Text einfügen',
    "upload": 'Datei hochladen',
    "check": 'Prüfen',
    "download_pdf": 'PDF herunterladen',
    "download_json": 'JSON herunterladen',
    "fix_button": 'Beheben, was behebbar ist',
    "appeal": 'Einspruch schreiben',
    "findings": 'Befunde',
    "sample": 'Beispiel laden',
    "copy": 'Kopieren',
    "appeal_title": 'Einspruchsschreiben',
    "number": 'Gesperrte Nummer',
    "waba": 'WABA-ID',
    "email": 'Kontakt-E-Mail',
    "restricted_on": 'Gesperrt am',
    "reason": 'Von Meta genannter Grund',
    "clear": 'Leeren',
    "risk": 'Risikorichtung (Modell, kein Meta-Urteil)',
    "upload_hint": 'JSON, JSONL, CSV oder Text. Die Datei wird im Browser gelesen, nichts wird hochgeladen.',
    "empty": 'Noch nichts zu prüfen. Etwas einfügen oder das Beispiel laden.',
}
UI_TR = {
    "title": "WhatsApp politika denetimi",
    "score": "Puan",
    "grade": "Not",
    "where": "Nerede",
    "found": "Bulunan",
    "policy": "Politika metni",
    "fix": "Düzeltme",
    "note": "Not",
    "templates": "Şablon inceleme tahmini",
    "template": "Şablon",
    "declared": "Bildirilen kategori",
    "predicted": "Meta'nın muhtemel kategorisi",
    "verdict": "Sonuç",
    "pass": "Geçmesi beklenir",
    "warn": "Düzeltilmeli",
    "fail": "Muhtemelen reddedilir",
    "no_findings": "Bulgu yok",
    "more_findings": "Burada basılmayan {n} bulgu daha var; JSON ve HTML raporları hepsini listeler.",
    "quiz_link": "Bot dosyanız yok mu? 15 soruyu yanıtlayın, aynı raporu alın",
    "editor_link": "Şablon düzenleyici: yazarken telefonu ve Meta tahminini görün",
    "summary_doc": "Meta belgelerinin özeti",
    "traffic": "Trafik",
    "disclaimer": (
        "Bu, yayımlanmış politikanın bir okumasıdır, Meta kararı değildir. Araç hesabınızı, kalite "
        "puanınızı ve şablon geçmişinizi görmez. Meta ile bağlantılı değiliz ve Meta tarafından "
        "onaylanmadık."
    ),
    "paste": 'Spec, şablon veya metni yapıştır',
    "upload": 'Dosya yükle',
    "check": 'Denetle',
    "download_pdf": 'PDF indir',
    "download_json": 'JSON indir',
    "fix_button": 'Düzeltilebileni düzelt',
    "appeal": 'İtiraz mektubunu yaz',
    "findings": 'Bulgular',
    "sample": 'Örneği yükle',
    "copy": 'Kopyala',
    "appeal_title": 'İtiraz mektubu',
    "number": 'Kısıtlı numara',
    "waba": 'WABA kimliği',
    "email": 'İletişim e-postası',
    "restricted_on": 'Kısıtlama tarihi',
    "reason": "Meta'nın verdiği gerekçe",
    "clear": 'Temizle',
    "risk": 'Risk yönü (model, Meta kararı değil)',
    "upload_hint": 'JSON, JSONL, CSV veya düz metin. Dosya tarayıcıda okunur, hiçbir yere yüklenmez.',
    "empty": 'Henüz denetlenecek bir şey yok. Bir şey yapıştır veya örneği yükle.',
}

RULES_DE: dict[str, tuple[str, str]] = {
    "opt_in_missing": ("Versand ohne belegte Einwilligung", "Erfasse pro Nummer eine Einwilligung mit Zeitpunkt, Quelle und Kategorien, bevor du sendest."),
    "opt_out_missing": ("Kein Weg zum Abbestellen", "Füge eine Stopp-Schaltfläche oder ein Stopp-Wort hinzu und verbinde es mit einem echten Abmeldeablauf."),
    "freeform_outside_window": ("Freitext außerhalb des 24-Stunden-Fensters", "Nutze eine genehmigte Vorlage, um das Gespräch neu zu öffnen, oder warte auf die Person."),
    "payment_data": ("Sensible Kennungen", "Frage niemals Karten-, Konto- oder Ausweisnummern im Chat ab: nutze eine Zahlungsseite."),
    "prohibited_vertical": ("Verbotene Waren und Dienste", "Nimm diese Produkte aus Chat und Katalog: die Richtlinie verbietet sie in jedem Land."),
    "political_use": ("Politische Nutzung", "Sende keine politischen oder Wahlkampfinhalte ohne Meta-Erlaubnis und rechtliche Prüfung."),
    "regulated_verticals": ("Regulierter Bereich", "Prüfe Land, Alter und Meta-Erlaubnis, bevor du über dieses Produkt sprichst."),
    "template_purpose": ("Zweck der Vorlage", "Eine Vorlage, ein Zweck: trenne Kampagne, Transaktion und Service."),
    "escalation_missing": ("Kein Weg zum Menschen", "Baue einen klaren Weg zu einer Person ein (Schaltfläche, Telefon, E-Mail) im 24-Stunden-Fenster."),
    "id_data": ("Ausweisdokumente erfasst", "Entferne die Ausweisabfrage aus dem Chat oder nutze ein geprüftes System."),
    "privacy_policy": ("Datenschutzerklärung fehlt", "Veröffentliche eine erreichbare Datenschutzerklärung und verlinke sie im Profil und in Nachrichten."),
    "data_reuse": ("Daten außerhalb des Chats genutzt", "Nutze Daten aus dem Verlauf nur für diese Person, außer es gibt eine klare Rechtsgrundlage."),
    "health_data": ("Gesundheitsdaten im Chat", "Halte klinische Details aus dem Chat und erfasse nur, was ein Termin braucht."),
    "cross_customer": ("Daten zwischen Kunden geteilt", "Leite niemals Gesprächsinhalte an andere Kunden weiter."),
    "impersonation": ("Identitätstäuschung", "Tritt unter deiner echten Marke auf und entferne jeden Bezug zu einem anderen Unternehmen."),
    "deceptive_copy": ("Irreführender Text", "Entferne Versprechen, die du nicht halten kannst, und falsche Eile."),
    "offensive_content": ("Anstößiger Inhalt", "Nimm die Stelle heraus: eine Meldung genügt für eine Prüfung."),
    "discrimination": ("Diskriminierung", "Entferne jede Ausrichtung oder Vorliebe wegen eines persönlichen Merkmals."),
    "news_page": ("Nachrichtenangebot", "Registriere die Seite als News Page bei Meta, bevor du Nachrichten versendest."),
    "profile_contact": ("Firmenprofil unvollständig", "Trage Website, E-Mail und Adresse im Profil ein: das prüft Meta zuerst."),
    "bulk_risk": ("Massenversand", "Senke das Volumen, segmentiere nach Einwilligung und beobachte Blockierungen."),
    "unofficial_client": ("Nicht offizieller Versandweg", "Nutze die Cloud API oder die offizielle App: inoffizielle Clients führen zur Sperre."),
    "quality_signals": ("Kontozustand", "Kümmere dich um Blockierungen und Meldungen: sie senken Qualität und Sendelimit."),
    "template_variables": ("Platzhalter der Vorlage", "Nutze nummerierte Parameter mit Beispiel und ohne leere Klammern."),
    "template_limits": ("Grenzen der Vorlage", "Halte Längen- und Schaltflächengrenzen von Meta ein."),
    "template_category": ("Kategorie der Vorlage", "Gib die Kategorie an, die Meta anwendet, sonst wird sie umgestuft und anders berechnet."),
    "template_status": ("Status der Vorlage", "Eine wegen Qualität pausierte Vorlage braucht weniger Blockierungen; eine deaktivierte muss neu erstellt werden."),
    "template_format": ("Formatierung der Vorlage", "Entferne Schmuckzeichen und durchgehende Großschreibung."),
    "template_links": ("Links in der Vorlage", "Nutze eine bekannte Domain: Kurzlinks führen zur Ablehnung."),
    "template_duplicate": ("Doppelte Vorlagen", "Fasse Vorlagen mit gleichem Inhalt zusammen: Doppelte werden abgelehnt."),
    "template_samples": ("Beispiele der Vorlage", "Gib für jede Variable ein realistisches Beispiel, nie leeren Text."),
    "template_opt_out_hint": ("Stopp-Schaltfläche", "Füge Marketingvorlagen eine Stopp-Schaltfläche oder Fußzeile hinzu."),
    "commerce_terms": ("Verkauf ohne klare Bedingungen", "Nenne vor der Zahlung Preis und Währung, Lieferzeit und Rückgabebedingungen."),
    "commerce_prohibited": ("Nicht verkäufliche Waren", "Entferne Fälschungen, lebende Tiere, gestohlene oder zurückgerufene Waren aus dem Katalog."),
    "opt_in_best_practice": ("Einwilligung ohne Kategorien", "Erfasse die zugesagten Kategorien und erkläre, wie man nur eine beendet."),
    "legal_gating": ("Keine Alters- oder Länderprüfung", "Baue eine Altersprüfung vor das Produkt und gib die Länder an."),
    "template_purpose_drift": ("Eine Vorlage, zwei Zwecke", "Trenne Kampagne und Service: Meta genehmigt eine Vorlage für einen Zweck."),
    "template_utility_specific": ("Utility-Vorlage ohne Vorgang", "Nenne Bestellnummer, Betrag oder Datum, sonst wird sie als Marketing eingestuft."),
    "spam_fraud": ("Betrügerische Nachricht", "Lösche diese Zeile: Gewinnversprechen und Kontodaten führen zu Blockierungen und Meldungen."),
    "threatening_content": ("Drohung mit Klage oder Bloßstellung", "Nenne Tatsache und nächsten Schritt ohne Drohung; Metas Prüfung lehnt Drohungen mit rechtlichen Schritten oder öffentlicher Bloßstellung ab."),
    "template_carousel": ("Karussell verstößt gegen die Kartenregeln", "Jede Karte mit denselben Teilen: Bild oder Video mit Beispieldatei, Kartentext bis 160 Zeichen, dieselben Schaltflächen (25 Zeichen), 2 bis 10 Karten, Kategorie Marketing."),
    "template_offer": ("Zeitlich begrenztes Angebot verstößt gegen die Regeln", "Angebotszeile 16 Zeichen, Text 600, Code 15, URL-Beschriftung 25; Kategorie Marketing, keine Fußzeile."),
    "consent_proof": ("Einwilligung ohne Nachweis, wo das Gesetz ihn verlangt", "Speichere zu jeder Einwilligung Nummer, Datum, Quelle, Umfang und jeden Widerruf: die Beweislast liegt bei dir."),
}

RULES_TR: dict[str, tuple[str, str]] = {
    "opt_in_missing": ("Kayıtlı izin olmadan gönderim", "Göndermeden önce her numara için zaman damgalı, kaynaklı ve kategorili izin topla."),
    "opt_out_missing": ("Çıkış yolu yok", "Bir durdur düğmesi veya kelimesi ekle ve gerçek bir çıkış akışına bağla."),
    "freeform_outside_window": ("24 saat penceresi dışında serbest mesaj", "Konuşmayı yeniden açmak için onaylı şablon kullan ya da kişinin yazmasını bekle."),
    "payment_data": ("Hassas bilgiler", "Sohbette kart, hesap veya kimlik numarası istemeyin: ödeme sayfası kullanın."),
    "prohibited_vertical": ("Yasak ürün ve hizmetler", "Bu ürünleri sohbetten ve katalogdan çıkarın: politika her ülkede yasaklıyor."),
    "political_use": ("Siyasi kullanım", "Meta izni ve hukuki kontrol olmadan siyasi veya seçim içeriği göndermeyin."),
    "regulated_verticals": ("Düzenlenmiş sektör", "Bu üründen söz etmeden önce ülkeyi, yaşı ve Meta iznini kontrol edin."),
    "template_purpose": ("Şablonun amacı", "Bir şablon tek amaç içindir: kampanya, işlem ve destek ayrı olsun."),
    "escalation_missing": ("İnsana geçiş yok", "24 saat penceresi içinde insana ulaşan net bir yol ekleyin (düğme, telefon, e-posta)."),
    "id_data": ("Kimlik belgesi toplanıyor", "Kimlik toplamayı sohbetten çıkarın veya doğrulanmış bir sistem kullanın."),
    "privacy_policy": ("Gizlilik politikası yok", "Erişilebilir bir gizlilik politikası yayınlayın ve profille mesajlarda bağlantı verin."),
    "data_reuse": ("Veri sohbet dışında kullanılıyor", "Sohbet verisini yalnızca o kişiye hizmet için kullanın; açık hukuki dayanak yoksa aktarmayın."),
    "health_data": ("Sohbette sağlık verisi", "Klinik ayrıntıyı sohbetten çıkarın, yalnızca randevu için gerekeni toplayın."),
    "cross_customer": ("Müşteriler arası veri paylaşımı", "Bir görüşmenin içeriğini asla başka müşteriye iletmeyin."),
    "impersonation": ("Kimlik taklidi", "Gerçek markanızla görünün ve başka şirkete dair her göndermeyi kaldırın."),
    "deceptive_copy": ("Yanıltıcı metin", "Tutamayacağınız vaatleri ve sahte aciliyeti kaldırın."),
    "offensive_content": ("Saldırgan içerik", "O bölümü çıkarın: tek bir şikayet inceleme başlatmaya yeter."),
    "discrimination": ("Ayrımcılık", "Kişisel özelliğe dayalı hedefleme veya tercihi kaldırın."),
    "news_page": ("Haber yayıncısı", "Haber göndermeden önce sayfayı Meta'da News Page olarak kaydedin."),
    "profile_contact": ("İşletme profili eksik", "Profile site, e-posta ve adres ekleyin: Meta önce bunu kontrol eder."),
    "bulk_risk": ("Toplu gönderim", "Hacmi düşürün, izne göre bölümleyin ve engellemeleri izleyin."),
    "unofficial_client": ("Resmi olmayan gönderim", "Cloud API veya resmi uygulamayı kullanın: resmi olmayan istemciler numarayı bloke ettirir."),
    "quality_signals": ("Hesap sağlığı", "Engelleme ve şikayetlerle ilgilenin: kalite puanını ve gönderim limitini düşürürler."),
    "template_variables": ("Şablon değişkenleri", "Numaralı parametreler kullanın, her birine örnek verin, boş süslü parantez bırakmayın."),
    "template_limits": ("Şablon sınırları", "Meta'nın uzunluk ve düğme sınırlarına uyun."),
    "template_category": ("Şablon kategorisi", "Meta'nın uygulayacağı kategoriyi bildirin, yoksa yeniden sınıflanır ve farklı ücretlenir."),
    "template_status": ("Şablon durumu", "Kalite nedeniyle duraklatılan şablon daha az engelleme ister; devre dışı olan yeniden oluşturulmalı."),
    "template_format": ("Şablon biçimi", "Süs karakterleri ve tümü büyük yazımı metinden çıkarın."),
    "template_links": ("Şablon bağlantıları", "Bilinen bir alan adı kullanın: kısaltıcılar şablonu reddettirir."),
    "template_duplicate": ("Yinelenen şablonlar", "Aynı şeyi söyleyen şablonları birleştirin: yinelenenler reddedilir."),
    "template_samples": ("Şablon örnekleri", "Her değişken için gerçekçi bir örnek verin, boş metin olmasın."),
    "template_opt_out_hint": ("Durdur düğmesi", "Pazarlama şablonlarına durdur düğmesi veya alt bilgi ekleyin."),
    "commerce_terms": ("Koşulları belirsiz satış", "Ödemeden önce fiyat ve para birimi, teslim süresi ve iade koşullarını yazın."),
    "commerce_prohibited": ("Satılamaz ürünler", "Taklit, canlı hayvan, çalıntı veya geri çağrılmış ürünleri katalogdan çıkarın."),
    "opt_in_best_practice": ("Kategorisiz izin", "Kabul edilen kategorileri kaydedin ve yalnızca birini nasıl durduracağını anlatın."),
    "legal_gating": ("Yaş ve ülke kontrolü yok", "Üründen önce yaş doğrulaması ekleyin ve hedef ülkeleri belirtin."),
    "template_purpose_drift": ("Bir şablon, iki amaç", "Kampanyayı destekten ayırın: Meta şablonu tek amaç için onaylar."),
    "template_utility_specific": ("İşlemsiz utility şablonu", "Sipariş numarası, tutar veya tarih yazın; yoksa pazarlama olarak sınıflanır."),
    "spam_fraud": ("Dolandırıcılık mesajı", "O satırı silin: garantili kazanç ve banka bilgisi istemek engelleme ve şikayet getirir."),
    "threatening_content": ("Dava veya teşhir tehdidi", "Tehdit etmeden durumu ve sonraki adımı yazın; Meta'nın incelemesi dava veya teşhir tehdidini reddeder."),
    "template_carousel": ("Kart kurallarına uymayan karusel", "Her kartta aynı parçalar: örnek dosyalı resim ya da video, en fazla 160 karakterlik gövde, aynı düğmeler (25 karakter), 2 ile 10 kart, pazarlama kategorisi."),
    "template_offer": ("Kurallara uymayan sınırlı süreli teklif", "Teklif satırı 16, gövde 600, kod 15, URL etiketi 25 karakter; pazarlama kategorisi, alt bilgi yok."),
    "consent_proof": ("Kanıtın zorunlu olduğu ülkede kayıtsız onay", "Her onay için numarayı, tarihi, kaynağı, kapsamı ve geri çekmeyi saklayın: ispat yükü sizdedir."),
}


# --------------------------------------------------------------------------
# Dispatch: one entry point per table, keyed by language.
# --------------------------------------------------------------------------

LANGS = ("en", "ar", "fr", "es", "pt", "de", "tr")
LANG_NAMES = {
    "en": "English",
    "ar": "العربية",
    "fr": "Français",
    "es": "Español",
    "pt": "Português",
    "de": "Deutsch",
    "tr": "Türkçe",
}
RTL = ("ar",)

UI_EN: dict[str, str] = {
    "title": 'WhatsApp policy check',
    "score": 'Score',
    "grade": 'Grade',
    "where": 'Where',
    "found": 'Found',
    "policy": 'Policy text',
    "fix": 'Fix',
    "fix_button": 'Fix what can be fixed',
    "note": 'Note',
    "templates": 'Template review forecast',
    "template": 'Template',
    "declared": 'Declared category',
    "predicted": 'Predicted category',
    "verdict": 'Verdict',
    "pass": 'Should pass',
    "warn": 'Needs changes',
    "fail": 'Likely rejected',
    "no_findings": 'No findings',
    "more_findings": "{n} more findings are not printed here; the JSON and HTML reports list them all.",
    "quiz_link": "No bot file? Answer 15 questions and get the same report",
    "editor_link": "Template editor: write it, see it on a phone and see Meta's likely review as you type",
    "summary_doc": 'Summary of Meta docs',
    "traffic": 'Traffic read',
    "disclaimer": 'This is a reading of published policy, not a Meta decision. It cannot see your account, your quality rating or your template history. Not affiliated with or endorsed by Meta.',
    "paste": 'Paste your bot spec, templates or message copy',
    "upload": 'Upload a file',
    "check": 'Check it',
    "download_pdf": 'Download PDF',
    "download_json": 'Download JSON',
    "appeal": 'Write the appeal letter',
    "findings": 'Findings',
    "sample": 'Load the sample',
    "copy": 'Copy',
    "appeal_title": 'Appeal letter',
    "number": 'Restricted number',
    "waba": 'WABA ID',
    "email": 'Contact email',
    "restricted_on": 'Restricted on',
    "reason": 'Reason Meta gave',
    "clear": 'Clear',
    "risk": 'Risk direction (model, not a Meta verdict)',
    "upload_hint": 'JSON, JSONL, CSV or plain text. Nothing is uploaded anywhere: the file is read in your browser.',
    "empty": 'Nothing to check yet. Paste something or load the sample.',
}

UI_BY_LANG = {"en": UI_EN, "ar": UI_AR, "fr": UI_FR, "es": UI_ES, "pt": UI_PT, "de": UI_DE, "tr": UI_TR}
RISK_BY_LANG = {"en": {}, "ar": RISK_AR, "fr": RISK_FR, "es": RISK_ES, "pt": RISK_PT, "de": RISK_DE, "tr": RISK_TR}
SEVERITY_BY_LANG = {
    "en": {},
    "ar": SEVERITY_AR,
    "fr": SEVERITY_FR,
    "es": SEVERITY_ES,
    "pt": SEVERITY_PT,
    "de": SEVERITY_DE,
    "tr": SEVERITY_TR,
}
RULES_BY_LANG = {
    "en": {},
    "ar": RULES_AR,
    "fr": RULES_FR,
    "es": RULES_ES,
    "pt": RULES_PT,
    "de": RULES_DE,
    "tr": RULES_TR,
}


def _norm(lang: str) -> str:
    code = (lang or "en").lower().split("-")[0]
    return code if code in LANGS else "en"


def ui(key: str, lang: str = "en", english: str | None = None) -> str:
    """A UI string in the requested language, or the English one."""
    text = UI_BY_LANG.get(_norm(lang), {}).get(key)
    return text if text is not None else (english if english is not None else key)


def risk_line(severity: str, lang: str = "en", english: str | None = None) -> str:
    text = RISK_BY_LANG.get(_norm(lang), {}).get(severity)
    return text if text is not None else (english or severity)


def severity_label(severity: str, lang: str = "en", english: str | None = None) -> str:
    text = SEVERITY_BY_LANG.get(_norm(lang), {}).get(severity)
    return text if text is not None else (english or severity)


def rule_text(rule_id: str, title: str, fix: str, lang: str = "en") -> tuple[str, str]:
    """The short title and fix for a rule in this language.

    The English detail in the report stays as it is: it carries the specifics
    (which line, which code) and is the wording the catalogue documents.
    """
    return RULES_BY_LANG.get(_norm(lang), {}).get(rule_id, (title, fix))
