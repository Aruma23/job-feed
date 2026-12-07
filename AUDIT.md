# Feed audit

2026-12-07T01:28+00:00 · **WARN** · Published, with warnings.

## WARN: workday brought 67 rows, against a usual 247.

- What the feed did: Earlier jobs are kept for a few days, so nothing is lost yet.
- What to do: Check whether workday is blocking the feed or changed its format.

## INFO: 648 jobs are shown from earlier runs (357 on unchanged boards not due for a read, 185 job-site listings past the 3-day search window, 69 missed by this run only, 37 not shown by their source for 2+ days); the oldest was last confirmed 2026-12-03.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - Horizon Blue Cross Blue Shield of New Jersey: Business System Analyst III (last 2026-12-05)
  - Corpay: Business Development Associate (last 2026-12-04)
  - DEPT OF CITYWIDE ADMIN SVCS: Special Advisor, Business Operations (last 2026-12-05)
  - Vaco LLC: Treasurer (last 2026-12-05)
  - NYC HOUSING AUTHORITY: EMSD Fleet Liaison (last 2026-12-05)

## INFO: 42 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - in-67648187e25839a2 / in-7b62d74ae9ce734a (Braze: Email Deliverability Consultant)
  - li-4498848498 / greenhouse:8393141 (MongoDB: Senior Financial Analyst)
  - in-4dcd9dd8b85e9081 / greenhouse:8442145 (Red Ventures: Solutions Analyst | The Points Guy)
  - smartrecruiters:744000163550639 / smartrecruiters:744000157561016 (NBCUniversal: Senior Financial Analyst, Production & Operations)
  - smartrecruiters:744000163549988 / smartrecruiters:744000159662349 (NBCUniversal: Senior Financial Analyst)
