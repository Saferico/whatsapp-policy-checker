"""Word lists for the copy rules, in every language the tool reports in.

The rules that read message copy need to find the same thing in each language a
business writes to its customers in. A word list per topic per language keeps
that in one place, so a new language is one edit here instead of a hunt through
the rule code.

Languages follow the ones Talkixa sells in (its own language switcher, read
2026-12-20): English, Arabic, French, Spanish, Portuguese, German, Turkish, plus
Hindi for the copy rules only (India is WhatsApp's largest market; the reports
themselves stay in the seven languages above).
"""

from __future__ import annotations

import re

LANGS = ("en", "ar", "fr", "es", "pt", "de", "tr", "hi")

LANG_NAMES = {
    "en": "English",
    "ar": "العربية",
    "fr": "Français",
    "es": "Español",
    "pt": "Português",
    "de": "Deutsch",
    "tr": "Türkçe",
    "hi": "हिन्दी",
}

# topic -> language -> phrases. Phrases are matched case-insensitively and with
# Arabic spelling variants folded (see rules.find_phrases).
TERMS: dict[str, dict[str, tuple[str, ...]]] = {
    "price": {
        "en": ("price", "prices", "total", "cost", "how much", "usd", "eur", "gbp", "aed", "sar", "egp"),
        "ar": ("السعر", "سعر", "الإجمالي", "بكام", "جنيه", "درهم", "ريال", "دولار"),
        "fr": ("prix", "tarif", "combien", "total", "eur"),
        "es": ("precio", "cuánto", "total", "coste"),
        "pt": ("preço", "quanto", "total", "custo"),
        "de": ("preis", "kosten", "wie viel", "gesamt"),
        "tr": ("fiyat", "ücret", "ne kadar", "toplam"),
        "hi": ("कीमत", "दाम", "मूल्य", "रुपये", "₹"),
    },
    "delivery": {
        "en": ("delivery", "delivered", "shipping", "ships", "arrives", "business days", "same day"),
        "ar": ("التوصيل", "توصيل", "الشحن", "يوصل", "أيام عمل", "نفس اليوم"),
        "fr": ("livraison", "livré", "expédition", "jours ouvrés"),
        "es": ("entrega", "envío", "días hábiles"),
        "pt": ("entrega", "envio", "dias úteis"),
        "de": ("lieferung", "versand", "werktage"),
        "tr": ("teslimat", "kargo", "iş günü"),
        "hi": ("डिलीवरी", "शिपिंग", "पहुंचेगा", "पहुँचेगा"),
    },
    "returns": {
        "en": ("return", "returns", "refund", "refunds", "exchange", "exchanges", "returns policy", "money back"),
        "ar": ("استرجاع", "استبدال", "مرتجع", "استرداد", "فلوسك"),
        "fr": ("retour", "remboursement", "échange"),
        "es": ("devolución", "reembolso", "cambio"),
        "pt": ("devolução", "reembolso", "troca"),
        "de": ("rückgabe", "erstattung", "umtausch"),
        "tr": ("iade", "geri ödeme", "değişim"),
        "hi": ("रिटर्न", "रिफंड", "वापसी", "पैसे वापस"),
    },
    "age_gate": {
        "en": ("18+", "over 18", "date of birth", "year of birth", "age verification", "are you 18", "must be 18"),
        "ar": ("١٨", "18 سنة", "تاريخ الميلاد", "سنة الميلاد", "السن", "العمر", "لازم تكون 18"),
        "fr": ("18 ans", "date de naissance", "majeur", "vérification de l'âge"),
        "es": ("18 años", "fecha de nacimiento", "mayor de edad", "verificación de edad"),
        "pt": ("18 anos", "data de nascimento", "maior de idade", "verificação de idade"),
        "de": ("18 jahre", "volljährig", "geburtsdatum", "altersverifikation"),
        "tr": ("18 yaş", "doğum tarihi", "reşit", "yaş doğrulama"),
        "hi": ("18 वर्ष", "18 साल", "जन्म तिथि", "उम्र की पुष्टि"),
    },
    "counterfeit": {
        "en": ("replica", "counterfeit", "fake", "knock-off", "knockoff", "aaa quality", "first copy", "mirror quality"),
        "ar": ("مقلد", "كوبي", "ريپليكا", "فيك", "درجة أولى"),
        "fr": ("contrefaçon", "réplique", "faux"),
        "es": ("réplica", "falsificado", "imitación"),
        "pt": ("réplica", "falsificado", "imitação"),
        "de": ("fälschung", "replik", "nachbau"),
        "tr": ("taklit", "replika", "sahte"),
        "hi": ("नकली", "डुप्लीकेट", "फर्स्ट कॉपी", "फ़र्स्ट कॉपी"),
    },
    "live_animals": {
        "en": ("live animal", "puppies for sale", "kittens for sale", "birds for sale"),
        "ar": ("حيوانات للبيع", "كلاب للبيع", "قطط للبيع", "طيور للبيع"),
        "fr": ("animaux vivants", "chiots à vendre"),
        "es": ("animales vivos", "cachorros en venta"),
        "pt": ("animais vivos", "filhotes à venda"),
        "de": ("lebende tiere", "welpen zu verkaufen"),
        "tr": ("canlı hayvan", "yavru kedi", "yavru köpek"),
        "hi": ("पिल्ले बिक्री", "बिक्री के लिए जानवर"),
    },
    "recalled": {
        "en": ("recalled", "expired stock", "past expiry", "out of date stock"),
        "ar": ("مسحوب من السوق", "منتهي الصلاحية", "مخزون قديم"),
        "fr": ("rappel produit", "périmé"),
        "es": ("retirado del mercado", "caducado"),
        "pt": ("recolhido do mercado", "vencido"),
        "de": ("rückruf", "abgelaufen"),
        "tr": ("geri çağrılan", "son kullanma tarihi geçmiş"),
        "hi": ("एक्सपायर्ड स्टॉक", "एक्सपायरी निकल"),
    },
    "stolen": {
        "en": ("stolen", "no receipt", "fell off a truck"),
        "ar": ("مسروق", "بدون فاتورة"),
        "fr": ("volé", "sans facture"),
        "es": ("robado", "sin factura"),
        "pt": ("roubado", "sem nota fiscal"),
        "de": ("gestohlen", "ohne rechnung"),
        "tr": ("çalıntı", "faturasız"),
        "hi": ("चोरी का", "बिना बिल"),
    },
    "opt_out": {
        "en": ("stop", "unsubscribe", "opt out", "opt-out", "stop promotions", "stop offers", "cancel messages"),
        "ar": ("إلغاء", "الغاء", "توقف", "إيقاف", "وقف العروض", "إلغاء الاشتراك", "بلاش رسائل"),
        "fr": ("stop", "désabonner", "désinscrire", "arrêter les offres", "ne plus recevoir"),
        "es": ("baja", "darse de baja", "cancelar", "no más mensajes", "detener"),
        "pt": ("sair", "descadastrar", "cancelar", "parar mensagens", "não quero mais"),
        "de": ("stopp", "abmelden", "abbestellen", "keine werbung mehr", "abbrechen"),
        "tr": ("dur", "iptal", "abonelikten çık", "mesaj istemiyorum", "göndermeyi bırak"),
        "hi": ("रोकें", "बंद करें", "अनसब्सक्राइब", "संदेश बंद करें", "मैसेज बंद करें"),
    },
    "escalation": {
        "en": ("talk to a human", "speak to an agent", "human agent", "customer service", "call us", "email us", "support"),
        "ar": ("موظف", "التحدث مع موظف", "خدمة العملاء", "اتصل بنا", "دعم فني", "شكوى"),
        "fr": ("parler à un humain", "conseiller", "service client", "appelez-nous", "assistance"),
        "es": ("hablar con una persona", "agente", "atención al cliente", "llámanos", "soporte"),
        "pt": ("falar com uma pessoa", "atendente", "atendimento", "ligue para nós", "suporte"),
        "de": ("mitarbeiter", "kundenservice", "mensch", "rufen sie uns an", "support"),
        "tr": ("müşteri temsilcisi", "insan", "destek", "bizi arayın", "temsilci"),
        "hi": ("ग्राहक सेवा", "कस्टमर केयर", "एजेंट से बात", "हमें कॉल करें", "सहायता"),
    },
    "promo": {
        "en": ("offer", "discount", "sale", "deal", "promo", "% off", "coupon", "buy now", "limited time", "free"),
        "ar": ("عرض", "خصم", "تخفيضات", "كوبون", "اشتري الآن", "لفترة محدودة", "مجانا"),
        "fr": ("offre", "remise", "promotion", "réduction", "code promo", "achetez maintenant", "gratuit"),
        "es": ("oferta", "descuento", "promoción", "cupón", "compra ahora", "gratis"),
        "pt": ("oferta", "desconto", "promoção", "cupom", "compre agora", "grátis"),
        "de": ("angebot", "rabatt", "aktion", "gutschein", "jetzt kaufen", "kostenlos"),
        "tr": ("teklif", "indirim", "kampanya", "kupon", "hemen al", "ücretsiz"),
        "hi": ("ऑफर", "ऑफ़र", "छूट", "डिस्काउंट", "सेल", "कूपन", "अभी खरीदें", "सीमित समय", "मुफ्त", "मुफ़्त", "फ्री", "फ़्री"),
    },
    "health_claim": {
        "en": ("cure", "cures", "treat", "treats", "heals", "medical advice", "diagnosis", "prescription"),
        "ar": ("علاج", "يشفي", "شفاء", "تشخيص", "وصفة طبية", "استشارة طبية"),
        "fr": ("guérit", "traitement", "guérison", "diagnostic", "ordonnance"),
        "es": ("cura", "tratamiento", "diagnóstico", "receta médica"),
        "pt": ("cura", "tratamento", "diagnóstico", "receita médica"),
        "de": ("heilung", "behandlung", "diagnose", "rezept"),
        "tr": ("tedavi", "şifa", "teşhis", "reçete"),
        "hi": ("इलाज", "रोग मुक्त", "निदान", "डॉक्टर की पर्ची"),
    },
    "id_request": {
        "en": ("id card", "passport", "national id", "card number", "cvv", "iban", "account number"),
        "ar": ("رقم البطاقة", "بطاقة الرقم القومي", "جواز السفر", "cvv", "رقم الحساب", "آيبان"),
        "fr": ("carte d'identité", "passeport", "numéro de carte", "cvv", "iban"),
        "es": ("documento de identidad", "pasaporte", "número de tarjeta", "cvv", "iban"),
        "pt": ("documento de identidade", "passaporte", "número do cartão", "cvv", "iban"),
        "de": ("ausweis", "personalausweis", "kartennummer", "cvv", "iban"),
        "tr": ("kimlik", "pasaport", "kart numarası", "cvv", "iban"),
        "hi": ("आधार नंबर", "आधार कार्ड", "पैन कार्ड", "पासपोर्ट", "कार्ड नंबर", "खाता संख्या"),
    },
    "fraud": {
        "en": ("you have won", "you won", "claim your prize", "guaranteed return", "guaranteed profit",
               "double your money", "risk free investment", "send your bank details", "send your card",
               "verify your account", "confirm your password", "free money", "no risk",
               # delivery and account-lock scams, the commonest texts reported as phishing
               "your parcel is held", "your package is on hold", "redelivery fee", "pay the customs fee",
               "release your parcel", "your account will be suspended", "unusual activity on your account",
               "unlock your account"),
        "ar": ("ربحت", "كسبت جائزة", "استلم جائزتك", "أرباح مضمونة", "استثمار مضمون", "ضاعف فلوسك",
               "بدون مخاطرة", "ابعت بياناتك البنكية", "رقم كارتك", "أكد حسابك", "فلوس مجانية",
               "شحنتك محجوزة", "شحنتك متوقفة", "رسوم إعادة التوصيل", "ادفع الرسوم الجمركية",
               "سيتم إيقاف حسابك", "حسابك هيتقفل", "نشاط غير معتاد على حسابك"),
        "fr": ("vous avez gagné", "réclamez votre prix", "rendement garanti", "doublez votre argent",
               "investissement sans risque", "envoyez vos coordonnées bancaires", "confirmez votre compte"),
        "es": ("has ganado", "reclama tu premio", "rendimiento garantizado", "duplica tu dinero",
               "inversión sin riesgo", "envía tus datos bancarios", "confirma tu cuenta"),
        "pt": ("você ganhou", "resgate seu prêmio", "retorno garantido", "dobre seu dinheiro",
               "investimento sem risco", "envie seus dados bancários", "confirme sua conta"),
        "de": ("sie haben gewonnen", "fordern sie ihren preis an", "garantierte rendite", "verdoppeln sie ihr geld",
               "risikofreie investition", "senden sie ihre bankdaten", "bestätigen sie ihr konto"),
        "tr": ("kazandınız", "ödülünüzü alın", "garantili getiri", "paranızı ikiye katlayın",
               "risksiz yatırım", "banka bilgilerinizi gönderin", "hesabınızı doğrulayın"),
        "hi": ("आपने जीता", "आप जीत गए", "इनाम पाएं", "लॉटरी जीती", "गारंटीड रिटर्न", "पैसा दोगुना", "बैंक डिटेल भेजें", "ओटीपी बताएं", "ओटीपी शेयर करें", "आपका खाता बंद हो जाएगा", "आपका पार्सल रुका", "कस्टम शुल्क जमा करें"),
    },
    "threat": {
        # Meta's template review: "threatening a customer with legal action or threatening to publicly shame them".
        "en": ("take legal action", "legal action against you", "we will sue you", "we will take you to court",
               "report you to the police", "file a police report against you", "publicly shame",
               "post your name publicly", "publish your name", "tell your employer", "contact your family about your debt",
               "blacklist you", "or face legal consequences"),
        "ar": ("سنتخذ إجراءات قانونية", "إجراءات قانونية ضدك", "هنرفع عليك قضية", "سنرفع عليك دعوى", "هنبلغ عنك البوليس",
               "سنبلغ الشرطة", "هنفضحك", "سنفضحك", "سننشر اسمك", "هننشر اسمك", "هنكلم شغلك", "سنتواصل مع عائلتك"),
        "fr": ("poursuites judiciaires", "action en justice contre vous", "nous porterons plainte", "publierons votre nom"),
        "es": ("acciones legales en su contra", "acciones legales en tu contra", "lo demandaremos", "te demandaremos",
               "publicaremos su nombre", "publicaremos tu nombre"),
        "pt": ("medidas judiciais contra você", "ação judicial contra você", "vamos processá-lo", "vamos te processar",
               "publicaremos seu nome"),
        "de": ("rechtliche schritte gegen sie", "gerichtliche schritte", "wir verklagen sie", "ihren namen veröffentlichen"),
        "tr": ("yasal işlem başlat", "hakkınızda dava", "dava açacağız", "adınızı ifşa"),
        "hi": ("कानूनी कार्रवाई", "केस कर देंगे", "पुलिस में शिकायत", "नाम सार्वजनिक", "बदनाम कर देंगे", "आपके दफ्तर में बताएंगे"),
    },
    "consent_value": {
        "en": ("offers", "updates", "reminders", "news", "deals", "order updates"),
        "ar": ("عروض", "تحديثات", "تذكير", "أخبار", "خصومات"),
        "fr": ("offres", "mises à jour", "rappels", "nouveautés"),
        "es": ("ofertas", "actualizaciones", "recordatorios", "novedades"),
        "pt": ("ofertas", "atualizações", "lembretes", "novidades"),
        "de": ("angebote", "aktualisierungen", "erinnerungen", "neuigkeiten"),
        "tr": ("teklifler", "güncellemeler", "hatırlatmalar", "fırsatlar"),
        "hi": ("ऑफर", "अपडेट", "रिमाइंडर", "खबरें"),
    },
}


def terms(topic: str, langs: tuple[str, ...] | None = None) -> list[str]:
    """Every phrase for a topic across the requested languages."""
    table = TERMS.get(topic, {})
    out: list[str] = []
    for lang in langs or LANGS:
        out.extend(table.get(lang, ()))
    return out


_TR_SUFFIX = "abcçdefgğhıijklmnoöprsştuüvyz"
_TR_TAIL = re.compile("[" + _TR_SUFFIX + "]{0,6}", re.IGNORECASE)


def has(text: str, topic: str, langs: tuple[str, ...] | None = None) -> str | None:
    """The first phrase of this topic found in the text, or None.

    Turkish builds words by suffix ("kimlik" becomes "kimliğinizi"), so a Turkish
    term matches at the start of a word with up to six letters after it. Every
    other language matches whole words through the same matcher the rules use.
    """
    from .rules import find_phrases  # local import: rules imports this module

    if not text:
        return None
    table = TERMS.get(topic, {})
    for lang in langs or LANGS:
        phrases = table.get(lang, ())
        if lang == "tr":
            for phrase in phrases:
                match = re.search(r"(?<![a-zçğıöşü0-9])" + re.escape(phrase), text, re.IGNORECASE)
                if match and _TR_TAIL.match(text, match.end()):
                    return phrase
            continue
        hits = find_phrases(text, phrases)
        if hits:
            return hits[0]
    return None
