"""Tests for the rules added to cover the rest of the policy (v1.0)."""

from __future__ import annotations

import unittest

from wapc import engine
from wapc.model import Bot

BASE_PROFILE = {
    "website": "https://shop.example",
    "email": "care@shop.example",
    "privacy_policy_url": "https://shop.example/privacy",
    "countries": ["EG"],
}


def spec(flows=None, templates=None, messages=None, profile=None, channel="cloud_api"):
    return {
        "business": {
            "name": "Shop",
            "channel": channel,
            "profile": dict(BASE_PROFILE) if profile is None else profile,
        },
        "flows": flows or [],
        "templates": templates or [],
        "messages": messages or [],
    }


def findings_for(spec_dict, rule_id):
    return [f for f in engine.check(Bot.from_dict(spec_dict)).findings if f.rule_id == rule_id]


class PastedCopyTests(unittest.TestCase):
    """A file with no flows: the tool judges the copy itself rather than staying quiet."""

    def test_promotional_copy_without_a_stop_line_is_flagged(self):
        found = findings_for(spec(messages=[{"text": "Buy now, 50% off, limited time!"}]), "opt_out_missing")
        self.assertEqual(len(found), 1)
        self.assertIn("copy alone", found[0].note)

    def test_arabic_promotional_copy_is_flagged(self):
        found = findings_for(spec(messages=[{"text": "عرض خاص: خصم 30% لفترة محدودة"}]), "opt_out_missing")
        self.assertEqual(len(found), 1)

    def test_copy_that_already_says_stop_is_left_alone(self):
        found = findings_for(spec(messages=[{"text": "Big sale! Reply STOP to opt out."}]), "opt_out_missing")
        self.assertEqual(found, [])

    def test_service_copy_is_left_alone(self):
        found = findings_for(spec(messages=[{"text": "Your order 1042 ships tomorrow."}]), "opt_out_missing")
        self.assertEqual(found, [])


class CommerceTests(unittest.TestCase):
    def test_order_flow_without_terms_is_flagged(self):
        flows = [
            {
                "name": "Order",
                "trigger": "inbound_message",
                "nodes": [
                    {"type": "text", "text": "Send us the item you want and we will confirm."},
                    {"type": "order", "text": "Choose your order"},
                ],
            }
        ]
        found = findings_for(spec(flows=flows), "commerce_terms")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].clause, "commerce_policy")
        self.assertIn("price", found[0].evidence)

    def test_order_flow_with_terms_is_clean(self):
        flows = [
            {
                "name": "Order",
                "trigger": "inbound_message",
                "nodes": [
                    {
                        "type": "text",
                        "text": "Price 250 EGP, delivery in 2 business days, returns accepted within 14 days.",
                    },
                    {"type": "checkout", "text": "Pay here"},
                ],
            }
        ]
        self.assertEqual(findings_for(spec(flows=flows), "commerce_terms"), [])

    def test_counterfeit_goods_in_commerce_copy_are_critical(self):
        messages = [{"text": "AAA quality replica watches, first copy."}]
        found = findings_for(spec(messages=messages), "commerce_prohibited")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, "critical")


class OptInBestPracticeTests(unittest.TestCase):
    def test_consent_without_scope_is_flagged(self):
        flows = [
            {
                "name": "Offers",
                "trigger": "broadcast",
                "audience_source": "checkout",
                "opt_in": {"collected": True, "proof": "checkout checkbox"},
                "nodes": [{"type": "text", "text": "20% off this week."}],
            }
        ]
        found = findings_for(spec(flows=flows), "opt_in_best_practice")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, "medium")

    def test_consent_with_scope_and_value_copy_is_clean(self):
        flows = [
            {
                "name": "Offers",
                "trigger": "broadcast",
                "audience_source": "checkout",
                "opt_in": {"collected": True, "proof": "checkbox", "scope": ["offers", "order_updates"]},
                "nodes": [{"type": "text", "text": "You are on the list for offers and order updates."}],
            }
        ]
        self.assertEqual(findings_for(spec(flows=flows), "opt_in_best_practice"), [])


class LegalGatingTests(unittest.TestCase):
    def test_age_restricted_vertical_without_gate(self):
        messages = [{"text": "Cold beer delivered in an hour, order now."}]
        found = findings_for(spec(messages=messages), "legal_gating")
        self.assertTrue(any(f.severity == "high" for f in found))

    def test_age_gate_present_and_countries_declared_is_clean(self):
        messages = [
            {"text": "Are you over 18? Reply with your date of birth before we show the beer list."},
            {"text": "Cold beer delivered in an hour."},
        ]
        self.assertEqual(findings_for(spec(messages=messages), "legal_gating"), [])


class TemplatePurposeTests(unittest.TestCase):
    def test_one_template_in_a_campaign_and_a_reply_is_flagged(self):
        flows = [
            {"name": "Promo", "trigger": "broadcast", "audience_source": "checkout",
             "opt_in": {"collected": True, "scope": ["offers"]},
             "nodes": [{"type": "template", "template": "welcome"}]},
            {"name": "Reply", "trigger": "inbound_message",
             "nodes": [{"type": "template", "template": "welcome"}]},
        ]
        templates = [{"name": "welcome", "category": "marketing", "body": "Hello {{1}}"}]
        found = findings_for(spec(flows=flows, templates=templates), "template_purpose_drift")
        self.assertTrue(found)
        self.assertEqual(found[0].clause, "platform_terms")

    def test_utility_template_without_transaction_is_flagged(self):
        templates = [{"name": "update", "category": "utility", "body": "We have news for you."}]
        found = findings_for(spec(templates=templates), "template_utility_specific")
        self.assertEqual(len(found), 1)

    def test_utility_template_with_order_number_is_clean(self):
        templates = [{"name": "update", "category": "utility", "body": "Order 1042 is out for delivery."}]
        self.assertEqual(findings_for(spec(templates=templates), "template_utility_specific"), [])


class FraudTests(unittest.TestCase):
    def test_prize_claim_is_critical(self):
        found = findings_for(spec(messages=[{"text": "You have won 50,000 EGP, send your bank details."}]), "spam_fraud")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, "critical")

    def test_arabic_prize_claim_is_caught(self):
        found = findings_for(spec(messages=[{"text": "مبروك، ربحت جائزة! ابعت بياناتك البنكية."}]), "spam_fraud")
        self.assertEqual(len(found), 1)

    def test_ordinary_copy_is_clean(self):
        self.assertEqual(findings_for(spec(messages=[{"text": "Your order ships tomorrow."}]), "spam_fraud"), [])


if __name__ == "__main__":
    unittest.main()
