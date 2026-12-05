# Feed audit

2026-12-05T04:42+00:00 · **WARN** · Published, with warnings.

## WARN: Read 2860 of the 8443 company boards due this run.

- What the feed did: Boards not read keep their jobs for a few days.
- What to do: Check direct.adapter_health for failing or late systems.

## WARN: workday brought 117 rows, against a usual 256.

- What the feed did: Earlier jobs are kept for a few days, so nothing is lost yet.
- What to do: Check whether workday is blocking the feed or changed its format.

## INFO: 538 jobs are shown from earlier runs (199 on unchanged boards not due for a read, 129 job-site listings past the 3-day search window, 121 not shown by their source for 2+ days, 89 missed by this run only); the oldest was last confirmed 2026-12-01.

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
  - in-d2b665373940727f / greenhouse:8367599 (Taskrabbit: Customer Operations Program Lead)
  - in-9a1a8238bd25e387 / greenhouse:5497274008 (Anthropic: Partnership Strategy & Operations, Reseller Partnerships)
  - li-4489903822 / greenhouse:8372135 (MongoDB: Pricing & Monetization Associate)
  - smartrecruiters:744000163550639 / smartrecruiters:744000157561016 (NBCUniversal: Senior Financial Analyst, Production & Operations)
