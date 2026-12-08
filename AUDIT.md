# Feed audit

2026-12-08T00:45+00:00 · **WARN** · Published, with warnings.

## WARN: Read 2748 of the 7828 company boards due this run.

- What the feed did: Boards not read keep their jobs for a few days.
- What to do: Check direct.adapter_health for failing or late systems.

## INFO: 819 jobs are shown from earlier runs (470 on unchanged boards not due for a read, 225 job-site listings past the 3-day search window, 80 missed by this run only, 44 not shown by their source for 2+ days); the oldest was last confirmed 2026-12-04.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - PwC: Finance Transformation - Finance Operations Consulting - Senior Associate (last 2026-12-05)
  - Haystack: Senior Human Resources Business Partner (last 2026-12-06)
  - Läderach: HR Business Partner - East Coast (last 2026-12-06)
  - OpenAI: HR Business Partner, GTM (last 2026-12-06)
  - intandem: Operations Lead, Strategic Growth Initiatives (last 2026-12-06)

## INFO: 43 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - in-67648187e25839a2 / in-7b62d74ae9ce734a (Braze: Email Deliverability Consultant)
  - li-4498848498 / greenhouse:8393141 (MongoDB: Senior Financial Analyst)
  - smartrecruiters:744000163550639 / smartrecruiters:744000157561016 (NBCUniversal: Senior Financial Analyst, Production & Operations)
  - smartrecruiters:744000163549988 / smartrecruiters:744000159662349 (NBCUniversal: Senior Financial Analyst)
  - smartrecruiters:3743990016990489 / smartrecruiters:3743990016930266 (City of New York: Senior Operations Advisor)
