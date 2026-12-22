"""1.3: threats, partial identifiers, proof of consent, Meta reason codes, template sheets,
the questionnaire in seven languages, and wapc diff."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from wapc import bench, cli, diff, engine, model, quiz, traffic
from wapc.rules import RULES

ROOT = Path(__file__).resolve().parent.parent


def template_check(body, category="utility", examples=("a", "b", "c")):
    data = {"templates": [{"name": "t", "language": "en", "category": category,
                           "components": [{"type": "BODY", "text": body,
                                           "example": {"body_text": [list(examples)]}}]}]}
    result = engine.check(model.Bot.from_dict(data, source="test"))
    return {f.rule_id for f in result.findings}, result.template_assessments[0]


class ThreatTests(unittest.TestCase):
    def test_legal_threats_and_shaming_in_several_languages(self):
        for body in ("Your payment of {{1}} is overdue. Pay today or we will take legal action against you.",
                     "Pay {{1}} by Friday or we will post your name publicly as a defaulter.",
                     "سدد المبلغ {{1}} النهارده وإلا هنرفع عليك قضية.",
                     "Payez {{1}} sinon nous engagerons des poursuites judiciaires contre vous."):
            with self.subTest(body=body):
                rules, assessment = template_check(body)
                self.assertIn("threatening_content", rules)
                self.assertEqual(assessment.verdict, "fail")
                self.assertEqual(assessment.likely_reason, "ABUSIVE_CONTENT")

    def test_mentioning_the_legal_team_is_not_a_threat(self):
        rules, _ = template_check("Our legal team updated the terms for order {{1}} today, see {{2}} for details.")
        self.assertNotIn("threatening_content", rules)


class PartialIdentifierTests(unittest.TestCase):
    def test_last_four_digits_is_allowed(self):
        for body in ("Hi {{1}}, reply with the last 4 digits of your SSN to confirm order {{2}}.",
                     "Hi {{1}}, reply with the last four digits of the card number you used for order {{2}}.",
                     "مرحبًا {{1}}، ابعت آخر 4 أرقام من رقم البطاقة عشان نأكد الطلب {{2}}."):
            with self.subTest(body=body):
                rules, _ = template_check(body)
                self.assertFalse(rules & {"id_data", "payment_data"})

    def test_the_full_number_is_still_a_finding(self):
        rules, assessment = template_check("Hi {{1}}, send your social security number to confirm order {{2}}.")
        self.assertIn("id_data", rules)
        self.assertEqual(assessment.likely_reason, "SCAM")


def consent_spec(countries, record=None):
    opt_in = {"collected": True, "scope": ["marketing"]}
    if record:
        opt_in["record"] = record
    return {"business": {"name": "Shop", "profile": {"operating_countries": countries, "email": "a@shop.example",
                                                     "privacy_policy_url": "https://shop.example/privacy"}},
            "flows": [{"id": "promo", "name": "Promo", "trigger": "broadcast", "audience": {"source": "opt_in_form"},
                       "opt_in": opt_in, "nodes": [{"type": "send_template", "template": "promo"}]},
                      {"id": "stop", "trigger": "keyword", "keywords": ["STOP"], "nodes": [{"type": "opt_out"}]},
                      {"id": "help", "trigger": "keyword", "keywords": ["human"], "nodes": [{"type": "handoff"}]}]}


class ConsentProofTests(unittest.TestCase):
    def _clauses(self, spec):
        result = engine.check(model.Bot.from_dict(spec, source="test"))
        return [f.clause for f in result.findings if f.rule_id == "consent_proof"]

    def test_each_law_by_country(self):
        self.assertEqual(self._clauses(consent_spec(["DE"])), ["law_gdpr"])
        self.assertEqual(self._clauses(consent_spec(["Brazil"])), ["law_lgpd"])
        self.assertEqual(self._clauses(consent_spec(["IN", "GB"])), ["law_gdpr", "law_dpdp"])

    def test_no_finding_with_a_record_or_elsewhere(self):
        self.assertEqual(self._clauses(consent_spec(["DE"], record="consent log in the CRM")), [])
        self.assertEqual(self._clauses(consent_spec(["EG"])), [])

    def test_rule_is_registered(self):
        ids = {rule.id for rule in RULES}
        self.assertIn("consent_proof", ids)
        self.assertIn("threatening_content", ids)


class ReasonCodeTests(unittest.TestCase):
    def test_format_and_reason_in_json(self):
        _, assessment = template_check("{{1}} {{3}}")
        self.assertEqual(assessment.to_dict()["likely_meta_reason"], "INVALID_FORMAT")
        _, clean = template_check("Hi {{1}}, your order {{2}} ships on {{3}} from our store.")
        self.assertEqual(clean.likely_reason, "")

    def test_bench_scores_the_reason_code(self):
        result = bench.load(ROOT / "samples" / "bench-export.json")
        self.assertIsNotNone(result.reason_accuracy)
        self.assertIn("reason_code", result.to_dict())


class TemplateSheetTests(unittest.TestCase):
    SHEET = ROOT / "samples" / "templates.csv"

    def test_sample_sheet(self):
        text = self.SHEET.read_text(encoding="utf-8")
        self.assertTrue(model.looks_like_template_csv(text))
        self.assertFalse(traffic.looks_like_traffic(text))  # "buttons" holds "ts" and "to"
        data = model.templates_from_csv(text)
        names = [t["name"] for t in data["templates"]]
        self.assertEqual(names, ["order_shipped", "spring_sale", "payment_due", "login_code", "welcome_ar"])
        bot = model.Bot.from_dict(data, source="sheet")
        result = engine.check(bot)
        verdicts = {a.name: a.verdict for a in result.template_assessments}
        self.assertEqual(verdicts["payment_due"], "fail")
        self.assertEqual(verdicts["login_code"], "pass")  # Meta's own auth text starts with {{1}}
        self.assertEqual(verdicts["welcome_ar"], "pass")  # an Arabic STOP line counts

    def test_semicolons_buttons_and_examples(self):
        text = ("name;category;body;buttons;examples\n"
                "a;utility;Hi {{1}}, order {{2}} is ready;Track=https://x.example/t|Call us=+12025550101;Mona|1042\n")
        record = model.templates_from_csv(text)["templates"][0]
        self.assertEqual([b["type"] for b in record["buttons"]], ["url", "phone_number"])
        self.assertEqual(record["examples"], ["Mona", "1042"])

    def test_cli_reads_a_sheet_and_bench_reads_a_labelled_one(self):
        out = io.StringIO()
        with redirect_stdout(out):
            cli.main(["check", str(self.SHEET), "--json"])
        self.assertEqual(len(json.loads(out.getvalue())["templates"]), 5)
        labelled = ("name,category,body,status,rejected_reason\n"
                    "a,utility,\"Hi {{1}}, your order {{2}} shipped.\",APPROVED,\n"
                    "b,utility,{{1}} {{3}},REJECTED,INVALID_FORMAT\n")
        result = bench.run(labelled)
        self.assertEqual((result.tp, result.tn), (1, 1))

    def test_empty_sheet(self):
        with self.assertRaises(model.SpecError):
            model.templates_from_csv("name,body\n")


class QuizLanguageTests(unittest.TestCase):
    def test_every_question_and_option_in_seven_languages(self):
        for lang in quiz.LANGS:
            for question in quiz.QUESTIONS:
                self.assertIn(lang, question.text, (lang, question.id))
                for key, labels in question.options:
                    self.assertIn(lang, labels, (lang, question.id, key))

    def test_yes_and_no_in_each_language(self):
        base = {"business": "X", "country": "DE", "offer": "sofas", "sender": "cloud_api", "stop": "ja",
                "late_text": "nein", "human": "evet", "sensitive": "none", "privacy": "sim", "first_contact": "non"}
        answers = quiz.normalise(base)
        self.assertEqual((answers["stop"], answers["late_text"], answers["human"], answers["privacy"]),
                         ("yes", "no", "yes", "yes"))


class DiffTests(unittest.TestCase):
    def _write(self, folder, name, data):
        path = Path(folder) / name
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return str(path)

    def test_fixed_new_and_moved(self):
        old = json.loads((ROOT / "samples" / "nile-home-bot.json").read_text(encoding="utf-8"))
        new = json.loads(json.dumps(old))
        new["flows"] = [f for f in new["flows"] if f["id"] != "winback"]
        new["flows"][0]["nodes"].insert(0, {"type": "send_text", "text": "Pay now or we will take legal action against you."})
        with tempfile.TemporaryDirectory() as folder:
            before, after = self._write(folder, "a.json", old), self._write(folder, "b.json", new)
            result = diff.compare(diff.result_from_path(before), diff.result_from_path(after))
            self.assertIn("threatening_content", [f["rule"] for f in result.new])
            self.assertTrue(any(f["rule"] == "spam_fraud" for f in result.fixed))
            # inserting a step renumbered the welcome flow's places; only the new step is new
            self.assertTrue(all("step 1" in f["location"] for f in result.new), result.new)
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(cli.main(["diff", before, after, "--fail-on", "high"]), 1)
                self.assertEqual(cli.main(["diff", before, before, "--fail-on", "high"]), 0)
            saved = self._write(folder, "r.json", engine.check(model.Bot.from_dict(old, source="x")).to_dict())
            self.assertEqual(diff.compare(diff.result_from_path(saved), diff.result_from_path(before)).new, [])

    def test_unreadable_side(self):
        with self.assertRaises(diff.DiffError):
            diff.result_from_path("/nonexistent/file.json")

    def test_action_offers_a_base_ref(self):
        action = (ROOT / "action.yml").read_text(encoding="utf-8")
        self.assertIn("base-ref:", action)
        self.assertIn("wapc diff", action)


if __name__ == "__main__":
    unittest.main()
