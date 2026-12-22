"""The letter to send Meta when a number is already restricted.

The policy page ends with "Steps to Take if Your Account is Suspended or
Terminated", which is a link to an appeal form and nothing else. A business that
gets there needs two things the form does not give it: the list of what Meta
objected to, in Meta's own clause language, and a plain account of what changed.
Both are already in the check result, so the letter is built from it rather than
written from scratch by someone in a panic at midnight.

Written in seven languages (LETTER_LANGS); anything else falls back to English.
The Arabic letter is in Modern Standard Arabic, because it goes to a reviewer.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import i18n, policy, report
from .engine import Result

LETTER_LANGS = ("en", "ar", "fr", "es", "pt", "de", "tr")


@dataclass
class AppealDetails:
    number: str = ""
    waba_id: str = ""
    business: str = ""
    contact_email: str = ""
    restricted_on: str = ""
    restriction_reason: str = ""
    channel: str = "cloud_api"
    notes: list[str] = field(default_factory=list)


_TEXT = {
    "en": {
        "title": "Appeal for review of a restricted WhatsApp Business number",
        "to": "To: Meta Platforms, WhatsApp Business Support",
        "subject": "Subject: Appeal and request for review of {number}",
        "who": "Business: {business}",
        "waba": "WhatsApp Business Account ID: {waba}",
        "contact": "Contact: {contact}",
        "restricted": "Restricted on: {date}",
        "reason": "Reason given: {reason}",
        "opening": (
            "We are writing to ask for a review of the restriction on our WhatsApp Business number "
            "{number}. We have read the WhatsApp Business Messaging Policy and the WhatsApp Messaging "
            "Guidelines, and we checked our own flows, templates and message logs against them before "
            "writing this."
        ),
        "found_title": "What we checked and what we found",
        "found_body": (
            "We ran every message flow, template and send log we have through a check against the "
            "published policy: {rules} rules, each tied to a clause. It reported {total} finding(s): "
            "{critical} critical, {high} high, {medium} medium, {low} low."
        ),
        "changes_title": "What we changed",
        "changes_empty": "No blocking findings were left in our own check.",
        "pending_title": "What we are fixing now",
        "pending_note": "Our check still shows the items below. We are fixing them and will not resume the sends they concern until they are closed:",
        "commit_title": "What we commit to",
        "commit": (
            "1. Every outbound campaign runs only to numbers with a recorded opt-in: the number, the "
            "date, the page or message where consent was given, and the exact wording.\n"
            "2. Every marketing template carries a stop instruction, and an opt-out is honoured on the "
            "next send, not the one after.\n"
            "3. Outside the 24-hour customer service window we send approved templates only.\n"
            "4. A person can reach a human in every automated flow, by chat transfer, phone or email.\n"
            "5. We collect no card numbers, identity documents or health details in chat.\n"
            "6. We keep the policy check in our release process, so a flow that breaks a clause cannot "
            "ship."
        ),
        "ask": (
            "We are asking for the restriction to be lifted, or for a review with a specific list of "
            "what still needs to change. We will answer any question about the flows, the consent "
            "records or the message logs, and we can provide them per number on request."
        ),
        "sign": "Kind regards,\n{business}\n{contact}",
        "appendix": "Appendix: findings from our check",
        "appendix_row": "| {severity} | {title} | {clause} | {fix} |",
        "appendix_head": "| Severity | Finding | Clause | Places |",
        "footer": (
            "Prepared with wa-policy-check {version}, which reads the published policy and our own "
            "logs. It is our own account of what changed; it is not a Meta decision and does not "
            "guarantee an outcome."
        ),
        "link": "Appeal channel: {url}",
    },
    "ar": {
        "title": "طلب مراجعة تقييد رقم واتساب للأعمال",
        "to": "إلى: Meta Platforms، فريق دعم WhatsApp Business",
        "subject": "الموضوع: طلب مراجعة الرقم {number}",
        "who": "اسم النشاط: {business}",
        "waba": "معرّف حساب WhatsApp Business: {waba}",
        "contact": "للتواصل: {contact}",
        "restricted": "تاريخ التقييد: {date}",
        "reason": "السبب المذكور: {reason}",
        "opening": (
            "نكتب إليكم لطلب مراجعة التقييد المفروض على رقم واتساب للأعمال {number}. اطّلعنا على "
            "سياسة WhatsApp Business Messaging Policy وإرشادات WhatsApp Messaging Guidelines، "
            "وراجعنا مسارات المحادثة والقوالب وسجلات الرسائل لدينا في ضوئها قبل كتابة هذا الطلب."
        ),
        "found_title": "ما راجعناه وما وجدناه",
        "found_body": (
            "أجرينا فحصًا لجميع مسارات المحادثة والقوالب وسجلات الإرسال لدينا مقابل السياسة المنشورة، "
            "باستخدام {rules} قاعدة ترتبط كل منها ببند محدد. وأظهر الفحص {total} ملاحظة: {critical} "
            "حرجة، و{high} عالية، و{medium} متوسطة، و{low} منخفضة."
        ),
        "changes_title": "ما غيّرناه",
        "changes_empty": "لم يتبقَّ في فحصنا أي ملاحظة حرجة أو عالية الخطورة.",
        "pending_title": "ما نعمل على إصلاحه الآن",
        "pending_note": (
            "ما زال فحصنا يُظهر البنود التالية، ونعمل على إصلاحها، ولن نستأنف الإرسال المرتبط بها "
            "قبل إغلاقها:"
        ),
        "commit_title": "ما نلتزم به",
        "commit": (
            "1. لا تُرسَل أي حملة إلا إلى أرقام لدينا موافقة مسجّلة منها: الرقم، والتاريخ، والصفحة أو "
            "الرسالة التي أُخذت فيها الموافقة، ونصّها.\n"
            "2. يتضمّن كل قالب تسويقي وسيلة لإيقاف الرسائل، ويُنفَّذ طلب الإيقاف قبل الإرسال التالي.\n"
            "3. خارج نافذة خدمة العملاء البالغة 24 ساعة لا نرسل إلا قوالب معتمدة.\n"
            "4. يستطيع العميل الوصول إلى موظف في كل مسار آلي، عبر التحويل في المحادثة أو الهاتف أو "
            "البريد الإلكتروني.\n"
            "5. لا نطلب في المحادثة أرقام بطاقات الدفع ولا وثائق الهوية ولا البيانات الصحية.\n"
            "6. أصبح هذا الفحص جزءًا من خطوات الإطلاق لدينا، فلا يُنشر أي مسار يخالف بندًا من السياسة."
        ),
        "ask": (
            "نطلب رفع التقييد، أو مراجعة مصحوبة بقائمة محددة بما لا يزال بحاجة إلى تعديل. ونحن على "
            "استعداد للإجابة عن أي سؤال حول مسارات المحادثة أو سجلات الموافقة أو سجلات الرسائل، "
            "وتقديمها لكل رقم عند الطلب."
        ),
        "sign": "مع خالص التحية،\n{business}\n{contact}",
        "appendix": "ملحق: نتائج الفحص",
        "appendix_row": "| {severity} | {title} | {clause} | {fix} |",
        "appendix_head": "| الخطورة | الملاحظة | البند | عدد المواضع |",
        "footer": (
            "أُعدّ هذا الطلب بأداة wa-policy-check {version} التي تقرأ السياسة المنشورة وسجلاتنا. "
            "وهو بياننا نحن عمّا تغيّر، وليس قرارًا من Meta ولا ضمانًا للنتيجة."
        ),
        "link": "قناة الاعتراض: {url}",
    },
}


def _t(lang: str) -> dict[str, str]:
    return _TEXT[lang if lang in LETTER_LANGS else "en"]


def _grouped(findings: list, lang: str) -> list[tuple]:
    """One line per rule, with how many places it fired: a reviewer reads the kinds of
    problem, and 3,000 identical rows would bury them."""
    order: list[str] = []
    groups: dict[str, list] = {}
    for finding in findings:
        if finding.rule_id not in groups:
            order.append(finding.rule_id)
            groups[finding.rule_id] = []
        groups[finding.rule_id].append(finding)
    out = []
    for rule_id in order:
        first = groups[rule_id][0]
        title, fix = i18n.rule_text(first.rule_id, first.title, first.fix, lang)
        if lang == "ar":
            # The Arabic rule wording is colloquial and written to the owner; a letter to a
            # reviewer names the finding in Meta's own (English) terms instead.
            title = first.title
        out.append((first, title, fix, len(groups[rule_id])))
    return out


def build(result: Result, details: AppealDetails, lang: str = "en") -> str:
    """The letter, as Markdown."""
    lang = lang if lang in LETTER_LANGS else "en"
    t = _t(lang)
    counts = result.counts
    appeal_url = policy.APPEAL_URLS.get(
        "business_app" if result.bot.channel == "business_app" else "platform",
        policy.APPEAL_URLS["platform"],
    )
    business = details.business or result.bot.business_name or "the business"
    lines: list[str] = []
    lines.append(f"# {t['title']}")
    lines.append("")
    lines.append(t["to"])
    lines.append("")
    lines.append(t["subject"].format(number=details.number or "(number)"))
    lines.append("")
    lines.append(t["who"].format(business=business))
    if details.waba_id:
        lines.append(t["waba"].format(waba=details.waba_id))
    if details.contact_email:
        lines.append(t["contact"].format(contact=details.contact_email))
    if details.restricted_on:
        lines.append(t["restricted"].format(date=details.restricted_on))
    if details.restriction_reason:
        lines.append(t["reason"].format(reason=details.restriction_reason))
    lines.append(t["link"].format(url=appeal_url))
    lines.append("")
    lines.append(t["opening"].format(number=details.number or "(number)"))
    lines.append("")
    lines.append(f"## {t['found_title']}")
    lines.append("")
    lines.append(
        t["found_body"].format(
            rules=result.rules_run,
            total=len(result.findings),
            critical=counts.get("critical", 0),
            high=counts.get("high", 0),
            medium=counts.get("medium", 0),
            low=counts.get("low", 0),
        )
    )
    lines.append("")
    lines.append(f"## {t['changes_title']}")
    lines.append("")
    blocking = _grouped([f for f in result.findings if f.severity in {"critical", "high"}], lang)
    if blocking:
        # The check still shows these, so the letter must not claim they were changed.
        lines[-2] = f"## {t['pending_title']}"
        lines.append(t["pending_note"])
        lines.append("")
        for finding, title, _fix, count in blocking:
            suffix = f" ({count}×)" if count > 1 else ""
            lines.append(f"- {title}{suffix} [{finding.clause_obj.section}]")
    else:
        lines.append(t["changes_empty"])
    lines.append("")
    lines.append(f"## {t['commit_title']}")
    lines.append("")
    lines.append(t["commit"])
    lines.append("")
    lines.append(t["ask"])
    lines.append("")
    lines.append(t["sign"].format(business=business, contact=details.contact_email or ""))
    lines.append("")
    lines.append(f"## {t['appendix']}")
    lines.append("")
    lines.append(t["appendix_head"])
    lines.append("| --- | --- | --- | --- |")
    for finding, title, fix, count in _grouped(result.findings, lang):
        clause = finding.clause_obj
        lines.append(
            t["appendix_row"].format(
                severity=i18n.severity_label(finding.severity, lang, finding.severity),
                title=title.replace("|", "/"),
                clause=f"[{clause.key}]({clause.link})",
                fix=str(count),
            )
        )
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(t["footer"].format(version=report.VERSION))
    return "\n".join(lines) + "\n"


def render_pdf(result: Result, details: AppealDetails, lang: str = "en") -> bytes:
    """The same letter as a PDF, on the same writer the report uses."""
    from . import pdf

    text = build(result, details, lang)
    rtl = lang in i18n.RTL
    doc = pdf.PDF()
    width = pdf.PAGE_W - 2 * pdf.MARGIN
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line:
            doc.space(6)
            continue
        if line.startswith("# "):
            doc.space(6)
            doc.paragraph(line[2:], 16, width, pdf.INK, 1.25, rtl)
        elif line.startswith("## "):
            doc.space(4)
            doc.paragraph(line[3:], 11.5, width, pdf.INK, 1.3, rtl)
        elif line.startswith("| ") or line.startswith("|---"):
            if set(line.replace("|", "").replace("-", "").strip()) == set():
                continue
            doc.paragraph(line.strip("|").replace(" | ", "  ·  "), 8.5, width, pdf.MUTED, 1.4, rtl)
        elif line.startswith("- "):
            doc.paragraph("• " + line[2:], 9.5, width, pdf.INK, 1.45, rtl)
        elif line == "---":
            doc.rule()
        else:
            doc.paragraph(line, 10, width, pdf.INK, 1.45, rtl)
    return doc.output()


_TEXT.update({
    "fr": {
        "title": "Demande de réexamen d'un numéro WhatsApp Business restreint",
        "to": "À : Meta Platforms, support WhatsApp Business",
        "subject": "Objet : demande de réexamen du numéro {number}",
        "who": "Entreprise : {business}",
        "waba": "Identifiant du compte WhatsApp Business : {waba}",
        "contact": "Contact : {contact}",
        "restricted": "Restreint le : {date}",
        "reason": "Motif indiqué : {reason}",
        "opening": (
            "Nous demandons le réexamen de la restriction de notre numéro WhatsApp Business {number}. "
            "Nous avons lu la politique de messagerie WhatsApp Business et les directives de messagerie, "
            "puis vérifié nos propres flux, modèles et journaux d'envoi avant de vous écrire."
        ),
        "found_title": "Ce que nous avons vérifié et trouvé",
        "found_body": (
            "Nous avons passé tous nos flux, modèles et journaux dans un contrôle fondé sur la politique "
            "publiée : {rules} règles, chacune liée à une clause. Résultat : {total} constat(s), "
            "{critical} critiques, {high} élevés, {medium} moyens, {low} faibles."
        ),
        "changes_title": "Ce que nous avons changé",
        "changes_empty": "Aucun constat bloquant ne restait dans notre propre contrôle.",
        "pending_title": "Ce que nous corrigeons maintenant",
        "pending_note": "Notre contrôle montre encore les points ci-dessous. Nous les corrigeons et ne reprendrons pas les envois concernés avant qu'ils soient réglés :",
        "commit_title": "Nos engagements",
        "commit": (
            "1. Toute campagne ne part que vers des numéros dont le consentement est enregistré : le "
            "numéro, la date, la page ou le message d'origine et le texte exact.\n"
            "2. Chaque modèle marketing contient une consigne d'arrêt, et un désabonnement est appliqué "
            "dès l'envoi suivant.\n"
            "3. Hors de la fenêtre de 24 heures, nous n'envoyons que des modèles approuvés.\n"
            "4. Une personne peut joindre un humain dans chaque flux automatique, par transfert, "
            "téléphone ou e-mail.\n"
            "5. Nous ne collectons aucun numéro de carte, document d'identité ou donnée de santé dans le chat.\n"
            "6. Le contrôle de politique fait partie de notre processus de publication."
        ),
        "ask": (
            "Nous demandons la levée de la restriction, ou un réexamen avec la liste précise de ce qui "
            "reste à changer. Nous répondrons à toute question sur les flux, les preuves de consentement "
            "ou les journaux, et pouvons les fournir numéro par numéro."
        ),
        "sign": "Cordialement,\n{business}\n{contact}",
        "appendix": "Annexe : constats de notre contrôle",
        "appendix_row": "| {severity} | {title} | {clause} | {fix} |",
        "appendix_head": "| Gravité | Constat | Clause | Occurrences |",
        "footer": (
            "Préparé avec wa-policy-check {version}, qui lit la politique publiée et nos propres journaux. "
            "C'est notre compte rendu des changements ; ce n'est pas une décision de Meta et cela ne "
            "garantit aucun résultat."
        ),
        "link": "Canal d'appel : {url}",
    },
    "es": {
        "title": "Solicitud de revisión de un número de WhatsApp Business restringido",
        "to": "Para: Meta Platforms, soporte de WhatsApp Business",
        "subject": "Asunto: solicitud de revisión del número {number}",
        "who": "Empresa: {business}",
        "waba": "ID de la cuenta de WhatsApp Business: {waba}",
        "contact": "Contacto: {contact}",
        "restricted": "Restringido el: {date}",
        "reason": "Motivo indicado: {reason}",
        "opening": (
            "Escribimos para pedir una revisión de la restricción de nuestro número de WhatsApp Business "
            "{number}. Hemos leído la Política de mensajería de WhatsApp Business y las Directrices de "
            "mensajería, y revisamos nuestros flujos, plantillas y registros de envío antes de escribir."
        ),
        "found_title": "Qué revisamos y qué encontramos",
        "found_body": (
            "Pasamos todos nuestros flujos, plantillas y registros por una revisión contra la política "
            "publicada: {rules} reglas, cada una ligada a una cláusula. Resultado: {total} hallazgo(s), "
            "{critical} críticos, {high} altos, {medium} medios, {low} bajos."
        ),
        "changes_title": "Qué cambiamos",
        "changes_empty": "No quedaban hallazgos bloqueantes en nuestra propia revisión.",
        "pending_title": "Lo que estamos corrigiendo ahora",
        "pending_note": "Nuestra revisión todavía muestra los puntos siguientes. Los estamos corrigiendo y no reanudaremos los envíos afectados hasta cerrarlos:",
        "commit_title": "Nuestros compromisos",
        "commit": (
            "1. Toda campaña sale solo a números con consentimiento registrado: el número, la fecha, la "
            "página o mensaje donde se dio y el texto exacto.\n"
            "2. Cada plantilla de marketing lleva una instrucción de baja, y la baja se aplica en el "
            "siguiente envío.\n"
            "3. Fuera de la ventana de 24 horas enviamos solo plantillas aprobadas.\n"
            "4. Una persona puede llegar a un humano en cada flujo automático, por transferencia, "
            "teléfono o correo.\n"
            "5. No pedimos números de tarjeta, documentos de identidad ni datos de salud en el chat.\n"
            "6. La revisión de política forma parte de nuestro proceso de publicación."
        ),
        "ask": (
            "Pedimos que se levante la restricción, o una revisión con la lista concreta de lo que falta "
            "por cambiar. Responderemos cualquier pregunta sobre los flujos, las pruebas de consentimiento "
            "o los registros, y podemos enviarlos número por número."
        ),
        "sign": "Atentamente,\n{business}\n{contact}",
        "appendix": "Anexo: hallazgos de nuestra revisión",
        "appendix_row": "| {severity} | {title} | {clause} | {fix} |",
        "appendix_head": "| Gravedad | Hallazgo | Cláusula | Casos |",
        "footer": (
            "Preparado con wa-policy-check {version}, que lee la política publicada y nuestros propios "
            "registros. Es nuestro relato de los cambios; no es una decisión de Meta ni garantiza un "
            "resultado."
        ),
        "link": "Canal de apelación: {url}",
    },
    "pt": {
        "title": "Pedido de revisão de um número de WhatsApp Business restringido",
        "to": "Para: Meta Platforms, apoio ao WhatsApp Business",
        "subject": "Assunto: pedido de revisão do número {number}",
        "who": "Empresa: {business}",
        "waba": "ID da conta de WhatsApp Business: {waba}",
        "contact": "Contacto: {contact}",
        "restricted": "Restringido em: {date}",
        "reason": "Motivo indicado: {reason}",
        "opening": (
            "Escrevemos para pedir a revisão da restrição ao nosso número de WhatsApp Business {number}. "
            "Lemos a Política de Mensagens do WhatsApp Business e as Diretrizes de Mensagens, e revimos os "
            "nossos fluxos, modelos e registos de envio antes de escrever."
        ),
        "found_title": "O que verificámos e o que encontrámos",
        "found_body": (
            "Passámos todos os fluxos, modelos e registos por uma verificação contra a política publicada: "
            "{rules} regras, cada uma ligada a uma cláusula. Resultado: {total} achado(s), {critical} "
            "críticos, {high} altos, {medium} médios, {low} baixos."
        ),
        "changes_title": "O que mudámos",
        "changes_empty": "Não ficaram achados bloqueantes na nossa própria verificação.",
        "pending_title": "O que estamos a corrigir agora",
        "pending_note": "A nossa verificação ainda mostra os pontos abaixo. Estamos a corrigi-los e não retomaremos os envios afetados até estarem resolvidos:",
        "commit_title": "Os nossos compromissos",
        "commit": (
            "1. Cada campanha só sai para números com consentimento registado: o número, a data, a página "
            "ou mensagem onde foi dado e o texto exato.\n"
            "2. Cada modelo de marketing leva uma instrução de saída, e a saída é aplicada no envio seguinte.\n"
            "3. Fora da janela de 24 horas enviamos apenas modelos aprovados.\n"
            "4. Uma pessoa chega a um humano em cada fluxo automático, por transferência, telefone ou e-mail.\n"
            "5. Não pedimos números de cartão, documentos de identidade nem dados de saúde no chat.\n"
            "6. A verificação de política faz parte do nosso processo de publicação."
        ),
        "ask": (
            "Pedimos o levantamento da restrição, ou uma revisão com a lista concreta do que falta mudar. "
            "Responderemos a qualquer pergunta sobre os fluxos, as provas de consentimento ou os registos, "
            "e podemos enviá-los número a número."
        ),
        "sign": "Com os melhores cumprimentos,\n{business}\n{contact}",
        "appendix": "Anexo: achados da nossa verificação",
        "appendix_row": "| {severity} | {title} | {clause} | {fix} |",
        "appendix_head": "| Gravidade | Achado | Cláusula | Ocorrências |",
        "footer": (
            "Preparado com o wa-policy-check {version}, que lê a política publicada e os nossos registos. "
            "É o nosso relato das mudanças; não é uma decisão da Meta nem garante resultado."
        ),
        "link": "Canal de recurso: {url}",
    },
    "de": {
        "title": "Antrag auf Überprüfung einer gesperrten WhatsApp-Business-Nummer",
        "to": "An: Meta Platforms, WhatsApp Business Support",
        "subject": "Betreff: Antrag auf Überprüfung der Nummer {number}",
        "who": "Unternehmen: {business}",
        "waba": "WhatsApp-Business-Konto-ID: {waba}",
        "contact": "Kontakt: {contact}",
        "restricted": "Gesperrt am: {date}",
        "reason": "Angegebener Grund: {reason}",
        "opening": (
            "Wir bitten um Überprüfung der Sperre unserer WhatsApp-Business-Nummer {number}. Wir haben die "
            "WhatsApp Business Messaging Policy und die Messaging Guidelines gelesen und davor unsere "
            "Abläufe, Vorlagen und Versandprotokolle dagegen geprüft."
        ),
        "found_title": "Was wir geprüft und gefunden haben",
        "found_body": (
            "Wir haben alle Abläufe, Vorlagen und Protokolle durch eine Prüfung gegen die veröffentlichte "
            "Richtlinie geschickt: {rules} Regeln, jede an eine Klausel gebunden. Ergebnis: {total} Befund(e), "
            "{critical} kritisch, {high} hoch, {medium} mittel, {low} niedrig."
        ),
        "changes_title": "Was wir geändert haben",
        "changes_empty": "In unserer eigenen Prüfung blieben keine blockierenden Befunde übrig.",
        "pending_title": "Was wir gerade beheben",
        "pending_note": "Unsere Prüfung zeigt noch die folgenden Punkte. Wir beheben sie und nehmen die betroffenen Sendungen erst wieder auf, wenn sie erledigt sind:",
        "commit_title": "Wozu wir uns verpflichten",
        "commit": (
            "1. Jede Kampagne geht nur an Nummern mit belegter Einwilligung: Nummer, Datum, Seite oder "
            "Nachricht und der genaue Wortlaut.\n"
            "2. Jede Marketingvorlage enthält einen Stopp-Hinweis, und eine Abmeldung gilt ab dem nächsten "
            "Versand.\n"
            "3. Außerhalb des 24-Stunden-Fensters senden wir nur genehmigte Vorlagen.\n"
            "4. In jedem automatisierten Ablauf ist ein Mensch erreichbar, per Übergabe, Telefon oder E-Mail.\n"
            "5. Wir erfassen im Chat keine Kartennummern, Ausweise oder Gesundheitsdaten.\n"
            "6. Die Richtlinienprüfung ist Teil unseres Release-Prozesses."
        ),
        "ask": (
            "Wir bitten um Aufhebung der Sperre oder um eine Überprüfung mit einer konkreten Liste, was "
            "noch geändert werden muss. Wir beantworten jede Frage zu den Abläufen, den "
            "Einwilligungsnachweisen oder den Protokollen und können sie pro Nummer liefern."
        ),
        "sign": "Mit freundlichen Grüßen\n{business}\n{contact}",
        "appendix": "Anhang: Befunde unserer Prüfung",
        "appendix_row": "| {severity} | {title} | {clause} | {fix} |",
        "appendix_head": "| Schwere | Befund | Klausel | Stellen |",
        "footer": (
            "Erstellt mit wa-policy-check {version}, das die veröffentlichte Richtlinie und unsere eigenen "
            "Protokolle liest. Das ist unsere Darstellung der Änderungen; es ist keine Entscheidung von "
            "Meta und garantiert kein Ergebnis."
        ),
        "link": "Einspruchsweg: {url}",
    },
    "tr": {
        "title": "Kısıtlanan WhatsApp Business numarası için inceleme talebi",
        "to": "Kime: Meta Platforms, WhatsApp Business desteği",
        "subject": "Konu: {number} numarası için inceleme talebi",
        "who": "İşletme: {business}",
        "waba": "WhatsApp Business hesap kimliği: {waba}",
        "contact": "İletişim: {contact}",
        "restricted": "Kısıtlama tarihi: {date}",
        "reason": "Belirtilen gerekçe: {reason}",
        "opening": (
            "{number} numaralı WhatsApp Business hattımıza uygulanan kısıtlamanın incelenmesini talep "
            "ediyoruz. WhatsApp Business Mesajlaşma Politikasını ve Mesajlaşma İlkelerini okuduk, "
            "yazmadan önce akışlarımızı, şablonlarımızı ve gönderim kayıtlarımızı bunlara göre denetledik."
        ),
        "found_title": "Neyi denetledik, ne bulduk",
        "found_body": (
            "Tüm akışları, şablonları ve kayıtları yayımlanmış politikaya karşı denetledik: her biri bir "
            "maddeye bağlı {rules} kural. Sonuç: {total} bulgu, {critical} kritik, {high} yüksek, "
            "{medium} orta, {low} düşük."
        ),
        "changes_title": "Neyi değiştirdik",
        "changes_empty": "Kendi denetimimizde engelleyici bulgu kalmadı.",
        "pending_title": "Şu anda düzelttiklerimiz",
        "pending_note": "Denetimimiz aşağıdaki maddeleri hâlâ gösteriyor. Bunları düzeltiyoruz ve kapatılana kadar ilgili gönderimlere devam etmeyeceğiz:",
        "commit_title": "Taahhütlerimiz",
        "commit": (
            "1. Her kampanya yalnızca izni kayıtlı numaralara gider: numara, tarih, iznin alındığı sayfa "
            "veya mesaj ve tam metin.\n"
            "2. Her pazarlama şablonunda durdurma bilgisi vardır ve çıkış bir sonraki gönderimde uygulanır.\n"
            "3. 24 saatlik pencere dışında yalnızca onaylı şablon göndeririz.\n"
            "4. Her otomatik akışta bir insana ulaşılır: görüşme devri, telefon veya e-posta.\n"
            "5. Sohbette kart numarası, kimlik belgesi veya sağlık verisi istemeyiz.\n"
            "6. Politika denetimi yayın sürecimizin bir parçasıdır."
        ),
        "ask": (
            "Kısıtlamanın kaldırılmasını ya da neyin değişmesi gerektiğini gösteren somut bir listeyle "
            "yeniden inceleme talep ediyoruz. Akışlar, izin kayıtları ve gönderim kayıtlarıyla ilgili her "
            "soruya yanıt veririz ve bunları numara bazında iletebiliriz."
        ),
        "sign": "Saygılarımızla,\n{business}\n{contact}",
        "appendix": "Ek: denetimimizin bulguları",
        "appendix_row": "| {severity} | {title} | {clause} | {fix} |",
        "appendix_head": "| Önem | Bulgu | Madde | Yer sayısı |",
        "footer": (
            "wa-policy-check {version} ile hazırlandı; yayımlanmış politikayı ve kendi kayıtlarımızı okur. "
            "Bu, değişikliklerin bizim anlatımıdır; Meta kararı değildir ve sonuç garantisi vermez."
        ),
        "link": "İtiraz kanalı: {url}",
    },
})
