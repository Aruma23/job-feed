# Feed audit

2026-12-05T19:28+00:00 · **WARN** · Published, with warnings.

## WARN: workday brought 117 rows, against a usual 252.

- What the feed did: Earlier jobs are kept for a few days, so nothing is lost yet.
- What to do: Check whether workday is blocking the feed or changed its format.

## INFO: 273 jobs are shown from earlier runs (127 job-site listings past the 3-day search window, 76 not shown by their source for 2+ days, 43 on unchanged boards not due for a read, 27 missed by this run only); the oldest was last confirmed 2026-12-01.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - Assured: Strategy & Operations, Data (last 2026-12-02)
  - embecta: Financial Analyst-Corporate Functions FP&A (last 2026-12-02)
  - Morgan Stanley: U.S. Banks Financial Planning & Analysis - Associate (last 2026-12-02)
  - Anthropic: Treasury, FX Risk Management (last 2026-12-02)
  - Guidehouse: Healthcare Strategy & Transformation Consultant (last 2026-12-02)

## INFO: 44 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - li-4488465102 / li-4497857599 (Blossom: Founding Strategic Finance Lead)
  - in-9a1a8238bd25e387 / greenhouse:5497274008 (Anthropic: Partnership Strategy & Operations, Reseller Partnerships)
  - li-4489903822 / greenhouse:8372135 (MongoDB: Pricing & Monetization Associate)
  - in-67648187e25839a2 / in-7b62d74ae9ce734a (Braze: Email Deliverability Consultant)
  - oracle:jpmc:210813051 / oracle:jpmc:210800771 (JPMorganChase: Payments- Treasury Services- Deal Pricing Associate)
