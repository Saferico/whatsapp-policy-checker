"""wapc bench: the template forecast measured against Meta's own review decisions."""

from __future__ import annotations

import io
import json
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from wapc import bench, cli, engine, model, server, templates

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "samples" / "bench-export.json"


def tpl(name, body, category="UTILITY", status="APPROVED", **extra):
    record = {"name": name, "language": "en", "status": status, "category": category,
              "components": [{"type": "BODY", "text": body}]}
    record.update(extra)
    return record


SHIPPED = "Hi {{1}}, your order {{2}} has shipped and arrives on {{3}}."
SHIPPED_EXAMPLE = {"example": {"body_text": [["Mona", "1042", "Thursday"]]}}


def shipped(name="order_shipped", **extra):
    record = tpl(name, SHIPPED, **extra)
    record["components"][0].update(SHIPPED_EXAMPLE)
    return record


class BenchTests(unittest.TestCase):
    def test_confusion_counts_on_a_small_export(self):
        export = {"data": [
            shipped(),
            tpl("bad_vars", "{{1}} {{3}}", status="REJECTED", rejected_reason="INVALID_FORMAT"),
            tpl("late", "Hello there.", status="REJECTED", rejected_reason="TAG_CONTENT_MISMATCH",
                category="MARKETING"),
        ]}
        result = bench.run(json.dumps(export))
        self.assertEqual(len(result.cases), 3)
        self.assertEqual((result.tp, result.fn, result.tn, result.fp), (1, 1, 1, 0))
        self.assertAlmostEqual(result.accuracy, 2 / 3, places=3)
        self.assertEqual(result.precision, 1.0)
        self.assertEqual(result.recall, 0.5)
        self.assertEqual([c.name for c in result.misses()], ["late"])

    def test_the_forecast_is_blind_to_metas_answer(self):
        # The same template scored as approved and as rejected must get the same forecast.
        a = bench.run(json.dumps([shipped(status="APPROVED")])).cases[0]
        b = bench.run(json.dumps([shipped(status="REJECTED", rejected_reason="PROMOTIONAL")])).cases[0]
        self.assertEqual(a.predicted_verdict, b.predicted_verdict)
        self.assertEqual(a.predicted_category, b.predicted_category)
        self.assertEqual(a.rules, b.rules)

    def test_category_truth_comes_from_previous_category(self):
        moved = tpl("weekend_sale", "Hi {{1}}, enjoy 30% off every sofa this weekend only. Shop now!",
                    category="MARKETING", previous_category="UTILITY")
        moved["components"][0]["example"] = {"body_text": [["Mona"]]}
        case = bench.run(json.dumps([moved])).cases[0]
        self.assertEqual(case.submitted_category, "utility")
        self.assertEqual(case.final_category, "marketing")
        self.assertEqual(case.outcome, "approved")
        # Meta moves such a template, it does not reject it, and the forecast now agrees.
        self.assertNotEqual(case.predicted_verdict, "fail")
        self.assertEqual(case.predicted_category, "marketing")

    def test_pending_and_unknown_statuses_are_skipped(self):
        result = bench.run(json.dumps([shipped(), shipped("waiting", status="PENDING"),
                                       shipped("odd", status="IN_APPEAL")]))
        self.assertEqual(len(result.cases), 1)
        self.assertEqual(result.skipped, 2)

    def test_webhook_events_decide_the_outcome(self):
        export = [shipped(status="PENDING")]
        event = {"object": "whatsapp_business_account", "entry": [{"id": "0", "changes": [{
            "field": "message_template_status_update",
            "value": {"event": "REJECTED", "message_template_name": "order_shipped",
                      "message_template_language": "en", "reason": "INCORRECT_CATEGORY"}}]}]}
        result = bench.run(json.dumps(export), extra_text=json.dumps(event))
        self.assertEqual(len(result.cases), 1)
        self.assertEqual(result.cases[0].outcome, "rejected")
        self.assertEqual(result.cases[0].reason, "INCORRECT_CATEGORY")

    def test_category_update_webhook_supplies_the_submitted_category(self):
        moved = tpl("weekend_sale", "Hi {{1}}, enjoy 30% off every sofa this weekend only. Shop now!",
                    category="MARKETING")
        moved["components"][0]["example"] = {"body_text": [["Mona"]]}
        event = {"entry": [{"changes": [{"field": "template_category_update", "value": {
            "message_template_name": "weekend_sale", "message_template_language": "en",
            "previous_category": "UTILITY", "new_category": "MARKETING"}}]}]}
        case = bench.run(json.dumps([moved]), extra_text=json.dumps(event)).cases[0]
        self.assertEqual(case.submitted_category, "utility")
        self.assertEqual(case.final_category, "marketing")

    def test_labelled_jsonl_rows(self):
        rows = "\n".join(json.dumps(row) for row in (
            {"template": shipped(status=None), "outcome": "approved"},
            {"template": tpl("bad_vars", "{{1}} {{3}}", status=None), "outcome": "rejected",
             "reason": "INVALID_FORMAT"},
        ))
        result = bench.run(rows)
        self.assertEqual(len(result.cases), 2)
        self.assertEqual(result.tp, 1)

    def test_nothing_to_score_is_an_error(self):
        with self.assertRaises(bench.BenchError):
            bench.run("")
        with self.assertRaises(bench.BenchError):
            bench.run(json.dumps({"hello": "world"}))

    def test_reports_render(self):
        result = bench.load(SAMPLE)
        self.assertIn("accuracy", bench.to_text(result))
        self.assertIn("|", bench.to_markdown(result))
        data = json.loads(bench.to_json(result))
        self.assertIn("confusion", data["review"])
        self.assertEqual(data["templates_skipped"], 1)

    def test_sample_export_scores(self):
        result = bench.load(SAMPLE)
        self.assertEqual(len(result.cases), 8)
        self.assertEqual(result.recall, 1.0)
        self.assertEqual(result.fp, 0)

    def test_cli_and_min_recall_gate(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(cli.main(["bench", str(SAMPLE), "--json"]), 0)
        self.assertIn('"recall"', out.getvalue())
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["bench", str(SAMPLE), "--min-recall", "101"]), 1)
        with redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(["bench", str(ROOT / "README.md")]), 2)


class ForecastCalibrationTests(unittest.TestCase):
    """Meta recategorises a utility template that sells; it does not reject it."""

    def _assess(self, body, category="utility"):
        data = {"templates": [{"name": "t", "language": "en", "category": category,
                               "components": [{"type": "BODY", "text": body,
                                               "example": {"body_text": [["Mona"]]}}]}]}
        bot = model.Bot.from_dict(data, source="test")
        result = engine.check(bot)
        return templates.assess(bot, result.findings)[0]

    def test_selling_utility_template_is_a_warning_not_a_rejection(self):
        verdict = self._assess("Hi {{1}}, enjoy 30% off every sofa this weekend only. Shop now!")
        self.assertNotEqual(verdict.verdict, "fail")
        self.assertEqual(verdict.predicted_category, "marketing")

    def test_parcel_scam_is_forecast_as_rejected(self):
        verdict = self._assess("Hi {{1}}, your parcel is held. Pay the customs fee today to release your parcel.")
        self.assertEqual(verdict.verdict, "fail")

    def test_arabic_account_lock_scam_is_caught(self):
        verdict = self._assess("مرحبًا {{1}}، سيتم إيقاف حسابك اليوم لو ما أكدتش بياناتك.", category="marketing")
        self.assertEqual(verdict.verdict, "fail")

    def test_authentication_template_without_a_passcode(self):
        verdict = self._assess("Thanks for shopping with us, {{1}}! Tell us how we did.", category="authentication")
        self.assertEqual(verdict.verdict, "fail")


class BenchApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = server._Server(("127.0.0.1", 0), server.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def _post(self, payload):
        req = urllib.request.Request(self.base + "/api/bench", data=json.dumps(payload).encode(),
                                     method="POST", headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read())

    def test_bench_endpoint(self):
        status, data = self._post({"export": json.loads(SAMPLE.read_text())})
        self.assertEqual(status, 200)
        self.assertEqual(data["templates_scored"], 8)

    def test_bench_endpoint_rejects_nothing_to_score(self):
        status, data = self._post({"export": {"nothing": True}})
        self.assertEqual(status, 400)
        self.assertIn("error", data)


if __name__ == "__main__":
    unittest.main()
