# Feed audit

2026-12-06T19:29+00:00 · **WARN** · Published, with warnings.

## WARN: workday brought 66 rows, against a usual 248.

- What the feed did: Earlier jobs are kept for a few days, so nothing is lost yet.
- What to do: Check whether workday is blocking the feed or changed its format.

## INFO: 224 jobs are shown from earlier runs (133 job-site listings past the 3-day search window, 49 on unchanged boards not due for a read, 26 missed by this run only, 16 not shown by their source for 2+ days); the oldest was last confirmed 2026-12-02.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - NYU Langone Health: Financial Analyst - Manhattan, Cancer Center (last 2026-12-03)
  - MAYORS OFFICE OF CONTRACT SVCS: Analyst, Procurement Operations (last 2026-12-03)
  - Bank of America: Global Payments Solutions (GPS) Product Risk Execution (Merchant Services) (last 2026-12-04)
  - Braze: Email Deliverability Consultant (last 2026-12-04)
  - J.Crew: Associate Store Planner (last 2026-12-04)

## INFO: 41 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - in-67648187e25839a2 / in-7b62d74ae9ce734a (Braze: Email Deliverability Consultant)
  - li-4498848498 / greenhouse:8393141 (MongoDB: Senior Financial Analyst)
  - oracle:jpmc:210813051 / oracle:jpmc:210800771 (JPMorganChase: Payments- Treasury Services- Deal Pricing Associate)
  - smartrecruiters:744000163550639 / smartrecruiters:744000157561016 (NBCUniversal: Senior Financial Analyst, Production & Operations)
  - smartrecruiters:744000163549988 / smartrecruiters:744000159662349 (NBCUniversal: Senior Financial Analyst)
