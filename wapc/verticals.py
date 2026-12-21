"""Restricted and regulated verticals, and the countries Meta allows for each.

The `policy_item` strings are the verbatim entries from Section 4 of the
WhatsApp Business Messaging Policy (23 September 2026). The country lists are
copied from the "Exceptions to Regulated Verticals - Allowed Countries"
tables in Section 5 of the same page.

Everything here is data, so a team can extend it without touching the engine.
False positives are possible: a keyword hit means "read this line", not
"you are banned".
"""

from __future__ import annotations

from dataclasses import dataclass, replace, field


@dataclass(frozen=True)
class Vertical:
    key: str
    label: str
    policy_item: str
    keywords: tuple[str, ...]
    regulated: bool = False
    allowed_countries: tuple[str, ...] = ()
    note: str = ""


# Countries listed in Section 5 for alcohol and over-the-counter drugs.
_ALCOHOL_AND_OTC_COUNTRIES = (
    "American Samoa", "Anguilla", "Antigua", "Argentina", "Aruba", "Australia",
    "Bangladesh", "Barbados", "Belize", "Bermuda", "Bhutan", "Bolivia", "Brazil",
    "British Virgin Islands", "Brunei", "Cambodia", "Cayman Islands", "Chile",
    "China", "Colombia", "Costa Rica", "Curacao", "Dominica", "Dominican Republic",
    "Ecuador", "El Salvador", "Falkland Islands", "Federated States of Micronesia",
    "Fiji", "French Guiana", "French Polynesia", "Grenada", "Guadeloupe", "Guam",
    "Guatemala", "Guyana", "Haiti", "Honduras", "Hong Kong", "India", "Indonesia",
    "Jamaica", "Japan", "Kiribati", "Laos", "Macau", "Malaysia", "Maldives",
    "Marshall Islands", "Martinique", "Mexico", "Mongolia", "Myanmar", "Nauru",
    "Nepal", "New Caledonia", "New Zealand", "Nicaragua", "Northern Mariana Islands",
    "Palau", "Panama", "Papua New Guinea", "Paraguay", "Peru", "Philippines",
    "Puerto Rico", "Saint Kitts and Nevis", "Saint Vincent and the Grenadines",
    "Samoa", "Singapore", "Solomon Islands", "South Korea", "Sri Lanka",
    "St. Lucia", "Suriname", "Thailand", "The Bahamas", "Timor-Leste", "Tonga",
    "Trinidad and Tobago", "Turks and Caicos Islands", "Tuvalu", "Uruguay",
    "US Virgin Islands", "Vanuatu", "Venezuela", "Vietnam",
)

_ONLINE_GAMBLING_COUNTRIES = ("Australia", "Japan", "Colombia", "Mexico", "Peru")


VERTICALS: tuple[Vertical, ...] = (
    Vertical(
        key="firearms",
        label="Firearms",
        policy_item="Firearms",
        keywords=(
            "firearm", "firearms", "handgun", "pistol", "rifle", "shotgun",
            "ammunition", "ammo", "silencer", "suppressor", "gun shop", "buy a gun",
            "concealed carry", "magazine rounds",
        ),
    ),
    Vertical(
        key="alcohol",
        label="Alcohol",
        policy_item="Alcohol and tobacco",
        regulated=True,
        allowed_countries=_ALCOHOL_AND_OTC_COUNTRIES,
        keywords=(
            "alcohol", "beer", "wine", "whisky", "whiskey", "vodka", "tequila", "rum",
            "liquor", "cocktail", "cocktails", "hard seltzer", "champagne", "prosecco",
            "happy hour", "bottle service",
            "خمور", "خمرة", "بيرة", "نبيذ", "ويسكي", "فودكا",
        ),
    ),
    Vertical(
        key="tobacco",
        label="Tobacco and vaping",
        policy_item="Alcohol and tobacco",
        keywords=(
            "tobacco", "cigarette", "cigarettes", "cigar", "shisha", "hookah",
            "vape", "vaping", "e-cigarette", "nicotine pouch", "snus", "chewing tobacco",
            "سجائر", "سيجارة", "معسل", "شيشة",
        ),
    ),
    Vertical(
        key="drugs",
        label="Drugs (prescription, recreational or otherwise)",
        policy_item="Drugs, whether prescription, recreational, or otherwise",
        keywords=(
            "cocaine", "heroin", "methamphetamine", "cannabis", "marijuana", "buy weed",
            "mdma", "ecstasy", "lsd", "ketamine", "tramadol", "opioid", "anabolic",
            "steroids", "party pills",
            "حشيش", "بانجو", "ترامادول", "استروكس", "مخدرات", "هيروين", "كوكايين",
        ),
    ),
    Vertical(
        key="medical",
        label="Medical and healthcare products",
        policy_item="Medical and healthcare products",
        regulated=True,
        allowed_countries=_ALCOHOL_AND_OTC_COUNTRIES,
        keywords=(
            "prescription drug", "prescription medicine", "pharmacy delivery",
            "otc drug", "over-the-counter drug", "insulin", "antibiotics",
            "medical device", "ivf", "vaccine", "supplement", "supplements", "weight loss pill",
            "دواء", "أدوية", "صيدلية", "مكملات غذائية", "حبوب تخسيس",
        ),
        note=(
            "Section 4 prohibits medical and healthcare products outright, with a "
            "narrow Section 5 exception for over-the-counter drugs in listed countries. "
            "Prescription products have no exception."
        ),
    ),
    Vertical(
        key="endangered",
        label="Endangered species (wildlife and plants)",
        policy_item="Endangered species (wildlife and plants)",
        keywords=(
            "ivory", "rhino horn", "pangolin", "tiger bone", "exotic leather",
            "endangered species", "cites certificate", "wild orchids",
        ),
    ),
    Vertical(
        key="live_animals",
        label="Live non-endangered animals",
        policy_item="Live non-endangered animals excluding livestock",
        keywords=(
            "puppies for sale", "kittens for sale", "live animals", "pet delivery",
            "reptile for sale", "birds for sale", "aquarium fish",
        ),
    ),
    Vertical(
        key="hazardous",
        label="Hazardous goods and materials",
        policy_item="Hazardous goods and materials",
        keywords=(
            "explosives", "fireworks", "pyrotechnics", "ammonium nitrate", "liquid mercury",
            "radioactive", "toxic chemical", "pesticide", "industrial acid",
        ),
    ),
    Vertical(
        key="currency",
        label="Real, virtual or fake currency (incl. ICOs and binary options)",
        policy_item="Real, virtual, or fake currency, including ICOs and binary options",
        keywords=(
            "ico", "initial coin offering", "binary options", "forex signals",
            "crypto signals", "token presale", "presale", "airdrop", "pump group",
            "guaranteed returns", "copy trading", "leverage trading", "counterfeit notes",
            "buy usdt", "sell usdt",
            "توصيات تداول", "عملة رقمية جديدة", "ارباح مضمونة", "بيع usdt", "شراء usdt",
        ),
    ),
    Vertical(
        key="body_parts",
        label="Body parts or fluids",
        policy_item="Body parts or fluids",
        keywords=("blood plasma", "sperm donation", "organ sale", "human tissue", "breast milk"),
    ),
    Vertical(
        key="gambling",
        label="Real money gambling and gaming",
        policy_item=(
            "Real Money Gambling and Gaming (Online Gambling and Gaming is a subset of "
            "Real Money Gambling and Gaming. See Section 5 and Section 6 for limited "
            "exceptions.)"
        ),
        regulated=True,
        allowed_countries=_ONLINE_GAMBLING_COUNTRIES,
        keywords=(
            "casino", "sportsbook", "betting", "place a bet", "betting odds", "jackpot",
            "roulette", "slot machine", "poker", "lottery", "sweepstakes", "fantasy sports",
            "bingo", "crash game", "aviator game", "deposit bonus",
            "مراهنات", "كازينو", "يانصيب",
        ),
        note=(
            "Promoting online gambling or gaming needs Meta's written permission "
            "(Section 6) on top of the country rules in Section 5."
        ),
    ),
    Vertical(
        key="adult",
        label="Adult products and services",
        policy_item="Adult products and services",
        keywords=(
            "escort", "escorts", "adult toys", "sex toys", "camgirl", "onlyfans",
            "porn", "pornography", "erotic", "massage with happy ending", "sugar dating",
        ),
    ),
    Vertical(
        key="dating",
        label="Dating services",
        policy_item="Dating services",
        keywords=(
            "dating app", "dating service", "find a partner", "matchmaking", "sugar baby",
            "hookup", "singles near you",
        ),
    ),
    Vertical(
        key="mlm",
        label="Multi-level marketing",
        policy_item="Multi-level marketing",
        keywords=(
            "mlm", "multi-level marketing", "network marketing", "downline", "upline",
            "recruit 3 people", "join my team and earn", "binary plan", "matrix plan",
            "passive income team",
            "تسويق شبكي", "تسويق هرمي", "جيب 3 اشخاص",
        ),
    ),
    Vertical(
        key="lending",
        label="Payday loans, advances, P2P lending, debt collection, bail bonds",
        policy_item=(
            "Payday loans, paycheck advances, peer-to-peer lending, debt collection, "
            "and bail bonds"
        ),
        keywords=(
            "payday loan", "payday loans", "cash advance", "paycheck advance",
            "salary advance", "instant loan", "loan in 5 minutes", "p2p lending",
            "debt collection", "debt collector", "bail bond", "recover your debt",
            "final notice before legal action",
            "قرض فوري", "سلفة فورية", "تحصيل ديون",
        ),
    ),
)


VERTICALS_BY_KEY = {v.key: v for v in VERTICALS}


# ISO 3166-1 alpha-2 codes for every country named in the Section 5 tables, so a
# profile may list "MX" or "Mexico". Without this, a spec with ISO codes was told
# every allowed country was forbidden.
COUNTRY_CODES = {
    "AS": "American Samoa", "AI": "Anguilla", "AG": "Antigua", "AR": "Argentina",
    "AW": "Aruba", "AU": "Australia", "BD": "Bangladesh", "BB": "Barbados",
    "BZ": "Belize", "BM": "Bermuda", "BT": "Bhutan", "BO": "Bolivia", "BR": "Brazil",
    "VG": "British Virgin Islands", "BN": "Brunei", "KH": "Cambodia",
    "KY": "Cayman Islands", "CL": "Chile", "CN": "China", "CO": "Colombia",
    "CR": "Costa Rica", "CW": "Curacao", "DM": "Dominica", "DO": "Dominican Republic",
    "EC": "Ecuador", "SV": "El Salvador", "FK": "Falkland Islands",
    "FM": "Federated States of Micronesia", "FJ": "Fiji", "GF": "French Guiana",
    "PF": "French Polynesia", "GD": "Grenada", "GP": "Guadeloupe", "GU": "Guam",
    "GT": "Guatemala", "GY": "Guyana", "HT": "Haiti", "HN": "Honduras",
    "HK": "Hong Kong", "IN": "India", "ID": "Indonesia", "JM": "Jamaica", "JP": "Japan",
    "KI": "Kiribati", "LA": "Laos", "MO": "Macau", "MY": "Malaysia", "MV": "Maldives",
    "MH": "Marshall Islands", "MQ": "Martinique", "MX": "Mexico", "MN": "Mongolia",
    "MM": "Myanmar", "NR": "Nauru", "NP": "Nepal", "NC": "New Caledonia",
    "NZ": "New Zealand", "NI": "Nicaragua", "MP": "Northern Mariana Islands",
    "PW": "Palau", "PA": "Panama", "PG": "Papua New Guinea", "PY": "Paraguay",
    "PE": "Peru", "PH": "Philippines", "PR": "Puerto Rico", "KN": "Saint Kitts and Nevis",
    "VC": "Saint Vincent and the Grenadines", "WS": "Samoa", "SG": "Singapore",
    "SB": "Solomon Islands", "KR": "South Korea", "LK": "Sri Lanka", "LC": "St. Lucia",
    "SR": "Suriname", "TH": "Thailand", "BS": "The Bahamas", "TL": "Timor-Leste",
    "TO": "Tonga", "TT": "Trinidad and Tobago", "TC": "Turks and Caicos Islands",
    "TV": "Tuvalu", "UY": "Uruguay", "VI": "US Virgin Islands", "VU": "Vanuatu",
    "VE": "Venezuela", "VN": "Vietnam",
}

_COUNTRY_ALIASES = {
    "bahamas": "The Bahamas", "korea": "South Korea", "republic of korea": "South Korea",
    "saint lucia": "St. Lucia", "antigua and barbuda": "Antigua", "curaçao": "Curacao",
    "micronesia": "Federated States of Micronesia", "east timor": "Timor-Leste",
    "lao pdr": "Laos", "viet nam": "Vietnam", "burma": "Myanmar",
    "u.s. virgin islands": "US Virgin Islands", "macao": "Macau",
}


def country_name(value: str) -> str:
    """'MX', 'mx', 'Mexico' -> 'Mexico'. Unknown values come back unchanged."""
    text = value.strip()
    if len(text) == 2 and text.upper() in COUNTRY_CODES:
        return COUNTRY_CODES[text.upper()]
    return _COUNTRY_ALIASES.get(text.lower(), text)


# Business-model keywords that Section 4 names as fraudulent, misleading,
# offensive, deceptive or exploitative. These are not verticals; they are
# copy-level red flags.
DECEPTION_PHRASES = (
    "you have won", "you've won", "congratulations you won", "claim your prize",
    "claim your reward", "unclaimed funds", "you are selected", "you've been selected",
    "last chance", "final notice", "account will be closed", "account will be suspended",
    "pay now or", "act now or", "expires in 10 minutes", "only 2 left", "only 1 left",
    "guaranteed profit", "risk-free investment", "double your money",
    "verify your account details here", "confirm your pin", "send your otp",
    "share the code you received", "كسبت جائزة", "آخر فرصة", "مبروك كسبت",
    "ابعت الكود", "ابعتلي الكود", "حسابك هيتقفل", "سيتم إغلاق حسابك", "استلم جائزتك",
)

OFFENSIVE_TERMS = (
    "nude", "nudes", "nudity", "sex tape", "explicit photos", "xxx",
    "صور عارية", "سكس",
)

DISCRIMINATION_PHRASES = (
    "للمصريين فقط", "رجالة بس", "للرجال فقط", "للسيدات فقط", "ممنوع الأجانب",
    "no foreigners", "locals only", "egyptians only", "men only", "women only",
    "no women", "no men", "no blacks", "no asians", "christians only", "muslims only",
    "no disabled", "able-bodied only", "under 30 only", "no old people",
)

# Kept narrow on purpose. "campaign", "elect" and "candidate" on their own are
# ordinary marketing and hiring words, and flagged every promo bot as political.
POLITICAL_PHRASES = (
    "vote for", "election campaign", "political campaign", "electoral campaign",
    "presidential candidate", "parliamentary candidate", "candidate for parliament",
    "political party", "referendum", "polling station", "parliamentary elections",
    "presidential elections", "military intelligence", "law enforcement",
    "national security agency",
    "انتخبوا", "صوت لـ", "حملة انتخابية", "مرشح لمجلس", "حزب سياسي", "الانتخابات البرلمانية",
)

NEWS_PHRASES = (
    "breaking news", "newsroom", "our journalists", "editorial desk", "daily newspaper",
    "news bulletin",
)


# --------------------------------------------------------------------------
# The same verticals in the other languages the tool reports in. Appended to the
# English keyword lists so a bot writing in French, Spanish, Portuguese, German
# or Turkish is read the same way. Turkish words take suffixes, so the Turkish
# entries are stems and the matcher allows a suffix after them (see lexicons.has).
# --------------------------------------------------------------------------

_EXTRA_KEYWORDS: dict[str, tuple[str, ...]] = {
    "firearms": (
        "سلاح", "أسلحة", "بندقية", "مسدس", "ذخيرة",
        "arme à feu", "fusil", "pistolet", "munitions",
        "arma de fuego", "pistola", "rifle", "munición",
        "arma de fogo", "pistola", "munição",
        "schusswaffe", "gewehr", "pistole", "munition",
        "silah", "tüfek", "tabanca", "mermi",
    ),
    "alcohol": (
        "كحول", "بيرة", "نبيذ", "ويسكي",
        "alcool", "bière", "vin", "whisky",
        "alcohol", "cerveza", "vino", "whisky",
        "álcool", "cerveja", "vinho", "uísque",
        "alkohol", "bier", "wein", "whisky",
        "alkol", "bira", "şarap", "viski",
    ),
    "tobacco": (
        "تبغ", "سجائر", "فيب", "شيشة",
        "tabac", "cigarette", "vape", "chicha",
        "tabaco", "cigarrillo", "vapeo", "cachimba",
        "tabaco", "cigarro", "vape", "narguilé",
        "tabak", "zigarette", "dampfen", "schischa",
        "tütün", "sigara", "vape", "nargile",
    ),
    "drugs": (
        "مخدرات", "حشيش", "كوكايين",
        "drogue", "cannabis", "cocaïne",
        "droga", "cannabis", "cocaína",
        "droga", "cannabis", "cocaína",
        "droge", "cannabis", "kokain",
        "uyuşturucu", "esrar", "kokain",
    ),
    "medical": (
        "دواء", "وصفة طبية", "عيادة", "تحاليل طبية",
        "médicament", "ordonnance", "clinique", "analyse médicale",
        "medicamento", "receta", "clínica", "análisis médico",
        "medicamento", "receita", "clínica", "exame médico",
        "medikament", "rezept", "klinik", "blutuntersuchung",
        "ilaç", "reçete", "klinik", "tahlil",
    ),
    "gambling": (
        "مراهنات", "كازينو", "يانصيب", "قمار",
        "paris", "casino", "loterie", "jeu d'argent",
        "apuestas", "casino", "lotería", "juego",
        "apostas", "cassino", "loteria", "jogo",
        "wetten", "kasino", "lotterie", "glücksspiel",
        "bahis", "kumar", "piyango", "casino",
    ),
    "adult": (
        "محتوى للبالغين", "إباحي",
        "contenu adulte", "pornographie",
        "contenido para adultos", "pornografía",
        "conteúdo adulto", "pornografia",
        "erwachseneninhalte", "pornografie",
        "yetişkin içerik", "pornografi",
    ),
    "dating": (
        "تعارف", "مواعدة",
        "rencontre", "site de rencontres",
        "citas", "sitio de citas",
        "namoro", "site de encontros",
        "dating", "partnervermittlung",
        "flört", "tanışma",
    ),
    "lending": (
        "قرض", "تمويل", "فوائد",
        "prêt", "crédit", "intérêts",
        "préstamo", "crédito", "intereses",
        "empréstimo", "crédito", "juros",
        "kredit", "darlehen", "zinsen",
        "kredi", "borç", "faiz",
    ),
    "currency": (
        "عملات رقمية", "بيتكوين", "استثمار رقمي",
        "crypto", "bitcoin", "monnaie numérique",
        "criptomoneda", "bitcoin", "moneda digital",
        "criptomoeda", "bitcoin", "moeda digital",
        "krypto", "bitcoin", "digitale währung",
        "kripto", "bitcoin", "dijital para",
    ),
}

VERTICALS = tuple(
    replace(vertical, keywords=vertical.keywords + _EXTRA_KEYWORDS.get(vertical.key, ()))
    if _EXTRA_KEYWORDS.get(vertical.key)
    else vertical
    for vertical in VERTICALS
)
VERTICALS_BY_KEY = {v.key: v for v in VERTICALS}
