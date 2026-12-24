"""Parsing the bot description into something the rules can read.

Two input shapes are accepted:

* a JSON bot spec (see samples/ and the README for the schema), and
* plain text, where the tool only checks message copy.

Nothing here talks to WhatsApp. The tool never sees your account; it reads a
file you give it.
"""

from __future__ import annotations

import csv
import io

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable


class SpecError(ValueError):
    """Raised when the input file is not a usable bot spec."""


@dataclass
class TextUnit:
    """A piece of customer-facing copy, with a human-readable location."""

    location: str
    text: str


@dataclass
class Node:
    type: str
    text: str = ""
    template: str = ""
    field_name: str = ""
    channel: str = ""
    options: tuple[str, ...] = ()
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def label(self) -> str:
        if self.template:
            return f"{self.type} ({self.template})"
        return self.type


@dataclass
class Flow:
    id: str
    name: str
    trigger: str = "inbound_message"
    audience_source: str = "unknown"
    audience_size: int | None = None
    opt_in_collected: bool | None = None
    opt_in_scope: tuple[str, ...] = ()
    opt_in_record: str = ""  # where the proof of each opt-in is kept, when the spec says
    keywords: tuple[str, ...] = ()
    nodes: list[Node] = field(default_factory=list)

    @property
    def is_outbound(self) -> bool:
        return self.trigger in {"broadcast", "scheduled", "api", "campaign", "import"}


@dataclass
class Button:
    type: str  # quick_reply | url | phone_number | copy_code | otp | flow | catalog | other
    text: str = ""
    url: str = ""
    phone_number: str = ""
    example: str = ""


@dataclass
class Card:
    """One card of a media card carousel template."""
    header_format: str = ""
    has_sample: bool = False
    body: str = ""
    buttons: list[Button] = field(default_factory=list)
    kinds: tuple[str, ...] = ()  # the component types the card carries, in order


@dataclass
class Template:
    name: str
    category: str = "marketing"
    body: str = ""
    language: str = "en"
    header: str = ""
    header_format: str = ""  # text | image | video | document | location | ""
    footer: str = ""
    buttons: list[Button] = field(default_factory=list)
    examples: tuple[str, ...] = ()
    status: str = ""  # approved | pending | rejected | paused | disabled | ""
    category_declared: bool = True
    meta_format: bool = False  # read from Meta's own components JSON
    header_sample: bool = False  # a media header carries example.header_handle
    cards: list[Card] = field(default_factory=list)  # a carousel template's cards
    carousel: bool = False
    offer_text: str | None = None  # a limited-time offer template's offer line
    offer_expires: bool = False

    def all_text(self) -> str:
        parts = [self.header, self.body, self.footer, self.offer_text or ""]
        parts.extend(button.text for button in self.buttons)
        for card in self.cards:
            parts.append(card.body)
            parts.extend(button.text for button in card.buttons)
        return "\n".join(part for part in parts if part)


@dataclass
class Bot:
    business_name: str = ""
    channel: str = "cloud_api"  # cloud_api | business_app | unknown
    profile: dict[str, Any] = field(default_factory=dict)
    flows: list[Flow] = field(default_factory=list)
    templates: list[Template] = field(default_factory=list)
    data_collection: list[dict[str, Any]] = field(default_factory=list)
    messages: list[TextUnit] = field(default_factory=list)
    source: str = ""
    extra: dict[str, Any] = field(default_factory=dict)
    text_only: bool = False  # plain message copy: only the copy rules apply
    templates_only: bool = False  # a template export: no profile or flows to check

    # -- construction ---------------------------------------------------
    @classmethod
    def from_dict(cls, data: Any, source: str = "") -> "Bot":
        # A bare list of templates, or the {"data": [...]} shape the Graph API
        # returns for GET /<WABA_ID>/message_templates, is a templates-only spec.
        data = cls.normalised_spec(data)

        business = data.get("business") or {}
        if business and not isinstance(business, dict):
            raise SpecError("'business' must be an object")

        profile = business.get("profile") or data.get("profile") or {}
        if not isinstance(profile, dict):
            raise SpecError("'business.profile' must be an object")

        bot = cls(
            business_name=str(business.get("name") or data.get("name") or ""),
            channel=_norm_channel(data.get("channel") or business.get("channel") or "cloud_api"),
            profile=profile,
            source=source,
            extra={**{k: v for k, v in business.items() if k not in {"profile", "name", "channel"}},
                   **{k: v for k, v in data.items() if k in {"sending_method", "ignore_rules"}}},
        )

        for index, raw_flow in enumerate(_as_list(data.get("flows"), "flows")):
            bot.flows.append(_parse_flow(raw_flow, index))

        for index, raw_template in enumerate(_as_list(data.get("templates"), "templates")):
            if isinstance(raw_template, str):
                raw_template = {"name": f"template_{index + 1}", "body": raw_template}
            if not isinstance(raw_template, dict):
                raise SpecError(f"templates[{index}] must be an object or a string")
            bot.templates.append(_parse_template(raw_template, index))

        for index, item in enumerate(_as_list(data.get("data_collection"), "data_collection")):
            if isinstance(item, str):
                item = {"field": item}
            if not isinstance(item, dict):
                raise SpecError(f"data_collection[{index}] must be an object or a string")
            bot.data_collection.append(item)

        for index, text in enumerate(_as_list(data.get("messages"), "messages")):
            if isinstance(text, dict):
                text = text.get("text") or text.get("body") or ""
            bot.messages.append(TextUnit(location=f"messages[{index}]", text=str(text)))

        bot.templates_only = not business and not bot.flows and bool(bot.templates) and not bot.profile
        return bot

    @staticmethod
    def normalised_spec(data: Any) -> dict[str, Any]:
        """The same input shapes from_dict accepts, as one spec dict."""
        if isinstance(data, list):
            return {"templates": data}
        if isinstance(data, dict) and "templates" not in data and isinstance(data.get("data"), list):
            return {**{k: v for k, v in data.items() if k not in {"data", "paging"}}, "templates": data["data"]}
        if isinstance(data, dict) and "components" in data and "flows" not in data and "templates" not in data:
            return {"templates": [data]}
        if not isinstance(data, dict):
            raise SpecError("the spec must be a JSON object at the top level")
        return data

    @classmethod
    def from_text(cls, text: str, source: str = "") -> "Bot":
        bot = cls(source=source, text_only=True)
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        blocks = [b.strip() for b in re.split(r"\n[ \t]*\n", text) if b.strip()]
        if not blocks:
            blocks = [text.strip()] if text.strip() else []
        for index, block in enumerate(blocks, start=1):
            bot.messages.append(TextUnit(location=f"message block {index}", text=block))
        return bot

    # -- reading --------------------------------------------------------
    def text_units(self) -> Iterable[TextUnit]:
        """Every piece of customer-facing copy, with where it came from."""
        for key in ("about", "description", "greeting", "away_message", "catalog_note"):
            value = self.profile.get(key)
            if isinstance(value, str) and value.strip():
                yield TextUnit(f"profile.{key}", value)

        for flow in self.flows:
            for index, node in enumerate(flow.nodes, start=1):
                if node.text.strip():
                    yield TextUnit(
                        f'flow "{flow.name}" step {index} ({node.type})', node.text
                    )

        for template in self.templates:
            where = f'template "{template.name}" ({template.category})'
            if template.header.strip():
                yield TextUnit(f"{where} header", template.header)
            if template.body.strip():
                yield TextUnit(where, template.body)
            if template.footer.strip():
                yield TextUnit(f"{where} footer", template.footer)
            if template.offer_text and template.offer_text.strip():
                yield TextUnit(f"{where} offer", template.offer_text)
            for number, card in enumerate(template.cards, start=1):
                if card.body.strip():
                    yield TextUnit(f"{where} card {number}", card.body)
            for number, button in enumerate(template.buttons, start=1):
                if button.text.strip():
                    yield TextUnit(f"{where} button {number}", button.text)

        for flow in self.flows:
            for index, node in enumerate(flow.nodes, start=1):
                for number, option in enumerate(node.options, start=1):
                    yield TextUnit(
                        f'flow "{flow.name}" step {index} option {number}', option
                    )

        for item in self.data_collection:
            purpose = str(item.get("purpose") or "")
            label = str(item.get("field") or "unnamed field")
            if purpose.strip():
                yield TextUnit(f"data_collection.{label}.purpose", purpose)

        yield from self.messages

    def template(self, name: str) -> "Template | None":
        for template in self.templates:
            if template.name == name:
                return template
        return None

    def all_copy(self) -> str:
        return "\n".join(unit.text for unit in self.text_units())

    def profile_value(self, *keys: str) -> str:
        for key in keys:
            value = self.profile.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return ""

    @property
    def operating_countries(self) -> list[str]:
        raw = self.profile.get("operating_countries") or self.profile.get("countries") or []
        if isinstance(raw, str):
            raw = [part.strip() for part in raw.split(",")]
        return [str(item).strip() for item in raw if str(item).strip()]

    @property
    def declared_verticals(self) -> list[str]:
        raw = self.profile.get("verticals") or self.profile.get("vertical") or []
        if isinstance(raw, str):
            raw = [part.strip() for part in raw.split(",")]
        return [str(item).strip().lower() for item in raw if str(item).strip()]


def _as_list(value: Any, name: str) -> list[Any]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise SpecError(f"'{name}' must be a list")
    return value


def _parse_flow(raw: Any, index: int) -> Flow:
    if not isinstance(raw, dict):
        raise SpecError(f"flows[{index}] must be an object")

    flow_id = str(raw.get("id") or raw.get("name") or f"flow_{index + 1}")
    audience = raw.get("audience") or {}
    if isinstance(audience, str):
        audience = {"source": audience}
    if not isinstance(audience, dict):
        raise SpecError(f"flows[{index}].audience must be an object or a string")

    opt_in = raw.get("opt_in") or {}
    if isinstance(opt_in, bool):
        opt_in = {"collected": opt_in}
    if not isinstance(opt_in, dict):
        raise SpecError(f"flows[{index}].opt_in must be an object or a boolean")

    scope = _str_list(opt_in.get("scope"))

    nodes: list[Node] = []
    for node_index, raw_node in enumerate(_as_list(raw.get("nodes"), f"flows[{index}].nodes")):
        if isinstance(raw_node, str):
            raw_node = {"type": "send_text", "text": raw_node}
        if not isinstance(raw_node, dict):
            raise SpecError(f"flows[{index}].nodes[{node_index}] must be an object or a string")
        options = raw_node.get("buttons") or raw_node.get("options") or raw_node.get("rows") or []
        if isinstance(options, (str, dict)):
            options = [options]
        option_texts = []
        for option in options if isinstance(options, list) else []:
            if isinstance(option, dict):
                option = option.get("text") or option.get("title") or option.get("label") or ""
            if str(option).strip():
                option_texts.append(str(option))
        nodes.append(
            Node(
                type=str(raw_node.get("type") or "send_text").strip().lower(),
                text=str(raw_node.get("text") or raw_node.get("body") or ""),
                template=str(raw_node.get("template") or ""),
                field_name=str(raw_node.get("field") or ""),
                channel=str(raw_node.get("channel") or ""),
                options=tuple(option_texts),
                raw=raw_node,
            )
        )

    audience_size = _as_int(audience.get("size") or raw.get("audience_size"))

    keywords = _str_list(raw.get("keywords"))

    collected = _as_bool(opt_in.get("collected"))
    record = ""
    for key in ("record", "records", "proof", "evidence", "logged", "log", "stored", "timestamp", "collected_at"):
        value = opt_in.get(key)
        if value not in (None, "", False, [], {}):
            record = str(value)[:200]
            break
    return Flow(
        id=flow_id,
        name=str(raw.get("name") or flow_id),
        trigger=str(raw.get("trigger") or "inbound_message").strip().lower(),
        audience_source=str(audience.get("source") or "unknown").strip().lower().replace(" ", "_").replace("-", "_"),
        audience_size=audience_size,
        opt_in_collected=collected,
        opt_in_scope=tuple(str(item) for item in scope),
        opt_in_record=record,
        keywords=tuple(str(item) for item in keywords),
        nodes=nodes,
    )


def _str_list(value: Any) -> list[str]:
    if value is None or value is False or value == "":
        return []
    if isinstance(value, (list, tuple)):
        return [str(item) for item in value if item is not None and str(item).strip()]
    return [str(value)]


_TRUE = {"true", "yes", "y", "1", "on", "نعم", "ايوه", "أيوه", "اه"}
_FALSE = {"false", "no", "n", "0", "off", "none", "null", "لا", "مفيش"}


def _as_bool(value: Any) -> bool | None:
    """JSON booleans, and the strings people actually type: "false" must not read as True."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    text = str(value).strip().lower()
    if text in _TRUE:
        return True
    if text in _FALSE:
        return False
    return None


def _as_int(value: Any) -> int | None:
    """12000, "12000", "12,000", "12 000", "12k" all read as a number."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value).strip().lower().replace(",", "").replace("_", "").replace(" ", "")
    multiplier = 1
    if text.endswith("k"):
        multiplier, text = 1000, text[:-1]
    elif text.endswith("m"):
        multiplier, text = 1_000_000, text[:-1]
    try:
        return int(float(text) * multiplier)
    except ValueError:
        return None


def _norm_channel(value: Any) -> str:
    text = str(value or "").strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "api": "cloud_api", "cloud": "cloud_api", "business_api": "cloud_api",
        "whatsapp_business_api": "cloud_api", "on_premises": "cloud_api", "platform": "cloud_api",
        "app": "business_app", "whatsapp_business_app": "business_app", "wa_business_app": "business_app",
        "smb_app": "business_app",
    }
    return aliases.get(text, text or "cloud_api")


_BUTTON_TYPES = {
    "quick_reply": "quick_reply", "reply": "quick_reply", "url": "url", "cta_url": "url",
    "phone_number": "phone_number", "phone": "phone_number", "call": "phone_number",
    "copy_code": "copy_code", "otp": "otp", "flow": "flow", "catalog": "catalog",
    "mpm": "catalog", "voice_call": "phone_number",
}


def _parse_card(raw: Any) -> Card:
    card = Card()
    components = raw.get("components") if isinstance(raw, dict) else None
    kinds = []
    for component in components if isinstance(components, list) else []:
        if not isinstance(component, dict):
            continue
        kind = str(component.get("type") or "").strip().upper()
        kinds.append(kind)
        if kind == "HEADER":
            card.header_format = str(component.get("format") or "").lower()
            example = component.get("example")
            card.has_sample = isinstance(example, dict) and bool(example.get("header_handle"))
        elif kind == "BODY":
            card.body = str(component.get("text") or "")
        elif kind == "BUTTONS":
            buttons = component.get("buttons")
            card.buttons = [_parse_button(b) for b in buttons] if isinstance(buttons, list) else []
    card.kinds = tuple(kinds)
    return card


def _parse_button(raw: Any) -> Button:
    if isinstance(raw, str):
        return Button(type="quick_reply", text=raw)
    if not isinstance(raw, dict):
        return Button(type="other")
    kind = str(raw.get("type") or "quick_reply").strip().lower()
    example = raw.get("example") or ""
    if isinstance(example, list):
        example = example[0] if example else ""
    return Button(
        type=_BUTTON_TYPES.get(kind, kind),
        text=str(raw.get("text") or raw.get("title") or ""),
        url=str(raw.get("url") or ""),
        phone_number=str(raw.get("phone_number") or raw.get("phone") or ""),
        example=str(example),
    )


def _flatten_examples(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, dict):
        out: list[str] = []
        for item in value.values():
            out.extend(_flatten_examples(item))
        return out
    if isinstance(value, (list, tuple)):
        out = []
        for item in value:
            out.extend(_flatten_examples(item))
        return out
    return [str(value)]


TEMPLATE_CSV_COLUMNS = {
    "name": ("name", "template", "template_name", "element_name"),
    "language": ("language", "lang", "locale"),
    "category": ("category", "type"),
    "header": ("header", "header_text", "title"),
    "body": ("body", "body_text", "text", "message", "content"),
    "footer": ("footer", "footer_text"),
    "buttons": ("buttons", "button", "buttons_text", "cta"),
    "examples": ("examples", "example", "samples", "sample_values", "variables"),
    "status": ("status",),
    "rejected_reason": ("rejected_reason", "reason", "rejection_reason"),
    "previous_category": ("previous_category", "submitted_category"),
}


def looks_like_template_csv(text: str) -> bool:
    """A sheet of templates: a header row with a body column and a name column."""
    stripped = (text or "").lstrip("\ufeff").lstrip()
    if not stripped or stripped[:1] in "{[":
        return False
    first = stripped.splitlines()[0]
    delimiter = ";" if first.count(";") > first.count(",") else ("\t" if "\t" in first else ",")
    try:
        cells = {cell.strip().strip('"').lower() for cell in next(csv.reader([first], delimiter=delimiter))}
    except (csv.Error, StopIteration):
        return False
    return bool(cells & set(TEMPLATE_CSV_COLUMNS["body"])) and bool(cells & set(TEMPLATE_CSV_COLUMNS["name"]))


def templates_from_csv(text: str) -> dict[str, Any]:
    try:
        return _templates_from_csv(text)
    except csv.Error as exc:
        raise SpecError(f"the template sheet could not be read as CSV: {exc}") from exc


def templates_to_csv(spec: dict[str, Any]) -> str:
    """The template set as a sheet, in the columns templates_from_csv reads."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["name", "language", "category", "header", "body", "footer", "buttons", "examples"])
    for raw in spec.get("templates") or []:
        if not isinstance(raw, dict):
            continue
        template = _parse_template(raw, 0)
        buttons = []
        for button in template.buttons:
            if button.type == "url" and button.url:
                buttons.append(f"{button.text}={button.url}")
            elif button.type == "phone_number" and button.phone_number:
                buttons.append(f"{button.text}={button.phone_number}")
            elif button.type in {"copy_code", "otp"}:
                buttons.append(f"{button.text or 'Copy code'}=copy_code")
            else:
                buttons.append(button.text)
        writer.writerow([template.name, template.language, template.category, template.header,
                         template.body.replace("\n", "\\n"), template.footer, " | ".join(buttons),
                         "|".join(template.examples)])
    return out.getvalue()


def _templates_from_csv(text: str) -> dict[str, Any]:
    """CSV, semicolon or tab separated: one template per row, the columns named as a team keeps them.

    Buttons are separated by "|" ("Track order | Talk to us"); a cell that starts with http is a URL
    button, one that starts with + a phone button, anything else a quick reply. Examples are
    separated by "|" too, in placeholder order."""
    stripped = text.lstrip("\ufeff")
    first = stripped.lstrip().splitlines()[0] if stripped.strip() else ""
    delimiter = ";" if first.count(";") > first.count(",") else ("\t" if "\t" in first else ",")
    reader = csv.DictReader(io.StringIO(stripped.lstrip()), delimiter=delimiter)
    if not reader.fieldnames:
        raise SpecError("the CSV has no header row")
    lookup = {}
    for name in reader.fieldnames:
        key = str(name or "").strip().lower()
        for field_name, aliases in TEMPLATE_CSV_COLUMNS.items():
            if key in aliases and field_name not in lookup:
                lookup[field_name] = name
    templates = []
    for number, row in enumerate(reader, start=2):
        if number > 5001:
            raise SpecError("the CSV has more than 5,000 templates; split it")
        def cell(field_name: str) -> str:
            column = lookup.get(field_name)
            return str(row.get(column) or "").strip() if column else ""
        body = cell("body")
        if not body and not cell("name"):
            continue
        record: dict[str, Any] = {
            "name": cell("name") or f"row_{number}",
            "language": cell("language") or "en",
            "category": cell("category").lower() or "marketing",
            "body": body.replace("\\n", "\n"),
        }
        for optional in ("header", "footer", "status", "rejected_reason", "previous_category"):
            if cell(optional):
                record[optional] = cell(optional)
        buttons = []
        for label in (part.strip() for part in cell("buttons").split("|")):
            if not label:
                continue
            target = ""
            if "=" in label:
                label, target = (piece.strip() for piece in label.split("=", 1))
            if target.lower() in {"otp", "copy_code", "copy code"} or (
                    not target and label.lower() in {"copy code", "copy", "نسخ الكود", "انسخ الكود"}):
                buttons.append({"type": "copy_code", "text": label})
            elif target.lower().startswith("http"):
                buttons.append({"type": "url", "text": label, "url": target})
            elif target.startswith("+"):
                buttons.append({"type": "phone_number", "text": label, "phone_number": target})
            else:
                buttons.append({"type": "quick_reply", "text": label})
        if buttons:
            record["buttons"] = buttons
        examples = [part.strip() for part in cell("examples").split("|") if part.strip()]
        if examples:
            record["examples"] = examples
        templates.append(record)
    if not templates:
        raise SpecError("the CSV has a header row but no templates")
    return {"templates": templates, "_from_csv": True}


def _parse_template(raw: dict[str, Any], index: int) -> Template:
    """Our simple shape, or Meta's own template JSON with a components array."""
    declared = bool(raw.get("category"))
    template = Template(
        name=str(raw.get("name") or f"template_{index + 1}"),
        category=str(raw.get("category") or "marketing").strip().lower(),
        body=str(raw.get("body") or raw.get("text") or ""),
        language=str(raw.get("language") or "en"),
        header=str(raw.get("header") or "") if not isinstance(raw.get("header"), dict) else "",
        footer=str(raw.get("footer") or ""),
        status=str(raw.get("status") or "").strip().lower(),
        category_declared=declared,
    )
    if isinstance(raw.get("header"), dict):
        template.header = str(raw["header"].get("text") or "")
        template.header_format = str(raw["header"].get("format") or "text").lower()
    elif template.header:
        template.header_format = "text"
    if raw.get("header_format"):
        template.header_format = str(raw["header_format"]).lower()

    buttons = raw.get("buttons") or []
    if isinstance(buttons, (str, dict)):
        buttons = [buttons]
    template.buttons = [_parse_button(b) for b in buttons] if isinstance(buttons, list) else []
    examples = _flatten_examples(raw.get("examples") or raw.get("example"))

    components = raw.get("components")
    if isinstance(components, list):
        template.meta_format = True
        for component in components:
            if not isinstance(component, dict):
                continue
            kind = str(component.get("type") or "").strip().upper()
            if kind == "HEADER":
                template.header_format = str(component.get("format") or "TEXT").lower()
                template.header = str(component.get("text") or "")
                example = component.get("example")
                if isinstance(example, dict):
                    examples.extend(_flatten_examples(example.get("header_text")))
                    template.header_sample = bool(example.get("header_handle"))
            elif kind == "CAROUSEL":
                template.carousel = True
                cards = component.get("cards")
                for raw_card in cards if isinstance(cards, list) else []:
                    template.cards.append(_parse_card(raw_card))
            elif kind == "LIMITED_TIME_OFFER":
                offer = component.get("limited_time_offer")
                offer = offer if isinstance(offer, dict) else {}
                template.offer_text = str(offer.get("text") or "")
                template.offer_expires = bool(offer.get("has_expiration"))
            elif kind == "BODY":
                template.body = str(component.get("text") or "")
                example = component.get("example")
                if isinstance(example, dict):
                    examples.extend(_flatten_examples(example.get("body_text")))
            elif kind == "FOOTER":
                template.footer = str(component.get("text") or "")
            elif kind == "BUTTONS":
                buttons_ = component.get("buttons")
                for button in buttons_ if isinstance(buttons_, list) else []:
                    template.buttons.append(_parse_button(button))
    template.examples = tuple(e for e in examples if e.strip())
    return template


def load(path: str | Path) -> Bot:
    path = Path(path)
    if not path.exists():
        raise SpecError(f"no such file: {path}")
    if path.is_dir():
        raise SpecError(f"{path} is a folder; pass a .json spec or a text file")
    raw = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() in {".json"} or raw.lstrip()[:1] in {"{", "["}:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise SpecError(
                f"{path.name} is not valid JSON: {exc.msg} at line {exc.lineno}, "
                f"column {exc.colno}"
            ) from exc
        return Bot.from_dict(data, source=str(path))
    return Bot.from_text(raw, source=str(path))
