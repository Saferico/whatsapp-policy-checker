# Rule catalogue

43 copy rules and 11 traffic rules, 54 in all. Every rule names the clause it enforces, quotes that clause verbatim, and gives a fix. The quotes below are Meta's own words, read from [the WhatsApp Business Messaging Policy](https://whatsappbusiness.com/policy/) (last updated 2026-09-23) and the [WhatsApp Messaging Guidelines](https://www.whatsapp.com/legal/messaging-guidelines).

This page is generated from the rules by `scripts/gen_catalogue.py`. `tests/test_coverage.py` fails when it is out of date, and when a section of the policy has no rule behind it.

## Coverage by section

| Section | Rules | Rule ids |
| --- | --- | --- |
| 1. Create a Quality Experience | 5 | `opt_in_missing`, `opt_out_missing`, `impersonation`, `profile_contact`, `template_opt_out_hint` |
| 2. WhatsApp Business Platform Specific Terms | 5 | `freeform_outside_window`, `template_purpose`, `escalation_missing`, `template_status`, `template_purpose_drift` |
| 3. Protect Data and Comply with Law | 7 | `payment_data`, `id_data`, `privacy_policy`, `data_reuse`, `health_data`, `cross_customer`, `legal_gating` |
| 4. Prohibited Organizations and Restrictions on Use | 5 | `prohibited_vertical`, `deceptive_copy`, `offensive_content`, `discrimination`, `news_page` |
| 5. Further Guidance on Regulated Verticals | 1 | `regulated_verticals` |
| 6. Additional Requirements for Messages Promoting Online Gambling and Gaming | 1 | `regulated_verticals` |
| 7. Enforcement and Updates | 2 | `bulk_risk`, `quality_signals` |
| Best Practices for Opt-In | 1 | `opt_in_best_practice` |
| Policy for WhatsApp Commerce Features (including offering goods or services for sale) | 2 | `commerce_terms`, `commerce_prohibited` |
| Policy on Government and Political Use | 1 | `political_use` |
| Messaging Guidelines - Do not engage in adversarial behavior | 1 | `unofficial_client` |
| Messaging Guidelines - Do not engage in fraud or spam | 1 | `spam_fraud` |
| Template review: variable parameters | 2 | `template_variables`, `template_samples` |
| Template components: limits | 2 | `template_limits`, `template_format` |
| Template categorization: utility | 1 | `template_utility_specific` |
| Template categorization: marketing | 1 | `template_category` |
| Template categorization: authentication | 1 | `template_category` |
| Template review: rejection reasons | 3 | `template_links`, `template_duplicate`, `threatening_content` |
| Template types: carousel and limited-time offer | 2 | `template_carousel`, `template_offer` |
| Applicable law: EU and UK GDPR | 1 | `consent_proof` |
| Applicable law: Brazil LGPD | 1 | `consent_proof` |
| Applicable law: India DPDP Act | 1 | `consent_proof` |
| Steps to Take if Your Account is Suspended or Terminated | 0 | appeal generator (`wapc appeal`) |

## 1. Create a Quality Experience

### `opt_in_missing`: Opt-in

- Severity: **Critical**
- Clause: [opt_in](https://whatsappbusiness.com/policy/#1-create-a-quality-experience)

> You may only contact people on WhatsApp if: (a) they have given you their mobile phone number or username; and (b) you have received opt-in permission from the recipient confirming that they wish to receive subsequent messages or calls from you.

### `opt_out_missing`: Opt-out

- Severity: **Critical**
- Clause: [opt_out](https://whatsappbusiness.com/policy/#1-create-a-quality-experience)

> You must respect all requests (either on or off WhatsApp) by a person to block, discontinue, or otherwise opt out of communications from you via WhatsApp, including removing that person from your contacts list. Do not confuse, deceive, defraud, mislead, spam, or surprise people with your communications.

### `impersonation`: Impersonation

- Severity: **High**
- Clause: [impersonation](https://whatsappbusiness.com/policy/#1-create-a-quality-experience)

> You may not use WhatsApp for Business to impersonate another business or entity, misrepresent your affiliation with a business or entity or otherwise mislead customers as to the nature of your business or activity on our products.

### `profile_contact`: Business profile

- Severity: **Medium**
- Clause: [profile_contact](https://whatsappbusiness.com/policy/#1-create-a-quality-experience)

> Maintain a WhatsApp Business profile with customer support contact information and one or more of the following: email address, website address, and/or telephone number. Keep all information accurate and up-to-date.

### `template_opt_out_hint`: Stop button

- Severity: **Low**
- Clause: [opt_out](https://whatsappbusiness.com/policy/#1-create-a-quality-experience)

> You must respect all requests (either on or off WhatsApp) by a person to block, discontinue, or otherwise opt out of communications from you via WhatsApp, including removing that person from your contacts list. Do not confuse, deceive, defraud, mislead, spam, or surprise people with your communications.

## 2. WhatsApp Business Platform Specific Terms

### `freeform_outside_window`: 24-hour window

- Severity: **Critical**
- Clause: [24h_window](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms)

> You may reply to a user message without use of a Message Template as long as it's within the 24-hour customer service window, which opens and resets with each user message. Outside the 24-hour customer service window, you may only send messages via approved Message Templates.

### `template_purpose`: Template purpose

- Severity: **High**
- Clause: [template_purpose](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms)

> You may only initiate conversations using an approved Message Template (as defined in our documentation). Any Message Template must comply with our terms and these policies, and only be used for its designated purpose.

### `escalation_missing`: Human escalation

- Severity: **High**
- Clause: [escalation](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms)

> You may use automation when responding during the 24-hour window, but must also have available prompt, clear, and direct escalation paths. These escalation paths include: In-Chat Human Agent transfer, Phone number, Email, Web support (on the business website), In-store visits (ex: visit retail store, bank branch), or Support form

### `template_status`: Template status

- Severity: **High**
- Clause: [template_purpose](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms)

> You may only initiate conversations using an approved Message Template (as defined in our documentation). Any Message Template must comply with our terms and these policies, and only be used for its designated purpose.

### `template_purpose_drift`: Template purpose

- Severity: **Medium**
- Clause: [platform_terms](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms)

> Any Message Template must comply with our terms and these policies, and only be used for its designated purpose.

## 3. Protect Data and Comply with Law

### `payment_data`: Sensitive identifiers

- Severity: **Critical**
- Clause: [sensitive_identifiers](https://whatsappbusiness.com/policy/#3-protect-data-and-comply-with-law)

> Don't share or ask people to share full length individual payment card numbers, financial account numbers, personal ID card numbers, or other sensitive identifiers.

### `id_data`: Sensitive identifiers

- Severity: **High**
- Clause: [sensitive_identifiers](https://whatsappbusiness.com/policy/#3-protect-data-and-comply-with-law)

> Don't share or ask people to share full length individual payment card numbers, financial account numbers, personal ID card numbers, or other sensitive identifiers.

### `privacy_policy`: Privacy

- Severity: **High**
- Clause: [privacy_policy](https://whatsappbusiness.com/policy/#3-protect-data-and-comply-with-law)

> You are responsible for and must secure all necessary notices, permissions, and consents to collect, use, and share people's content and information, including maintaining a published privacy policy, and otherwise complying with applicable law.

### `data_reuse`: Data use

- Severity: **High**
- Clause: [data_reuse](https://whatsappbusiness.com/policy/#3-protect-data-and-comply-with-law)

> Don't use any data obtained from us about a person you message within WhatsApp, other than the content of message threads, for any purpose other than as reasonably necessary to support messaging with that person.

### `health_data`: Health data

- Severity: **High**
- Clause: [health_data](https://whatsappbusiness.com/policy/#3-protect-data-and-comply-with-law)

> Don't use WhatsApp for telemedicine or to send or request any health related information, if applicable regulations prohibit distribution of such information to systems that do not meet heightened requirements to handle health related information.

### `cross_customer`: Customer privacy

- Severity: **High**
- Clause: [cross_customer](https://whatsappbusiness.com/policy/#3-protect-data-and-comply-with-law)

> You may not forward or otherwise share information from a customer chat with any other customer.

### `legal_gating`: Age and geography gating

- Severity: **High**
- Clause: [legal_gating](https://whatsappbusiness.com/policy/#3-protect-data-and-comply-with-law)

> You must ensure – through technical and organizational measures – that messages are gated per legal age, geographic requirements, and comply with all applicable local laws, required or established industry codes, guidelines, licenses, age, privacy and safety country and regulatory requirements.

## 4. Prohibited Organizations and Restrictions on Use

### `prohibited_vertical`: Prohibited goods and services

- Severity: **Critical**
- Clause: [prohibited_goods](https://whatsappbusiness.com/policy/#4-prohibited-organizations-and-restrictions-on-use)

> We prohibit use of WhatsApp for Business for buying, selling, promoting, or otherwise facilitating the exchange of certain regulated or restricted goods and services listed below, as determined in our sole discretion. These prohibitions apply irrespective of the global or local licenses, registrations, or other approvals your business may hold.

### `deceptive_copy`: Deceptive copy

- Severity: **High**
- Clause: [prohibited_goods](https://whatsappbusiness.com/policy/#4-prohibited-organizations-and-restrictions-on-use)

> We prohibit use of WhatsApp for Business for buying, selling, promoting, or otherwise facilitating the exchange of certain regulated or restricted goods and services listed below, as determined in our sole discretion. These prohibitions apply irrespective of the global or local licenses, registrations, or other approvals your business may hold.

### `offensive_content`: Offensive content

- Severity: **High**
- Clause: [offensive](https://whatsappbusiness.com/policy/#4-prohibited-organizations-and-restrictions-on-use)

> Messages must not contain offensive content, for example sexually explicit materials or nudity, determined at our sole discretion.

### `discrimination`: Discrimination

- Severity: **High**
- Clause: [discrimination](https://whatsappbusiness.com/policy/#4-prohibited-organizations-and-restrictions-on-use)

> Organizations must not wrongfully discriminate or suggest a preference for or against people because of a personal characteristic, included but not limited to, race, ethnicity, color, national origin, citizenship, religion, age, sex, sexual orientation, gender identity, family status, marital status, disability, or medical or genetic condition.

### `news_page`: News publishers

- Severity: **Medium**
- Clause: [news_page](https://whatsappbusiness.com/policy/#4-prohibited-organizations-and-restrictions-on-use)

> Organizations that primarily publish news content must be registered as a News Page through Facebook.

## 5. Further Guidance on Regulated Verticals

### `regulated_verticals`: Regulated verticals

- Severity: **High**
- Clause: [regulated_verticals](https://whatsappbusiness.com/policy/#5-further-guidance-on-regulated-verticals-1); also [gambling_permission](https://whatsappbusiness.com/policy/#6-additional-requirements-for-messages-promoting-online-gambling-and-gaming-using-the-whatsapp-business-platform), [regulated_age](https://whatsappbusiness.com/policy/#5-further-guidance-on-regulated-verticals-1), [regulated_business_app](https://whatsappbusiness.com/policy/#5-further-guidance-on-regulated-verticals-1), [regulated_countries](https://whatsappbusiness.com/policy/#5-further-guidance-on-regulated-verticals-1)

> We allow the use of the WhatsApp Business Platform, for messaging about the Regulated Verticals listed below in this Section 5, in limited countries, and pursuant to applicable law.

## 6. Additional Requirements for Messages Promoting Online Gambling and Gaming

### `regulated_verticals`: Regulated verticals

- Severity: **High**
- Clause: [regulated_verticals](https://whatsappbusiness.com/policy/#5-further-guidance-on-regulated-verticals-1); also [gambling_permission](https://whatsappbusiness.com/policy/#6-additional-requirements-for-messages-promoting-online-gambling-and-gaming-using-the-whatsapp-business-platform), [regulated_age](https://whatsappbusiness.com/policy/#5-further-guidance-on-regulated-verticals-1), [regulated_business_app](https://whatsappbusiness.com/policy/#5-further-guidance-on-regulated-verticals-1), [regulated_countries](https://whatsappbusiness.com/policy/#5-further-guidance-on-regulated-verticals-1)

> We allow the use of the WhatsApp Business Platform, for messaging about the Regulated Verticals listed below in this Section 5, in limited countries, and pursuant to applicable law.

## 7. Enforcement and Updates

### `bulk_risk`: Bulk messaging

- Severity: **Medium**
- Clause: [bulk_messaging](https://whatsappbusiness.com/policy/#7-enforcement-and-updates)

> If you use or operate a service which utilizes WhatsApp in violation of our terms or policies, such as messaging people at scale in an unauthorized manner, we have the right to limit or remove your access to WhatsApp for Business.

### `quality_signals`: Account health

- Severity: **High**
- Clause: [enforcement](https://whatsappbusiness.com/policy/#7-enforcement-and-updates)

> We may limit or remove your access to or use of WhatsApp for Business, or limit your ability to send messages, if you receive significant amounts of negative feedback, cause harm to WhatsApp or our users, violate or encourage others to violate our terms or policies, or to maintain a high quality experience on WhatsApp, as determined in our sole discretion.

## Best Practices for Opt-In

### `opt_in_best_practice`: Opt-in categories

- Severity: **Medium**
- Clause: [opt_in_best_practice](https://whatsappbusiness.com/policy/#best-practices-for-opt-in-1)

> Obtaining an opt-in that encompasses the different categories of messages that you will send (ex: order updates, relevant offers, product recommendations, etc.) ... Provide clear instructions for how people can opt out of receiving specific categories of messages or calls, and honor these requests.

## Policy for WhatsApp Commerce Features (including offering goods or services for sale)

### `commerce_terms`: Commerce terms

- Severity: **High**
- Clause: [commerce_policy](https://whatsappbusiness.com/policy/#policy-for-whatsapp-commerce-features-including-offering-goods-or-services-for-sale)

> If you use Catalogs, or provide any other commerce experiences to sell goods or services, you must comply with the policies and prohibitions listed in the Meta Commerce Policy as well as all applicable terms, laws and regulations.

### `commerce_prohibited`: Commerce items

- Severity: **Critical**
- Clause: [commerce_policy](https://whatsappbusiness.com/policy/#policy-for-whatsapp-commerce-features-including-offering-goods-or-services-for-sale)

> If you use Catalogs, or provide any other commerce experiences to sell goods or services, you must comply with the policies and prohibitions listed in the Meta Commerce Policy as well as all applicable terms, laws and regulations.

## Policy on Government and Political Use

### `political_use`: Political use

- Severity: **Critical**
- Clause: [political](https://whatsappbusiness.com/policy/#policy-on-government-and-political-use)

> We prohibit the use of the WhatsApp Business Platform by Political Parties, Politicians, Political Candidates, and Political Campaigns. We prohibit the use of the WhatsApp Business Platform by Law Enforcement Agencies, Military Services, National Security and Intelligence Agencies.

## Messaging Guidelines - Do not engage in adversarial behavior

### `unofficial_client`: Sending method

- Severity: **Critical**
- Clause: [guidelines_automation](https://www.whatsapp.com/legal/messaging-guidelines)

> Do not engage in adversarial behavior. This includes efforts to undermine WhatsApp integrity systems, abuse reporting tools, compromise user accounts, scrape data, or use unofficial clients, bulk messaging, auto-messaging, auto-dialing, or automation to harm WhatsApp or our users.

## Messaging Guidelines - Do not engage in fraud or spam

### `spam_fraud`: Fraud and spam

- Severity: **Critical**
- Clause: [guidelines_spam](https://www.whatsapp.com/legal/messaging-guidelines)

> Do not engage in fraud or spam. This includes repeated unwanted contact with WhatsApp users, and activity that scams or defrauds WhatsApp or our users through purposeful deception or impersonation.

## Template review: variable parameters

### `template_variables`: Template placeholders

- Severity: **High**
- Clause: [template_variables](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-review/)

> The message template cannot start or end with a parameter (dangling parameters are not allowed).

### `template_samples`: Template samples

- Severity: **Low**
- Clause: [template_variables](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-review/)

> The message template cannot start or end with a parameter (dangling parameters are not allowed).

## Template components: limits

### `template_limits`: Template limits

- Severity: **High**
- Clause: [template_limits](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/components)

> Header text: 60 characters maximum, one parameter. Body: 1024 characters maximum. Footer: 60 characters maximum, no variables. Button text: 40 characters maximum. At most 10 buttons, of which at most 2 URL buttons, 1 phone number button and 1 copy code button. URL: 2000 characters, one variable, appended to the end.

### `template_format`: Template formatting

- Severity: **Medium**
- Clause: [template_limits](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/components)

> Header text: 60 characters maximum, one parameter. Body: 1024 characters maximum. Footer: 60 characters maximum, no variables. Button text: 40 characters maximum. At most 10 buttons, of which at most 2 URL buttons, 1 phone number button and 1 copy code button. URL: 2000 characters, one variable, appended to the end.

## Template categorization: utility

### `template_utility_specific`: Utility template content

- Severity: **Medium**
- Clause: [template_utility](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-categorization)

> Must be non-promotional, not containing any promotional or persuasive intent.

## Template categorization: marketing

### `template_category`: Template category

- Severity: **High**
- Clause: [template_otp](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-categorization); also [template_auth](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-categorization), [template_unclear](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-categorization)

> Only authentication templates can be used to send a one-time passcode for identity verification.

## Template categorization: authentication

### `template_category`: Template category

- Severity: **High**
- Clause: [template_otp](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-categorization); also [template_auth](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-categorization), [template_unclear](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-categorization)

> Only authentication templates can be used to send a one-time passcode for identity verification.

## Template review: rejection reasons

### `template_links`: Template links

- Severity: **Medium**
- Clause: [template_spam](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-review/)

> Template review rejects content that is spam or scam-like, abusive or threatening, and templates whose body and footer duplicate an existing template.

### `template_duplicate`: Duplicate templates

- Severity: **Medium**
- Clause: [template_spam](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-review/)

> Template review rejects content that is spam or scam-like, abusive or threatening, and templates whose body and footer duplicate an existing template.

### `threatening_content`: Threats

- Severity: **High**
- Clause: [template_threat](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-review/)

> The content contains potentially abusive or threatening content, such as threatening a customer with legal action or threatening to publicly shame them.

## Template types: carousel and limited-time offer

### `template_carousel`: Carousel templates

- Severity: **High**
- Clause: [template_carousel](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/marketing-templates/media-card-carousel-templates/)

> All cards defined on a template must have the same components.

### `template_offer`: Limited-time offers

- Severity: **High**
- Clause: [template_lto](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/marketing-templates/limited-time-offer-templates)

> Only templates categorized as MARKETING are supported. Footer components are not supported.

## Applicable law: EU and UK GDPR

### `consent_proof`: Proof of consent

- Severity: **Medium**
- Clause: [law_gdpr](https://eur-lex.europa.eu/eli/reg/2016/679/oj); also [law_dpdp](https://www.indiacode.nic.in/bitstream/123456789/22037/2/a2023-22.pdf), [law_lgpd](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm)

> Where processing is based on consent, the controller shall be able to demonstrate that the data subject has consented to processing of his or her personal data. (Article 7(1))

## Applicable law: Brazil LGPD

### `consent_proof`: Proof of consent

- Severity: **Medium**
- Clause: [law_gdpr](https://eur-lex.europa.eu/eli/reg/2016/679/oj); also [law_dpdp](https://www.indiacode.nic.in/bitstream/123456789/22037/2/a2023-22.pdf), [law_lgpd](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm)

> Where processing is based on consent, the controller shall be able to demonstrate that the data subject has consented to processing of his or her personal data. (Article 7(1))

## Applicable law: India DPDP Act

### `consent_proof`: Proof of consent

- Severity: **Medium**
- Clause: [law_gdpr](https://eur-lex.europa.eu/eli/reg/2016/679/oj); also [law_dpdp](https://www.indiacode.nic.in/bitstream/123456789/22037/2/a2023-22.pdf), [law_lgpd](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm)

> Where processing is based on consent, the controller shall be able to demonstrate that the data subject has consented to processing of his or her personal data. (Article 7(1))

## Traffic rules

These read a Cloud API webhook log or a send log instead of a description of the bot, so their evidence is what was actually sent, with timestamps and Meta's own error codes.

- `traffic_window_violation`: Traffic: 24-hour window (Critical), clause [24h_window](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms)
- `traffic_reengagement`: Traffic: re-engagement errors (Critical), clause [24h_window](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms)
- `traffic_opt_out_ignored`: Traffic: opt-out ignored (Critical), clause [opt_out](https://whatsappbusiness.com/policy/#1-create-a-quality-experience)
- `traffic_policy_block`: Traffic: account block (Critical), clause [enforcement](https://whatsappbusiness.com/policy/#7-enforcement-and-updates)
- `traffic_repeat_no_reply`: Traffic: repeated one-way contact (Medium), clause [guidelines_spam](https://www.whatsapp.com/legal/messaging-guidelines)
- `traffic_cold_audience`: Traffic: cold marketing list (Medium), clause [opt_in](https://whatsappbusiness.com/policy/#1-create-a-quality-experience)
- `traffic_undeliverable`: Traffic: dead numbers (Medium), clause [opt_in](https://whatsappbusiness.com/policy/#1-create-a-quality-experience)
- `traffic_rate_limit`: Traffic: rate limits (Medium), clause [bulk_messaging](https://whatsappbusiness.com/policy/#7-enforcement-and-updates)
- `traffic_marketing_opt_out`: Traffic: marketing turned off (High), clause [opt_out](https://whatsappbusiness.com/policy/#1-create-a-quality-experience)
- `traffic_template_errors`: Traffic: template refused (High), clause [template_purpose](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms)
- `traffic_frequency_cap`: Traffic: marketing frequency cap (Medium), clause [enforcement](https://whatsappbusiness.com/policy/#7-enforcement-and-updates)

## What the catalogue does not cover

The rules read copy, spec structure and traffic logs. They do not read your Meta account: no quality rating, no template history, no billing state, and no decision Meta has made about your number. A clean run means nothing in this catalogue fired, not that Meta has approved anything.
