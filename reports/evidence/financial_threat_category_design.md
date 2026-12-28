# Financial Threat Category Design

Phase 7.3 maps existing matched indicator IDs to eight explainable categories:

1. Bank impersonation indicators.
2. Account restriction or suspension threats.
3. Payment and money-transfer scam indicators.
4. Credential theft or OTP solicitation indicators.
5. Suspicious transaction alert indicators.
6. Financial phishing or deceptive verification indicators.
7. Refund or compensation scam indicators.
8. Other financial social-engineering indicators.

## Method

The category component:

- consumes existing matched indicator evidence;
- maps multiple supported indicator IDs to each category;
- prevents duplicate indicator/category output;
- orders categories by stable category ID;
- suppresses categories for low-risk or insufficient-evidence analysis;
- suppresses credential and transaction categories when legitimate warning/transaction indicators are present;
- returns a no-observed-category object when no supported category applies.

The component is presentation-only and does not change risk scores, thresholds, spam output, uncertainty or recommendations.
