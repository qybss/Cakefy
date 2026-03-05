from decimal import Decimal, ROUND_HALF_UP

LANGUAGE_OPTIONS = {
    "en": "English",
    "ru": "Русский",
    "pt": "Português",
}

CURRENCY_OPTIONS = {
    "RUB": {"symbol": "₽", "rate": Decimal("1")},
    "EUR": {"symbol": "€", "rate": Decimal("0.0105")},
    "USD": {"symbol": "$", "rate": Decimal("0.0115")},
}

STATUS_LABELS = {
    "new": {"ru": "Новый", "en": "New", "pt": "Novo"},
    "in_progress": {"ru": "В работе", "en": "In Progress", "pt": "Em andamento"},
    "done": {"ru": "Готов", "en": "Done", "pt": "Pronto"},
    "delivered": {"ru": "Выдан", "en": "Delivered", "pt": "Entregue"},
}


def pick_lang(request):
    lang = request.GET.get("lang") or request.session.get("lang") or "en"
    if lang not in LANGUAGE_OPTIONS:
        lang = "en"
    request.session["lang"] = lang
    return lang


def pick_currency(request):
    currency = request.GET.get("currency") or request.session.get("currency") or "RUB"
    if currency not in CURRENCY_OPTIONS:
        currency = "RUB"
    request.session["currency"] = currency
    return currency


def status_label(code, lang):
    return STATUS_LABELS.get(code, {}).get(lang) or STATUS_LABELS.get(code, {}).get("en") or code


def status_choices(lang):
    return [(key, status_label(key, lang)) for key in STATUS_LABELS]


def convert_money(amount, currency):
    if amount is None:
        amount = Decimal("0")
    if not isinstance(amount, Decimal):
        amount = Decimal(str(amount))
    value = amount * CURRENCY_OPTIONS[currency]["rate"]
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def format_money(amount, currency):
    converted = convert_money(amount, currency)
    symbol = CURRENCY_OPTIONS[currency]["symbol"]
    return f"{converted} {symbol}"


def tr(lang, ru, en, pt):
    if lang == "ru":
        return ru
    if lang == "pt":
        return pt
    return en
