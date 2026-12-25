# Financial Threat Guidance and Dataset Implications

Initial source review: 24 December 2026. This document maps public UK guidance into candidate indicators and safe recommendations. It does not claim that these indicators are individually diagnostic, and it does not convert guidance into ground-truth labels.

## Verified guidance

### Financial Conduct Authority (FCA)

The FCA's [Protect yourself from scams](https://www.fca.org.uk/consumers/protect-yourself-scams) page, last updated 11 December 2026, advises checking unexpected contact and pressure, too-good-to-be-true offers, secrecy/exclusivity, flattery/emotion and authority claims. It recommends checking firms with the FCA Firm Checker using independently sourced details, not links supplied in messages. The page says the FCA would not ask for bank account PINs or passwords or ask someone to transfer money to it.

### National Cyber Security Centre (NCSC)

The NCSC's [How to spot a scam email, text message or call](https://www.ncsc.gov.uk/collection/phishing-scams/spot-scams) page (published 26 November 2021; reviewed 5 September 2022) describes authority impersonation (including banks), urgency/threats, emotional manipulation, scarcity and exploitation of current events. It advises independently contacting the purported organisation rather than using contact details in the message. Its guidance says a bank should not ask for personal information by email or ask someone to confirm bank-account details by phone.

### Take Five to Stop Fraud

The [Take Five campaign](https://www.takefive-stopfraud.org.uk/) advises people to **Stop, Challenge and Protect** when faced with requests for money or information. Its page says people may reject, refuse or ignore rushed requests, and to contact their bank promptly if they believe they have been scammed. This is guidance for people, not a classifier specification.

## Candidate indicators and recommended response

| Guidance theme | Candidate indicator to test | Safe user-facing recommendation |
|---|---|---|
| Authority / impersonation | Message claims to be from a bank, regulator, government body or trusted organisation | Verify using a contact method independently obtained from the organisation |
| Urgency / pressure / threats | Short deadlines, threatened account closure, fines or demands to act immediately | Pause; do not use the contact details or links in the message |
| Credential or security-code request | Request for PIN, password, one-time code or account details | Do not share the secret; contact the bank through an independently verified channel |
| Payment or money transfer | Request to transfer money, pay a fee, use a payment link or install remote-access software | Stop and verify with the bank; contact it immediately if money or credentials were already sent |
| Unrealistic reward / scarcity | Guaranteed returns, prizes, exceptional discounts or “last chance” language | Treat as a warning sign and check independently |
| Emotional manipulation / secrecy | Fear, excitement, flattery, secrecy or “exclusive” claims | Take time and ask a trusted person or official source independently |

These are candidate features for transparent rule testing only. Their presence does not prove fraud; their absence does not prove safety. False positives, false negatives, contextual language and accessibility need evaluation.

## Dataset feasibility and limits

- UCI ham/spam labels are not financial-fraud or legitimate-banking labels.
- IMC25's `scam_type=banking` category indicates a source-defined smishing subtype; it is not a verified fraud/not-fraud outcome and does not provide a legitimate comparison cohort.
- The 2024 SMS Phishing Dataset remains unacquired because rights to underlying SMS/destination-number data and privacy implications are unclear.
- FinGuard-500 has no records. No synthetic examples or final evaluation splits have been created.
- Therefore, there is currently no compatible labelled dataset for a binary financial-fraud risk evaluation. If suitable data cannot be obtained and reviewed, limit claims to validated SMS classification and financial-risk indicator testing.

## Source limitations

The FCA, NCSC and Take Five pages are public consumer guidance; they do not supply machine-readable labels, model thresholds, representative prevalence estimates or measured detection performance. UK Finance's homepage and the Take Five campaign site were checked; a candidate Take Five page on the UK Finance domain returned HTTP 404. See [references.md](references.md) for access details.

