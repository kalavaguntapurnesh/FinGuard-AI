# Existing Solutions and Research Framework

Initial source review completed 24 December 2026. Product statements below are limited to the public official sources listed in [references.md](references.md). Vendor claims are not independently validated. A feature not described in a checked source is marked **Pending research**; that wording does not imply the product lacks the feature.

## Candidate products and sources

| Candidate | Official source checked | Access outcome |
|---|---|---|
| Norton Genie | https://genie.norton.com/ | Redirected to a Norton product page that returned HTTP 403. Capabilities remain pending research. |
| Bitdefender Scamio | https://www.bitdefender.com/en-gb/consumer/scamio | Product page accessible. |
| Google Messages spam and scam protection | https://support.google.com/messages/answer/9327903?hl=en | Official help page accessible. |
| Apple messaging safety features | https://support.apple.com/en-us/111104 and https://support.apple.com/en-us/102568 | Official support pages accessible. |

## Comparison framework

| Capability / evaluation dimension | Norton Genie | Bitdefender Scamio | Google Messages | Apple messaging safety |
|---|---|---|---|---|
| SMS scam detection | Pending research; product page access blocked | User can submit text for scam analysis; SMS-specific operation pending research | Official help describes spam/scam detection in Messages | Unknown-sender iMessage filtering and junk reporting documented; dedicated SMS-scam classification pending research |
| Phishing detection | Pending research | Product page describes phishing-attempt detection | Official help includes phishing attempts among harmful content | Safety guidance discusses phishing; automated message classification pending research |
| URL analysis | Pending research | User can submit a link for analysis; analysis details pending | URL safety check documented; page says the URL is uploaded to Google | Advice not to follow suspicious links documented; automated URL analysis pending |
| AI-based detection | Pending research | Product page describes an AI chatbot | Standard on-device ML and optional enhanced Private AI Compute/Gemini processing described | Pending research |
| Scam explanations | Pending research | Page describes key elements considered; per-result explanation behavior pending | Warning/reporting behavior described; explanation detail pending | Guidance content documented; classifier explanations pending |
| Protective recommendations | Pending research | Practical tips are a stated feature | Reporting, protection-mode controls and help links documented | Safety guidance, reporting and blocking instructions documented |
| Banking-specific focus | Pending research | Banking-specific coverage pending research | Banking-specific coverage pending research | Banking-specific coverage pending research |
| Model-level feature explanations | Pending research | Pending research | Pending research | Pending research |
| Reproducible training | Pending research | Pending research | Pending research | Pending research |
| Contemporary dataset evaluation | Pending research | Pending research | Pending research | Pending research |
| Comparative hybrid experiments | Pending research | Pending research | Pending research | Pending research |
| Operational monitoring | Pending research | Pending research | Pending research | Pending research |

## Source-specific notes

- **Bitdefender Scamio:** the official page presents a free AI chatbot accepting text, email, social messages, links and QR codes; it states that it analyzes submissions and offers practical tips. It describes sender information, message structure, language patterns, predefined rules and a known-scam/phishing database. These are vendor descriptions, not an independent efficacy evaluation.
- **Google Messages:** the official help page describes on-device machine-learning protection for messages from unknown senders, URL checking that uploads a URL to Google, and optional enhanced processing using Private AI Compute/Gemini. It also documents reporting controls. These behaviors are product-specific and may vary by availability/settings.
- **Apple:** official support documents filtering iMessages from unknown senders, reporting suspected spam/junk, blocking contacts, and general anti-phishing advice. This does not establish an automated banking-SMS detector or model-level explanation.
- **Norton Genie:** because the candidate URL redirected and the resulting page was inaccessible (HTTP 403), no capability is inferred.

## Provisional research contribution

FinGuard AI's provisional contribution is a transparent, reproducible, banking-focused AI cybersecurity prototype with comparative experimental evaluation. This is a bounded scope statement, not a priority or novelty claim. FinGuard AI must not claim to be the first application of its kind. Comparative results and a credible financial-fraud evaluation remain contingent on compatible, rights-cleared data.

## Remaining source verification

Detailed research review, further product documentation, feature scope, geographic/platform limitations, UK Finance/FCA/NCSC guidance and paper-level methodology must be rechecked before final reporting. See [literature_review.md](literature_review.md), [references.md](references.md) and [financial_threat_research.md](financial_threat_research.md). Do not convert an unverified feature into a competitor limitation.

