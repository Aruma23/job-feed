# Feed audit

2026-12-11T00:34+00:00 · **WARN** · Published, with warnings.

## WARN: Read 3648 of the 8070 company boards due this run.

- What the feed did: Boards not read keep their jobs for a few days.
- What to do: Check direct.adapter_health for failing or late systems.

## INFO: 549 jobs are shown from earlier runs (218 on unchanged boards not due for a read, 138 job-site listings past the 3-day search window, 101 missed by this run only, 92 not shown by their source for 2+ days); the oldest was last confirmed 2026-12-07.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - Rowan: Integrated Marketing Analyst (last 2026-12-09)
  - NYS Unified Court System: Court Analyst (Human Resources), 37608 (last 2026-12-09)
  - Amazon.com Services LLC: Sr. Financial Analyst, Amazon Ads, Amazon Ads (last 2026-12-08)
  - SIXT: Rental Sales Agent (Battery Park) (last 2026-12-08)
  - Bank of America: Treasury Sales Associate I - Financial Institutions & Governments (FIG) Private Capital & Investment Management (last 2026-12-09)

## INFO: 51 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - li-4498848498 / greenhouse:8462996 / greenhouse:8237572 (MongoDB: Senior Financial Analyst)
  - li-4500033714 / greenhouse:8463001 / greenhouse:8417337 (MongoDB: Senior Financial Analyst)
  - li-4500051031 / greenhouse:8462999 / greenhouse:8393141 (MongoDB: Senior Financial Analyst)
  - in-f778ba17b15523fc / greenhouse:8462952 / greenhouse:8328622 (MongoDB: Financial Analyst, P&T)
  - in-f2a0926e690de053 / greenhouse:4660868006 (CoreWeave: Corporate Development Associate)
