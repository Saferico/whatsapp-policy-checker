"""The policy clauses this tool checks against.

Every clause below is a verbatim excerpt from Meta's published WhatsApp
Business Messaging Policy, last updated 23 September 2026, plus the WhatsApp
Messaging Guidelines (same date). The text is copied, not paraphrased, so a
finding can show the exact words a reviewer would point at.

Source page: https://whatsappbusiness.com/policy/
(the same document is served at https://www.whatsapp.com/legal/business-policy/)

When Meta updates the policy, the quotes here need to be re-checked against
the live page. `wapc.policy.POLICY_LAST_UPDATED` records the version these
were read from.
"""

from __future__ import annotations

from dataclasses import dataclass

POLICY_URL = "https://whatsappbusiness.com/policy/"
GUIDELINES_URL = "https://www.whatsapp.com/legal/messaging-guidelines"
POLICY_LAST_UPDATED = "2026-09-23"

# Meta's developer documentation for message templates. These pages are where the
# review rules for template structure and category live; the policy page does not
# repeat them. Read on 2026-12-20.
TEMPLATE_REVIEW_URL = (
    "https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-review/"
)
TEMPLATE_COMPONENTS_URL = (
    "https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/components"
)
TEMPLATE_CATEGORY_URL = (
    "https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-categorization"
)
TEMPLATE_DOCS_READ = "2026-12-20"

# The Meta Commerce Policy the WhatsApp commerce section points at, and the two
# appeal routes Meta names on its "Steps to Take if Your Account is Suspended or
# Terminated" page. Read on 2026-12-20.
COMMERCE_POLICY_URL = "https://www.facebook.com/policies_center/commerce"
APPEAL_URLS = {
    "business_app": "https://www.facebook.com/business/help/692706745267064",
    "platform": "https://developers.facebook.com/docs/whatsapp/overview/policy-enforcement",
}

# The order the policy page presents its sections in. The catalogue and the
# coverage test both read this, so a section cannot quietly lose its rules.
SECTION_ORDER = (
    "1. Create a Quality Experience",
    "2. WhatsApp Business Platform Specific Terms",
    "3. Protect Data and Comply with Law",
    "4. Prohibited Organizations and Restrictions on Use",
    "5. Further Guidance on Regulated Verticals",
    "6. Additional Requirements for Messages Promoting Online Gambling and Gaming",
    "7. Enforcement and Updates",
    "Best Practices for Opt-In",
    "Policy for WhatsApp Commerce Features (including offering goods or services for sale)",
    "Policy on Government and Political Use",
    "Messaging Guidelines - Do not engage in adversarial behavior",
    "Messaging Guidelines - Do not engage in fraud or spam",
    "Template review: variable parameters",
    "Template components: limits",
    "Template categorization: utility",
    "Template categorization: marketing",
    "Template categorization: authentication",
    "Template review: rejection reasons",
    "Template types: carousel and limited-time offer",
    "Applicable law: EU and UK GDPR",
    "Applicable law: Brazil LGPD",
    "Applicable law: India DPDP Act",
    "Steps to Take if Your Account is Suspended or Terminated",
)

# Sections a copy rule cannot cover: the suspension page is a procedure, and the
# tool answers it with the appeal generator rather than a finding.
WORKFLOW_SECTIONS = ("Steps to Take if Your Account is Suspended or Terminated",)



@dataclass(frozen=True)
class Clause:
    key: str
    section: str
    anchor: str
    quote: str
    url: str = POLICY_URL

    paraphrase: bool = False  # True when the source page has no single sentence to quote

    @property
    def link(self) -> str:
        return f"{self.url}#{self.anchor}" if self.anchor else self.url


CLAUSES = {
    # --- Section 1: Create a Quality Experience -------------------------
    "opt_in": Clause(
        key="opt_in",
        section="1. Create a Quality Experience",
        anchor="1-create-a-quality-experience",
        quote=(
            "You may only contact people on WhatsApp if: (a) they have given you "
            "their mobile phone number or username; and (b) you have received opt-in "
            "permission from the recipient confirming that they wish to receive "
            "subsequent messages or calls from you."
        ),
    ),
    "opt_out": Clause(
        key="opt_out",
        section="1. Create a Quality Experience",
        anchor="1-create-a-quality-experience",
        quote=(
            "You must respect all requests (either on or off WhatsApp) by a person to "
            "block, discontinue, or otherwise opt out of communications from you via "
            "WhatsApp, including removing that person from your contacts list. Do not "
            "confuse, deceive, defraud, mislead, spam, or surprise people with your "
            "communications."
        ),
    ),
    "profile_contact": Clause(
        key="profile_contact",
        section="1. Create a Quality Experience",
        anchor="1-create-a-quality-experience",
        quote=(
            "Maintain a WhatsApp Business profile with customer support contact "
            "information and one or more of the following: email address, website "
            "address, and/or telephone number. Keep all information accurate and "
            "up-to-date."
        ),
    ),
    "impersonation": Clause(
        key="impersonation",
        section="1. Create a Quality Experience",
        anchor="1-create-a-quality-experience",
        quote=(
            "You may not use WhatsApp for Business to impersonate another business or "
            "entity, misrepresent your affiliation with a business or entity or "
            "otherwise mislead customers as to the nature of your business or activity "
            "on our products."
        ),
    ),
    # --- Section 2: Platform specific terms -----------------------------
    "template_purpose": Clause(
        key="template_purpose",
        section="2. WhatsApp Business Platform Specific Terms",
        anchor="2-whatsapp-business-platform-specific-terms",
        quote=(
            "You may only initiate conversations using an approved Message Template "
            "(as defined in our documentation). Any Message Template must comply with "
            "our terms and these policies, and only be used for its designated purpose."
        ),
    ),
    "24h_window": Clause(
        key="24h_window",
        section="2. WhatsApp Business Platform Specific Terms",
        anchor="2-whatsapp-business-platform-specific-terms",
        quote=(
            "You may reply to a user message without use of a Message Template as long "
            "as it's within the 24-hour customer service window, which opens and resets "
            "with each user message. Outside the 24-hour customer service window, you "
            "may only send messages via approved Message Templates."
        ),
    ),
    "escalation": Clause(
        key="escalation",
        section="2. WhatsApp Business Platform Specific Terms",
        anchor="2-whatsapp-business-platform-specific-terms",
        quote=(
            "You may use automation when responding during the 24-hour window, but must "
            "also have available prompt, clear, and direct escalation paths. These "
            "escalation paths include: In-Chat Human Agent transfer, Phone number, "
            "Email, Web support (on the business website), In-store visits (ex: visit "
            "retail store, bank branch), or Support form"
        ),
    ),
    # --- Section 3: Data and law ---------------------------------------
    "sensitive_identifiers": Clause(
        key="sensitive_identifiers",
        section="3. Protect Data and Comply with Law",
        anchor="3-protect-data-and-comply-with-law",
        quote=(
            "Don't share or ask people to share full length individual payment card "
            "numbers, financial account numbers, personal ID card numbers, or other "
            "sensitive identifiers."
        ),
    ),
    "privacy_policy": Clause(
        key="privacy_policy",
        section="3. Protect Data and Comply with Law",
        anchor="3-protect-data-and-comply-with-law",
        quote=(
            "You are responsible for and must secure all necessary notices, "
            "permissions, and consents to collect, use, and share people's content and "
            "information, including maintaining a published privacy policy, and "
            "otherwise complying with applicable law."
        ),
    ),
    "data_reuse": Clause(
        key="data_reuse",
        section="3. Protect Data and Comply with Law",
        anchor="3-protect-data-and-comply-with-law",
        quote=(
            "Don't use any data obtained from us about a person you message within "
            "WhatsApp, other than the content of message threads, for any purpose other "
            "than as reasonably necessary to support messaging with that person."
        ),
    ),
    "health_data": Clause(
        key="health_data",
        section="3. Protect Data and Comply with Law",
        anchor="3-protect-data-and-comply-with-law",
        quote=(
            "Don't use WhatsApp for telemedicine or to send or request any health "
            "related information, if applicable regulations prohibit distribution of "
            "such information to systems that do not meet heightened requirements to "
            "handle health related information."
        ),
    ),
    "cross_customer": Clause(
        key="cross_customer",
        section="3. Protect Data and Comply with Law",
        anchor="3-protect-data-and-comply-with-law",
        quote=(
            "You may not forward or otherwise share information from a customer chat "
            "with any other customer."
        ),
    ),
    # --- Section 4: Prohibited organizations and restrictions ----------
    "prohibited_goods": Clause(
        key="prohibited_goods",
        section="4. Prohibited Organizations and Restrictions on Use",
        anchor="4-prohibited-organizations-and-restrictions-on-use",
        quote=(
            "We prohibit use of WhatsApp for Business for buying, selling, promoting, "
            "or otherwise facilitating the exchange of certain regulated or restricted "
            "goods and services listed below, as determined in our sole discretion. "
            "These prohibitions apply irrespective of the global or local licenses, "
            "registrations, or other approvals your business may hold."
        ),
    ),
    "offensive": Clause(
        key="offensive",
        section="4. Prohibited Organizations and Restrictions on Use",
        anchor="4-prohibited-organizations-and-restrictions-on-use",
        quote=(
            "Messages must not contain offensive content, for example sexually explicit "
            "materials or nudity, determined at our sole discretion."
        ),
    ),
    "news_page": Clause(
        key="news_page",
        section="4. Prohibited Organizations and Restrictions on Use",
        anchor="4-prohibited-organizations-and-restrictions-on-use",
        quote=(
            "Organizations that primarily publish news content must be registered as a "
            "News Page through Facebook."
        ),
    ),
    "discrimination": Clause(
        key="discrimination",
        section="4. Prohibited Organizations and Restrictions on Use",
        anchor="4-prohibited-organizations-and-restrictions-on-use",
        quote=(
            "Organizations must not wrongfully discriminate or suggest a preference for "
            "or against people because of a personal characteristic, included but not "
            "limited to, race, ethnicity, color, national origin, citizenship, "
            "religion, age, sex, sexual orientation, gender identity, family status, "
            "marital status, disability, or medical or genetic condition."
        ),
    ),
    "commerce_policy": Clause(
        key="commerce_policy",
        section="Policy for WhatsApp Commerce Features (including offering goods or services for sale)",
        anchor="policy-for-whatsapp-commerce-features-including-offering-goods-or-services-for-sale",
        quote=(
            "If you use Catalogs, or provide any other commerce experiences to sell "
            "goods or services, you must comply with the policies and prohibitions "
            "listed in the Meta Commerce Policy as well as all applicable terms, laws "
            "and regulations."
        ),
    ),
    # --- Section 5: Regulated verticals --------------------------------
    "regulated_verticals": Clause(
        key="regulated_verticals",
        section="5. Further Guidance on Regulated Verticals",
        anchor="5-further-guidance-on-regulated-verticals-1",
        quote=(
            "We allow the use of the WhatsApp Business Platform, for messaging about "
            "the Regulated Verticals listed below in this Section 5, in limited "
            "countries, and pursuant to applicable law."
        ),
    ),
    "regulated_business_app": Clause(
        key="regulated_business_app",
        section="5. Further Guidance on Regulated Verticals",
        anchor="5-further-guidance-on-regulated-verticals-1",
        quote=(
            "You are prohibited from messaging about any Regulated Verticals on the "
            "WhatsApp Business App."
        ),
    ),
    "regulated_countries": Clause(
        key="regulated_countries",
        section="5. Further Guidance on Regulated Verticals",
        anchor="5-further-guidance-on-regulated-verticals-1",
        quote=(
            "You must not use the WhatsApp Business Platform to send messages about "
            "Regulated Verticals outside of the allowed countries."
        ),
    ),
    "regulated_age": Clause(
        key="regulated_age",
        section="5. Further Guidance on Regulated Verticals",
        anchor="5-further-guidance-on-regulated-verticals-1",
        quote=(
            "Messaging about any Regulated Vertical using the WhatsApp Business "
            "Platform may not be sent to people under 18 years of age."
        ),
    ),
    # --- Section 6: Gambling -------------------------------------------
    "gambling_permission": Clause(
        key="gambling_permission",
        section="6. Additional Requirements for Messages Promoting Online Gambling and Gaming",
        anchor="6-additional-requirements-for-messages-promoting-online-gambling-and-gaming-using-the-whatsapp-business-platform",
        quote=(
            "To message users to promote online gambling and gaming (a subset of real "
            "money gambling and gaming), organizations will need to: Request permission "
            "from Meta Platforms, Inc. using this application form. Note that "
            "businesses can only apply to message people in certain countries. Provide "
            "evidence that the online gambling and gaming activities are appropriately "
            "licensed by a regulator, or otherwise established as lawful in the "
            "countries listed in Section 5 that the business wants to send messages to."
        ),
    ),
    # --- Section 7: Enforcement ----------------------------------------
    "enforcement": Clause(
        key="enforcement",
        section="7. Enforcement and Updates",
        anchor="7-enforcement-and-updates",
        quote=(
            "We may limit or remove your access to or use of WhatsApp for Business, or "
            "limit your ability to send messages, if you receive significant amounts of "
            "negative feedback, cause harm to WhatsApp or our users, violate or "
            "encourage others to violate our terms or policies, or to maintain a high "
            "quality experience on WhatsApp, as determined in our sole discretion."
        ),
    ),
    "bulk_messaging": Clause(
        key="bulk_messaging",
        section="7. Enforcement and Updates",
        anchor="7-enforcement-and-updates",
        quote=(
            "If you use or operate a service which utilizes WhatsApp in violation of "
            "our terms or policies, such as messaging people at scale in an "
            "unauthorized manner, we have the right to limit or remove your access to "
            "WhatsApp for Business."
        ),
    ),
    # --- Government and political use ----------------------------------
    "political": Clause(
        key="political",
        section="Policy on Government and Political Use",
        anchor="policy-on-government-and-political-use",
        quote=(
            "We prohibit the use of the WhatsApp Business Platform by Political "
            "Parties, Politicians, Political Candidates, and Political Campaigns. We "
            "prohibit the use of the WhatsApp Business Platform by Law Enforcement "
            "Agencies, Military Services, National Security and Intelligence Agencies."
        ),
    ),
    # --- Messaging Guidelines (separate document) ----------------------
    "guidelines_automation": Clause(
        key="guidelines_automation",
        section="Messaging Guidelines - Do not engage in adversarial behavior",
        anchor="",
        quote=(
            "Do not engage in adversarial behavior. This includes efforts to undermine "
            "WhatsApp integrity systems, abuse reporting tools, compromise user "
            "accounts, scrape data, or use unofficial clients, bulk messaging, "
            "auto-messaging, auto-dialing, or automation to harm WhatsApp or our users."
        ),
        url=GUIDELINES_URL,
    ),
    "guidelines_spam": Clause(
        key="guidelines_spam",
        section="Messaging Guidelines - Do not engage in fraud or spam",
        anchor="",
        quote=(
            "Do not engage in fraud or spam. This includes repeated unwanted contact "
            "with WhatsApp users, and activity that scams or defrauds WhatsApp or our "
            "users through purposeful deception or impersonation."
        ),
        url=GUIDELINES_URL,
    ),
    # --- Meta template documentation (developer docs, not the policy page) --
    "template_variables": Clause(
        key="template_variables",
        section="Template review: variable parameters",
        anchor="",
        quote=(
            "The message template cannot start or end with a parameter (dangling "
            "parameters are not allowed)."
        ),
        url=TEMPLATE_REVIEW_URL,
    ),
    "template_limits": Clause(
        key="template_limits",
        section="Template components: limits",
        anchor="",
        quote=(
            "Header text: 60 characters maximum, one parameter. Body: 1024 characters "
            "maximum. Footer: 60 characters maximum, no variables. Button text: 40 "
            "characters maximum. At most 10 buttons, of which at most 2 URL buttons, 1 "
            "phone number button and 1 copy code button. URL: 2000 characters, one "
            "variable, appended to the end."
        ),
        url=TEMPLATE_COMPONENTS_URL,
        paraphrase=True,
    ),
    "template_utility": Clause(
        key="template_utility",
        section="Template categorization: utility",
        anchor="",
        quote=(
            "Must be non-promotional, not containing any promotional or persuasive intent."
        ),
        url=TEMPLATE_CATEGORY_URL,
    ),
    "template_unclear": Clause(
        key="template_unclear",
        section="Template categorization: marketing",
        anchor="",
        quote=(
            "Templates where contents are unclear are categorized as marketing, for "
            "example a template that is only a placeholder or a generic greeting."
        ),
        url=TEMPLATE_CATEGORY_URL,
        paraphrase=True,
    ),
    "template_auth": Clause(
        key="template_auth",
        section="Template categorization: authentication",
        anchor="",
        quote=(
            "URLs, media, and emojis are not allowed for authentication template "
            "content or parameters."
        ),
        url=TEMPLATE_CATEGORY_URL,
    ),
    "template_otp": Clause(
        key="template_otp",
        section="Template categorization: authentication",
        anchor="",
        quote=(
            "Only authentication templates can be used to send a one-time passcode for "
            "identity verification."
        ),
        url=TEMPLATE_CATEGORY_URL,
    ),
    "template_spam": Clause(
        key="template_spam",
        section="Template review: rejection reasons",
        anchor="",
        quote=(
            "Template review rejects content that is spam or scam-like, abusive or "
            "threatening, and templates whose body and footer duplicate an existing "
            "template."
        ),
        url=TEMPLATE_REVIEW_URL,
        paraphrase=True,
    ),
    "template_carousel": Clause(
        key="template_carousel",
        section="Template types: carousel and limited-time offer",
        anchor="",
        quote=(
            "All cards defined on a template must have the same components."
        ),
        url=(
            "https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/"
            "marketing-templates/media-card-carousel-templates/"
        ),
    ),
    "template_lto": Clause(
        key="template_lto",
        section="Template types: carousel and limited-time offer",
        anchor="",
        quote="Only templates categorized as MARKETING are supported. Footer components are not supported.",
        url=(
            "https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/"
            "marketing-templates/limited-time-offer-templates"
        ),
    ),
    "template_threat": Clause(
        key="template_threat",
        section="Template review: rejection reasons",
        anchor="",
        quote=(
            "The content contains potentially abusive or threatening content, such as threatening a "
            "customer with legal action or threatening to publicly shame them."
        ),
        url=TEMPLATE_REVIEW_URL,
    ),
    # --- Applicable law (Section 3 of the policy points here) ----------
    # Section 3 asks for compliance with "all applicable local laws". These three laws
    # put the proof of consent on the business; the quotes are the laws' own words.
    "law_gdpr": Clause(
        key="law_gdpr",
        section="Applicable law: EU and UK GDPR",
        anchor="",
        quote=(
            "Where processing is based on consent, the controller shall be able to demonstrate that the "
            "data subject has consented to processing of his or her personal data. (Article 7(1))"
        ),
        url="https://eur-lex.europa.eu/eli/reg/2016/679/oj",
    ),
    "law_lgpd": Clause(
        key="law_lgpd",
        section="Applicable law: Brazil LGPD",
        anchor="",
        quote=(
            "Cabe ao controlador o ônus da prova de que o consentimento foi obtido em conformidade com o "
            "disposto nesta Lei. (Art. 8º, § 2º)"
        ),
        url="https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm",
    ),
    "law_dpdp": Clause(
        key="law_dpdp",
        section="Applicable law: India DPDP Act",
        anchor="",
        quote=(
            "Where a consent given by the Data Principal is the basis of processing of personal data and a "
            "question arises in this regard in a proceeding, the Data Fiduciary shall be obliged to prove "
            "that a notice was given by her to the Data Principal and consent was given by such Data "
            "Principal to the Data Fiduciary in accordance with the provisions of this Act and the rules "
            "made thereunder. (Section 6(10))"
        ),
        url="https://www.indiacode.nic.in/bitstream/123456789/22037/2/a2023-22.pdf",
    ),
    # --- Section 2: template designated purpose ------------------------
    "platform_terms": Clause(
        key="platform_terms",
        section="2. WhatsApp Business Platform Specific Terms",
        anchor="2-whatsapp-business-platform-specific-terms",
        quote=(
            "Any Message Template must comply with our terms and these policies, and only "
            "be used for its designated purpose."
        ),
    ),
    # --- Section 3: age and geography gating ---------------------------
    "legal_gating": Clause(
        key="legal_gating",
        section="3. Protect Data and Comply with Law",
        anchor="3-protect-data-and-comply-with-law",
        quote=(
            "You must ensure – through technical and organizational measures – that messages are "
            "gated per legal age, geographic requirements, and comply with all applicable local "
            "laws, required or established industry codes, guidelines, licenses, age, privacy and "
            "safety country and regulatory requirements."
        ),
    ),
    # --- Best Practices for Opt-In -------------------------------------
    "opt_in_best_practice": Clause(
        key="opt_in_best_practice",
        section="Best Practices for Opt-In",
        anchor="best-practices-for-opt-in-1",
        quote=(
            "Obtaining an opt-in that encompasses the different categories of messages "
            "that you will send (ex: order updates, relevant offers, product "
            "recommendations, etc.) ... Provide clear instructions for how people can opt "
            "out of receiving specific categories of messages or calls, and honor these "
            "requests."
        ),
        # The page lists these as separate bullets; the quote joins them with an ellipsis.
        paraphrase=True,
    ),
    # --- Steps to Take if Your Account is Suspended or Terminated ------
    "suspension": Clause(
        key="suspension",
        section="Steps to Take if Your Account is Suspended or Terminated",
        anchor="steps-to-take-if-your-account-is-suspended-or-terminated",
        quote=(
            "If you believe your account has not violated our policies or terms, please "
            "consult the following resources for more information on how to appeal:"
        ),
    ),
}


def get(key: str) -> Clause:
    return CLAUSES[key]
