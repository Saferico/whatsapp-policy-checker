"""Rule tests: each rule gets a case it must catch and a case it must leave alone."""

from __future__ import annotations

import unittest

from wapc import engine, rules
from wapc.model import Bot


def run(spec: dict):
    return engine.check(Bot.from_dict(spec))


def findings_for(spec: dict, rule_id: str):
    return [f for f in run(spec).findings if f.rule_id == rule_id]


BASE_PROFILE = {
    "website": "https://shop.example",
    "email": "care@shop.example",
    "privacy_policy_url": "https://shop.example/privacy",
}


def spec(flows=None, templates=None, data_collection=None, messages=None, profile=None, channel="cloud_api", name="Shop"):
    return {
        "business": {
            "name": name,
            "channel": channel,
            "profile": dict(BASE_PROFILE) if profile is None else profile,
        },
        "flows": flows or [],
        "templates": templates or [],
        "data_collection": data_collection or [],
        "messages": messages or [],
    }


HANDOFF = {"type": "handoff", "channel": "human_agent"}
OPT_OUT_FLOW = {
    "id": "stop",
    "name": "Opt out",
    "trigger": "keyword",
    "keywords": ["stop", "unsubscribe"],
    "nodes": [{"type": "opt_out"}],
}


class OptInTests(unittest.TestCase):
    def test_purchased_list_is_critical(self):
        found = findings_for(
            spec(flows=[{"name": "Blast", "trigger": "broadcast",
                         "audience": {"source": "purchased_list"}, "nodes": [HANDOFF]}]),
            "opt_in_missing",
        )
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, "critical")
        self.assertEqual(found[0].clause, "opt_in")

    def test_opt_in_off_is_critical(self):
        found = findings_for(
            spec(flows=[{"name": "Blast", "trigger": "broadcast",
                         "opt_in": {"collected": False}, "nodes": [HANDOFF]}]),
            "opt_in_missing",
        )
        self.assertEqual([f.severity for f in found], ["critical"])

    def test_missing_opt_in_block_is_high(self):
        found = findings_for(
            spec(flows=[{"name": "Status", "trigger": "api", "nodes": [HANDOFF]}]),
            "opt_in_missing",
        )
        self.assertEqual([f.severity for f in found], ["high"])

    def test_recorded_marketing_opt_in_is_clean(self):
        found = findings_for(
            spec(flows=[{"name": "Blast", "trigger": "broadcast",
                         "opt_in": {"collected": True, "scope": ["marketing"]},
                         "nodes": [HANDOFF]}]),
            "opt_in_missing",
        )
        self.assertEqual(found, [])

    def test_narrow_scope_is_medium(self):
        found = findings_for(
            spec(flows=[{"name": "Blast", "trigger": "broadcast",
                         "opt_in": {"collected": True, "scope": ["order_updates"]},
                         "nodes": [HANDOFF]}]),
            "opt_in_scope",
        )
        self.assertEqual([f.severity for f in found], ["medium"])

    def test_inbound_flow_is_not_checked(self):
        found = findings_for(
            spec(flows=[{"name": "Menu", "trigger": "inbound_message", "nodes": [HANDOFF]}]),
            "opt_in_missing",
        )
        self.assertEqual(found, [])


class OptOutTests(unittest.TestCase):
    def test_marketing_without_opt_out_is_critical(self):
        found = findings_for(
            spec(flows=[{"name": "Blast", "trigger": "broadcast",
                         "opt_in": {"collected": True, "scope": ["marketing"]},
                         "nodes": [{"type": "send_template", "template": "t"}]}]),
            "opt_out_missing",
        )
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, "critical")

    def test_keyword_flow_satisfies_opt_out(self):
        found = findings_for(
            spec(flows=[OPT_OUT_FLOW,
                        {"name": "Blast", "trigger": "broadcast",
                         "opt_in": {"collected": True, "scope": ["marketing"]},
                         "nodes": [{"type": "send_template", "template": "t"}]}]),
            "opt_out_missing",
        )
        self.assertEqual(found, [])

    def test_no_marketing_no_opt_out_rule(self):
        found = findings_for(
            spec(flows=[{"name": "Menu", "trigger": "inbound_message", "nodes": [HANDOFF]}]),
            "opt_out_missing",
        )
        self.assertEqual(found, [])


class WindowTests(unittest.TestCase):
    def test_broadcast_text_is_critical(self):
        found = findings_for(
            spec(flows=[{"name": "Blast", "trigger": "broadcast",
                         "opt_in": {"collected": True, "scope": ["marketing"]},
                         "nodes": [{"type": "send_text", "text": "Sale today"}]}]),
            "freeform_outside_window",
        )
        self.assertEqual([f.severity for f in found], ["critical"])

    def test_broadcast_template_is_fine(self):
        found = findings_for(
            spec(flows=[{"name": "Blast", "trigger": "broadcast",
                         "opt_in": {"collected": True, "scope": ["marketing"]},
                         "nodes": [{"type": "send_template", "template": "t"}]}]),
            "freeform_outside_window",
        )
        self.assertEqual(found, [])

    def test_reply_text_is_fine(self):
        found = findings_for(
            spec(flows=[{"name": "Menu", "trigger": "inbound_message",
                         "nodes": [{"type": "send_text", "text": "Hello"}, HANDOFF]}]),
            "freeform_outside_window",
        )
        self.assertEqual(found, [])


class TemplateTests(unittest.TestCase):
    def test_utility_template_selling(self):
        found = findings_for(
            spec(templates=[{"name": "bf", "category": "utility", "body": "50% off everything today"}]),
            "template_purpose",
        )
        self.assertEqual([f.severity for f in found], ["high"])

    def test_utility_template_factual(self):
        found = findings_for(
            spec(templates=[{"name": "upd", "category": "utility", "body": "Order {{1}} is out for delivery."}]),
            "template_purpose",
        )
        self.assertEqual(found, [])

    def test_marketing_template_selling(self):
        found = findings_for(
            spec(templates=[{"name": "promo", "category": "marketing", "body": "50% off everything today"}]),
            "template_purpose",
        )
        self.assertEqual(found, [])


class EscalationTests(unittest.TestCase):
    def test_no_handoff_with_contact_is_medium(self):
        found = findings_for(
            spec(flows=[{"name": "Menu", "trigger": "inbound_message",
                         "nodes": [{"type": "send_text", "text": "Hi"}]}]),
            "escalation_missing",
        )
        self.assertEqual([f.severity for f in found], ["medium"])

    def test_no_handoff_and_no_contact_is_high(self):
        found = findings_for(
            spec(profile={}, flows=[{"name": "Menu", "trigger": "inbound_message",
                                     "nodes": [{"type": "send_text", "text": "Hi"}]}]),
            "escalation_missing",
        )
        self.assertEqual([f.severity for f in found], ["high"])

    def test_handoff_node_satisfies(self):
        found = findings_for(
            spec(flows=[{"name": "Menu", "trigger": "inbound_message", "nodes": [HANDOFF]}]),
            "escalation_missing",
        )
        self.assertEqual(found, [])


class SensitiveDataTests(unittest.TestCase):
    def test_card_field_is_critical(self):
        found = findings_for(spec(data_collection=[{"field": "card_number"}]), "payment_data")
        self.assertEqual([f.severity for f in found], ["critical"])

    def test_card_request_in_copy_is_critical(self):
        found = findings_for(spec(messages=["Send your card number and CVV to pay."]), "payment_data")
        self.assertTrue(found)
        self.assertEqual(found[0].clause, "sensitive_identifiers")

    def test_payment_link_is_fine(self):
        found = findings_for(spec(messages=["Pay securely here: https://pay.example/1042"]), "payment_data")
        self.assertEqual(found, [])

    def test_id_field_is_high(self):
        found = findings_for(spec(data_collection=[{"field": "national_id"}]), "id_data")
        self.assertEqual([f.severity for f in found], ["high"])

    def test_order_id_is_not_an_id_document(self):
        found = findings_for(spec(messages=["Your order id is 1042."]), "id_data")
        self.assertEqual(found, [])

    def test_privacy_policy_missing(self):
        found = findings_for(
            spec(profile={"email": "a@b.co"}, data_collection=[{"field": "email"}]),
            "privacy_policy",
        )
        self.assertEqual([f.severity for f in found], ["high"])

    def test_privacy_policy_present(self):
        found = findings_for(
            spec(profile=dict(BASE_PROFILE), data_collection=[{"field": "email"}]),
            "privacy_policy",
        )
        self.assertEqual(found, [])

    def test_health_terms(self):
        found = findings_for(spec(messages=["Send us your lab results and symptoms."]), "health_data")
        self.assertEqual([f.severity for f in found], ["high"])

    def test_booking_is_not_health_data(self):
        found = findings_for(spec(messages=["Book a dental appointment for Tuesday."]), "health_data")
        self.assertEqual(found, [])

    def test_data_reuse(self):
        found = findings_for(
            spec(messages=["We add every WhatsApp contact to our lookalike audience."]),
            "data_reuse",
        )
        self.assertEqual([f.severity for f in found], ["high"])

    def test_cross_customer_copy(self):
        found = findings_for(
            spec(messages=["We post screenshots of orders in the group."]),
            "cross_customer",
        )
        self.assertEqual([f.severity for f in found], ["high"])

    def test_cross_customer_forward_node(self):
        found = findings_for(
            spec(flows=[{"name": "Share", "trigger": "inbound_message",
                         "nodes": [{"type": "forward_to_customer"}]}]),
            "cross_customer",
        )
        self.assertTrue(found)


class VerticalTests(unittest.TestCase):
    def test_fireworks_are_prohibited(self):
        found = findings_for(spec(messages=["Fireworks for Eid, order now."]), "prohibited_vertical")
        self.assertEqual([f.severity for f in found], ["critical"])

    def test_alcohol_is_regulated_not_prohibited(self):
        result = run(spec(messages=["Cold beer delivered in an hour."],
                          profile={"operating_countries": ["Mexico"]}))
        rule_ids = {f.rule_id for f in result.findings}
        self.assertNotIn("prohibited_vertical", rule_ids)
        self.assertIn("regulated_age", rule_ids)

    def test_alcohol_outside_allowed_country(self):
        found = findings_for(
            spec(messages=["Cold beer delivered in an hour."],
                 profile={"operating_countries": ["Egypt"]}),
            "regulated_country",
        )
        self.assertEqual([f.severity for f in found], ["high"])

    def test_alcohol_inside_allowed_country_and_age_gated(self):
        found = findings_for(
            spec(flows=[{"name": "Menu", "trigger": "inbound_message",
                         "nodes": [{"type": "age_gate"}, HANDOFF]}],
                 messages=["Cold beer delivered in an hour."],
                 profile={"operating_countries": ["Mexico"]}),
            "regulated_country",
        )
        self.assertEqual(found, [])

    def test_business_app_cannot_touch_regulated(self):
        found = findings_for(
            spec(channel="business_app", messages=["Cold beer delivered in an hour."],
                 profile={"operating_countries": ["Mexico"]}),
            "regulated_business_app",
        )
        self.assertEqual([f.severity for f in found], ["high"])

    def test_gambling_needs_permission(self):
        found = findings_for(
            spec(messages=["Join our casino and get a deposit bonus."],
                 profile={"operating_countries": ["Mexico"]}),
            "gambling_permission",
        )
        self.assertEqual([f.severity for f in found], ["critical"])

    def test_gambling_with_permission(self):
        found = findings_for(
            spec(messages=["Join our casino and get a deposit bonus."],
                 profile={"operating_countries": ["Mexico"], "meta_gambling_permission": True}),
            "gambling_permission",
        )
        self.assertEqual(found, [])


class ContentTests(unittest.TestCase):
    def test_political(self):
        found = findings_for(spec(messages=["Vote for our candidate on Sunday."]), "political_use")
        self.assertEqual([f.severity for f in found], ["critical"])

    def test_impersonation(self):
        found = findings_for(spec(messages=["This is the official WhatsApp support team."]),
                             "impersonation")
        self.assertEqual([f.severity for f in found], ["high"])

    def test_deception_is_grouped_once_per_location(self):
        found = findings_for(
            spec(messages=["Last chance! You have won a prize. Claim your prize now."]),
            "deceptive_copy",
        )
        self.assertEqual(len(found), 1)
        self.assertIn("last chance", found[0].evidence.lower())
        self.assertIn("you have won", found[0].evidence.lower())

    def test_offensive(self):
        found = findings_for(spec(messages=["Send nudes for a discount."]), "offensive_content")
        self.assertEqual([f.severity for f in found], ["high"])

    def test_discrimination(self):
        found = findings_for(spec(messages=["Men only, no women."]), "discrimination")
        self.assertEqual([f.severity for f in found], ["high"])

    def test_news(self):
        found = findings_for(spec(messages=["Breaking news from our newsroom."]), "news_page")
        self.assertEqual([f.severity for f in found], ["medium"])


class ProfileAndVolumeTests(unittest.TestCase):
    def test_profile_without_contact(self):
        found = findings_for(spec(profile={}), "profile_contact")
        self.assertEqual([f.severity for f in found], ["medium"])

    def test_profile_with_contact(self):
        found = findings_for(spec(profile=dict(BASE_PROFILE)), "profile_contact")
        self.assertEqual(found, [])

    def test_large_unconsented_blast(self):
        found = findings_for(
            spec(flows=[{"name": "Blast", "trigger": "broadcast",
                         "audience": {"source": "website_signup", "size": 20000},
                         "nodes": [{"type": "send_template", "template": "t"}]}]),
            "bulk_risk",
        )
        self.assertEqual([f.severity for f in found], ["medium"])

    def test_consented_blast_is_fine(self):
        found = findings_for(
            spec(flows=[{"name": "Blast", "trigger": "broadcast",
                         "audience": {"source": "website_signup", "size": 20000},
                         "opt_in": {"collected": True, "scope": ["marketing"]},
                         "nodes": [{"type": "send_template", "template": "t"}]}]),
            "bulk_risk",
        )
        self.assertEqual(found, [])


class CleanSpecTests(unittest.TestCase):
    def test_a_tidy_bot_has_no_findings(self):
        result = run(
            spec(
                flows=[
                    {"name": "Menu", "trigger": "inbound_message",
                     "nodes": [{"type": "send_text", "text": "Hello, how can we help?"}, HANDOFF]},
                    OPT_OUT_FLOW,
                ],
                templates=[{"name": "upd", "category": "utility",
                            "body": "Order {{1}} is out for delivery."}],
            )
        )
        self.assertEqual(result.findings, [])
        self.assertEqual(result.worst, "none")


if __name__ == "__main__":
    unittest.main()
