"""Automatic fixes: rewrite the spec so the mechanical problems are gone.

Only changes that are safe to make without knowing the business are made here:
renumbering placeholders, moving a selling "utility" template to marketing,
adding the stop line and the opt-out and human-handoff flows, turning free-form
broadcast steps into template drafts, and so on. Anything that needs a real
fact (an opt-in record, a privacy policy URL, a licence) is listed as a manual
step and never invented, because an invented value would make the check pass
while the bot is still at risk.

The input dict is never modified; a corrected copy comes back with a change log.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from typing import Any

from . import engine, model, rules
from . import templates as tpl


@dataclass
class FixResult:
    spec: dict[str, Any]
    changes: list[str] = field(default_factory=list)
    manual: list[str] = field(default_factory=list)
    before: engine.Result | None = None
    after: engine.Result | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "changes": self.changes,
            "manual": self.manual,
            "score_before": self.before.score if self.before else None,
            "score_after": self.after.score if self.after else None,
            "spec": self.spec,
        }


STOP_FOOTER = "Reply STOP to opt out"
STOP_FOOTER_AR = "للإلغاء اكتب إلغاء"


def _snake(name: str) -> str:
    text = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    return text or "template"


def _strip_emoji_markup(text: str) -> str:
    text = tpl.EMOJI.sub("", text)
    text = re.sub(r"[*_~`]", "", text)
    return " ".join(text.split())


def _renumber(text: str, mapping: dict[str, str]) -> str:
    return tpl.VAR.sub(lambda m: "{{" + mapping.get(m.group(1).strip(), m.group(1).strip()) + "}}", text)


def _fix_variables(body: str, authentication: bool = False) -> tuple[str, list[str]]:
    notes: list[str] = []
    names = tpl.variables(body)
    if names and all(n.isdigit() for n in names):
        order: list[str] = []
        for n in names:
            if n not in order:
                order.append(n)
        mapping = {old: str(i) for i, old in enumerate(order, start=1)}
        if any(k != v for k, v in mapping.items()):
            body = _renumber(body, mapping)
            notes.append("renumbered placeholders to run {{1}}, {{2}}... in order")
    stripped = body.strip()
    # Meta's own authentication text opens with the code placeholder; leave it as it is.
    if stripped and tpl.VAR.match(stripped) and not authentication:
        greeting = "أهلا" if _is_arabic(stripped) else "Hi"
        body = f"{greeting} {stripped}"
        notes.append(f'added "{greeting}" so the body does not open with a placeholder')
        stripped = body
    if stripped and re.search(r"\}\}$", stripped):
        body = stripped + "."
        notes.append("added a full stop so the body does not end with a placeholder")
    if re.search(r"\}\}\s*\{\{", body):
        body = re.sub(r"\}\}\s*\{\{", "}} - {{", body)
        notes.append("separated two placeholders that touched")
    return body, notes


def _is_arabic(text: str) -> bool:
    return bool(re.search(r"[\u0600-\u06ff]", text or ""))


def _template_entries(spec: dict[str, Any]) -> list[dict[str, Any]]:
    templates = spec.get("templates")
    return [t for t in templates if isinstance(t, dict)] if isinstance(templates, list) else []


def _components(entry: dict[str, Any]) -> list[dict[str, Any]]:
    comps = entry.get("components")
    return [c for c in comps if isinstance(c, dict)] if isinstance(comps, list) else []


def _body_of(entry: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
    """The body text and, for Meta's format, the component dict that holds it."""
    for component in _components(entry):
        if str(component.get("type", "")).upper() == "BODY":
            return str(component.get("text") or ""), component
    return str(entry.get("body") or entry.get("text") or ""), None


def _set_body(entry: dict[str, Any], component: dict[str, Any] | None, text: str) -> None:
    if component is not None:
        component["text"] = text
    elif "text" in entry and "body" not in entry:
        entry["text"] = text
    else:
        entry["body"] = text


def _fix_templates(spec: dict[str, Any], out: FixResult) -> None:
    for entry in _template_entries(spec):
        name = str(entry.get("name") or "")
        label = f'template "{name}"'
        parsed = model._parse_template(entry, 0)

        if name and not tpl.NAME_OK.match(name):
            entry["name"] = _snake(name)
            out.changes.append(f'{label}: renamed to "{entry["name"]}"')
            flows_ = spec.get("flows") if isinstance(spec.get("flows"), list) else []
            for flow in flows_:
                nodes_ = flow.get("nodes") if isinstance(flow, dict) else None
                for node in nodes_ if isinstance(nodes_, list) else []:
                    if isinstance(node, dict) and node.get("template") == name:
                        node["template"] = entry["name"]
            label = f'template "{entry["name"]}"'

        body, component = _body_of(entry)
        new_body, notes = _fix_variables(
            body, authentication=str(entry.get("category") or "").strip().lower() == "authentication")
        if new_body != body:
            _set_body(entry, component, new_body)
            out.changes.extend(f"{label}: {note}" for note in notes)

        category = parsed.category
        if tpl.is_otp_like(parsed) and category in {"marketing", "utility"}:
            entry["category"] = "AUTHENTICATION" if parsed.meta_format else "authentication"
            category = "authentication"
            out.changes.append(f"{label}: category changed to authentication (it sends a passcode)")
        elif category in {"utility", "authentication"} and rules._is_promotional(parsed.all_text()):
            entry["category"] = "MARKETING" if parsed.meta_format else "marketing"
            category = "marketing"
            out.changes.append(
                f"{label}: category changed to marketing (it sells; Meta would refile it anyway)"
            )

        # header and footer: one plain line
        for key in ("header", "footer"):
            value = entry.get(key)
            if isinstance(value, str) and value:
                cleaned = _strip_emoji_markup(value)
                if key == "footer":
                    cleaned = tpl.VAR.sub("", cleaned).strip()
                limit = tpl.LIMITS[key]
                if len(cleaned) > limit:
                    cleaned = cleaned[: limit - 1].rstrip() + "…"
                if cleaned != value:
                    entry[key] = cleaned
                    out.changes.append(f"{label}: cleaned the {key} (emoji, markup, length, placeholders)")
        for component_ in _components(entry):
            kind = str(component_.get("type") or "").upper()
            if kind in {"HEADER", "FOOTER"} and isinstance(component_.get("text"), str):
                value = component_["text"]
                if kind == "HEADER" and str(component_.get("format") or "TEXT").upper() != "TEXT":
                    continue
                cleaned = _strip_emoji_markup(value)
                if kind == "FOOTER":
                    cleaned = tpl.VAR.sub("", cleaned).strip()
                limit = tpl.LIMITS[kind.lower()]
                if len(cleaned) > limit:
                    cleaned = cleaned[: limit - 1].rstrip() + "…"
                if cleaned != value:
                    component_["text"] = cleaned
                    out.changes.append(f"{label}: cleaned the {kind.lower()}")

        # button text length
        buttons: list[dict[str, Any]] = []
        if isinstance(entry.get("buttons"), list):
            buttons = [b for b in entry["buttons"] if isinstance(b, dict)]
        for component_ in _components(entry):
            if str(component_.get("type") or "").upper() == "BUTTONS" and isinstance(component_.get("buttons"), list):
                buttons.extend(b for b in component_["buttons"] if isinstance(b, dict))
        def _group(lst: list) -> bool:
            kinds = [str(b.get("type") or "quick_reply").lower() if isinstance(b, dict) else "quick_reply"
                     for b in lst]
            quick = [i for i, k in enumerate(kinds) if k in {"quick_reply", "reply"}]
            if not quick or len(quick) == len(kinds) or quick == list(range(quick[0], quick[0] + len(quick))):
                return False
            ordered = [lst[i] for i in quick] + [b for i, b in enumerate(lst) if i not in quick]
            lst[:] = ordered
            return True

        grouped = False
        if isinstance(entry.get("buttons"), list):
            grouped |= _group(entry["buttons"])
        for component_ in _components(entry):
            if str(component_.get("type") or "").upper() == "BUTTONS" and isinstance(component_.get("buttons"), list):
                grouped |= _group(component_["buttons"])
        if grouped:
            out.changes.append(f"{label}: grouped the quick-reply buttons together")

        for button in buttons:
            text = str(button.get("text") or "")
            if len(text) > tpl.LIMITS["button_text"]:
                button["text"] = text[: tpl.LIMITS["button_text"] - 1].rstrip() + "…"
                out.changes.append(f"{label}: shortened a button label to 40 characters")

        # marketing templates get a stop line
        if category == "marketing":
            reparsed = model._parse_template(entry, 0)
            has_stop = any(
                b.type == "quick_reply" and rules.find_phrases(b.text, rules.OPT_OUT_WORDS)
                for b in reparsed.buttons
            ) or rules.find_phrases(reparsed.body + "\n" + reparsed.footer, rules.OPT_OUT_LINES)
            if not has_stop:
                line = STOP_FOOTER_AR if _is_arabic(reparsed.body) else STOP_FOOTER
                if parsed.meta_format and isinstance(entry.get("components"), list):
                    comps = entry["components"]
                    footer = next((c for c in comps if isinstance(c, dict)
                                   and str(c.get("type", "")).upper() == "FOOTER"), None)
                    if footer is None:
                        at = next((i for i, c in enumerate(comps) if isinstance(c, dict)
                                   and str(c.get("type", "")).upper() == "BUTTONS"), len(comps))
                        comps.insert(at, {"type": "FOOTER", "text": line})
                        out.changes.append(f'{label}: added the footer "{line}"')
                    else:
                        out.manual.append(f'{label}: add a "Stop promotions" quick-reply button')
                elif not entry.get("footer"):
                    entry["footer"] = line
                    out.changes.append(f'{label}: added the footer "{line}"')
                elif isinstance(entry.get("buttons", []), list):
                    entry.setdefault("buttons", []).append({"type": "quick_reply", "text": "Stop promotions"})
                    out.changes.append(f'{label}: added a "Stop promotions" quick-reply button')
                else:
                    out.manual.append(f'{label}: add a "Stop promotions" quick-reply button')

        urls = tpl.URL.findall(reparsed_text(entry)) + [
            str(b.get("url") or "") for b in buttons if b.get("url")
        ]
        if any(host in u.lower() for u in urls for host in tpl.SHORTENERS):
            out.manual.append(f"{label}: replace the shortened link with the full link on your own domain")


def reparsed_text(entry: dict[str, Any]) -> str:
    return model._parse_template(entry, 0).all_text()


def _fix_flows(spec: dict[str, Any], bot: model.Bot, out: FixResult) -> None:
    flows = spec.setdefault("flows", [])
    if not isinstance(flows, list):
        return
    if not isinstance(spec.get("templates"), list):
        spec["templates"] = []
    templates = spec["templates"]
    names = {str(t.get("name")) for t in templates if isinstance(t, dict)}

    for raw_flow, flow in zip(list(flows), bot.flows):
        if not isinstance(raw_flow, dict) or not flow.is_outbound:
            continue
        nodes = raw_flow.get("nodes")
        if not isinstance(nodes, list):
            continue
        for index, node in enumerate(nodes):
            if not isinstance(node, dict):
                continue
            kind = str(node.get("type") or "send_text").lower()
            if kind in rules.WAITS_FOR_REPLY:
                break
            if kind not in rules.FREEFORM_TYPES:
                continue
            text = str(node.get("text") or node.get("body") or "").strip()
            if not text:
                out.manual.append(
                    f'flow "{flow.name}" step {index + 1}: send this {kind} as an approved template'
                )
                continue
            base = _snake(f"{flow.id}_step_{index + 1}")
            name = base
            counter = 2
            while name in names:
                name, counter = f"{base}_{counter}", counter + 1
            names.add(name)
            category = "marketing" if (flow.trigger in {"broadcast", "campaign"} or rules._is_promotional(text)) else "utility"
            body, _ = _fix_variables(text)
            templates.append({"name": name, "category": category, "language": "ar" if _is_arabic(text) else "en",
                              "body": body, "status": "draft"})
            nodes[index] = {"type": "send_template", "template": name}
            out.changes.append(
                f'flow "{flow.name}" step {index + 1}: free-form text turned into the {category} '
                f'template draft "{name}" (submit it for approval before the next send)'
            )
        if flow.audience_source in rules.COLD_SOURCES or flow.opt_in_collected is not True:
            out.manual.append(
                f'flow "{flow.name}": record real opt-in for this audience (source, date, wording); '
                "the tool cannot create consent"
            )

    if not rules._has_opt_out(bot) and (any(f.is_outbound for f in bot.flows)
                                        or any(t.category == "marketing" for t in bot.templates)):
        flows.append({
            "id": "opt_out",
            "name": "Opt out",
            "trigger": "keyword",
            "keywords": ["STOP", "UNSUBSCRIBE", "STOP PROMOTIONS", "إلغاء", "توقف"],
            "nodes": [
                {"type": "opt_out"},
                {"type": "send_text", "text": (
                    "You are unsubscribed and will not receive further messages from us. "
                    "Reply START to opt back in. / تم إلغاء اشتراكك ولن تصلك رسائل منا. "
                    "اكتب START للاشتراك مرة أخرى."
                )},
            ],
        })
        out.changes.append('added an "Opt out" keyword flow for STOP, UNSUBSCRIBE, إلغاء and توقف')

    if bot.flows and not rules._has_escalation(bot):
        flows.append({
            "id": "human_handoff",
            "name": "Talk to a human",
            "trigger": "keyword",
            "keywords": ["agent", "human", "support", "موظف", "خدمة العملاء"],
            "nodes": [
                {"type": "send_text", "text": "Connecting you to our team now. / بنحولك لحد من فريقنا دلوقتي."},
                {"type": "handoff", "channel": "human_agent"},
            ],
        })
        out.changes.append('added a "Talk to a human" handoff flow (agent, human, support, موظف)')


def _fix_data(spec: dict[str, Any], out: FixResult) -> None:
    items = spec.get("data_collection")
    if not isinstance(items, list):
        return
    kept = []
    for item in items:
        name = item if isinstance(item, str) else (item.get("field") if isinstance(item, dict) else "")
        key = str(name or "").lower().replace("-", "_").replace(" ", "_")
        if key in rules.CARD_FIELDS:
            out.changes.append(f'removed the "{name}" field; take payment through a payment link instead')
            continue
        if key in rules.ID_FIELDS:
            out.manual.append(
                f'"{name}": move identity checks to a secure upload page with consent and a retention limit'
            )
        kept.append(item)
    spec["data_collection"] = kept


def fix(spec: Any) -> FixResult:
    """Return a corrected copy of `spec` with a list of what changed and what is left."""
    original = copy.deepcopy(spec)
    bot = model.Bot.from_dict(copy.deepcopy(original))
    data = model.Bot.normalised_spec(copy.deepcopy(original))
    out = FixResult(spec=data, before=engine.check(bot))

    _fix_flows(data, bot, out)
    _fix_templates(data, out)
    _fix_data(data, out)

    after_bot = model.Bot.from_dict(copy.deepcopy(data))
    out.after = engine.check(after_bot)

    # Everything still found after the automatic pass needs a person.
    for finding in out.after.findings:
        line = f"[{finding.severity}] {finding.title} ({finding.location})"
        if line not in out.manual:
            out.manual.append(line)
    seen: set[str] = set()
    out.manual = [m for m in out.manual if not (m in seen or seen.add(m))]
    return out
