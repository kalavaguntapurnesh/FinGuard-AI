# Phase 7.2 Risk Configuration Refinement Report

## Baseline retained

- Policy version: `phase4-refined-risk-v1`
- Medium threshold: 25
- High threshold: 55
- Maximum heuristic index: 100
- Historical spam support: 10 points, requiring at least 20 financial text points
- URL structural evidence remains bounded and separate

## Candidate

- Policy version: `phase7_2-refined-risk-v1`
- Candidate catalogue: `financial-indicators-phase7_2-candidate-v1`
- Medium threshold: unchanged at 25
- High threshold: unchanged at 55
- Maximum heuristic index: unchanged at 100
- Historical spam threshold and spam model: unchanged

## Catalogue changes

The candidate catalogue:

- improves imperative credential-request coverage;
- adds account-verification, card-transaction-link and bill-action-link indicators;
- extends SMS approval and reply coverage;
- expands advance-fee/payment and courier/estate-fee detection;
- raises financial-data, authority and family-pressure evidence in the candidate only;
- retains all original catalogue rules and recommendation texts.

## Scoring changes

The candidate engine adds configuration-driven combination evidence:

- account restriction plus urgency or reply;
- payee plus account/reply evidence;
- institution plus urgency or payment;
- verification plus urgency;
- support plus contact;
- payment plus urgency;
- advance-fee/ invoice combinations;
- transaction-link, bill-link and QR plus account combinations;
- secrecy, authority and family-pressure combinations;
- money-movement plus advance-fee evidence.

Combinations are bounded and the total index remains 0–100. URL presence alone and HTTPS alone add no proof of fraud.

## Context handling

The candidate abstains only for narrowly defined context-poor combinations:

- account-context alone;
- institution claim plus a URL, with no actionable configured evidence.

Legitimate OTP and transaction notifications retain defensive low-risk handling. Ordinary payment ambiguity remains low or context-poor rather than automatically high.
