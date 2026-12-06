# Feed audit

2026-12-06T01:12+00:00 · **WARN** · Published, with warnings.

## WARN: workday brought 83 rows, against a usual 252.

- What the feed did: Earlier jobs are kept for a few days, so nothing is lost yet.
- What to do: Check whether workday is blocking the feed or changed its format.

## INFO: 639 jobs are shown from earlier runs (373 on unchanged boards not due for a read, 135 job-site listings past the 3-day search window, 88 missed by this run only, 43 not shown by their source for 2+ days); the oldest was last confirmed 2026-12-01.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - NYU Langone Health: Financial Analyst - Manhattan, Cancer Center (last 2026-12-03)
  - MAYORS OFFICE OF CONTRACT SVCS: Analyst, Procurement Operations (last 2026-12-03)
  - Bank of America: Global Payments Solutions (GPS) Product Risk Execution (Merchant Services) (last 2026-12-04)
  - Braze: Email Deliverability Consultant (last 2026-12-04)
  - JPMorganChase: Administrative Assistant (last 2026-12-04)

## INFO: 44 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - in-9a1a8238bd25e387 / greenhouse:5497274008 (Anthropic: Partnership Strategy & Operations, Reseller Partnerships)
  - li-4489903822 / greenhouse:8372135 (MongoDB: Pricing & Monetization Associate)
  - in-67648187e25839a2 / in-7b62d74ae9ce734a (Braze: Email Deliverability Consultant)
  - in-4dcd9dd8b85e9081 / greenhouse:8442145 (Red Ventures: Solutions Analyst | The Points Guy)
  - li-4498848498 / greenhouse:8393141 (MongoDB: Senior Financial Analyst)
