# Feed audit

2026-12-26T13:23+00:00 · **WARN** · Published, with warnings.

## WARN: Read 595 of the 1610 company boards due this run.

- What the feed did: Boards not read keep their jobs for a few days.
- What to do: Check direct.adapter_health for failing or late systems.

## WARN: 1 rows hold two different openings from the same board.

- What the feed did: Left as they are.
- What to do: Identity rules may be merging separate openings; each should be its own row.
  - City of New York: Bureau of Bridges-PAR Analyst (smartrecruiters:3743990017362346;smartrecruiters:3743990017624126)

## INFO: 3 linkedin job(s) left the feed without a confirmed closing.

- What the feed did: Left out (too few to suggest a broken reader).
  - Stripe: Finance & Strategy Analyst
  - Anthropic: Finance & Strategy, Datacenters
  - Stripe: Finance and Strategy Partner

## INFO: 369 jobs are shown from earlier runs (167 job-site listings past the 3-day search window, 107 not shown by their source for 2+ days, 63 on unchanged boards not due for a read, 32 missed by this run only); the oldest was last confirmed 2026-12-12.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - Shift Markets: Risk Analyst (last 2026-12-23)
  - Target: Inbound Operations Team Leader (last 2026-12-24)
  - PwC: Cyber Strategy & Resilience - Cyber Strategy & Transformation - Associate (last 2026-12-23)
  - Deloitte: Insurance Claims Business Analyst (last 2026-12-24)
  - Scholastic: Analyst, Financial Planning and Analysis (last 2026-12-24)

## INFO: 44 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - smartrecruiters:3743990017624086 / smartrecruiters:3743990016990546 (City of New York: Senior Data Analyst for the Division of Budget & Program Operations (City HAP Program))
  - smartrecruiters:3743990017603896 / smartrecruiters:3743990017529996 (City of New York: Financial Reporting Analyst)
  - smartrecruiters:3743990017529596 / smartrecruiters:3743990017103596 (City of New York: HR Workforce Operations Representative)
  - smartrecruiters:744000163550639 / smartrecruiters:744000157561016 (NBCUniversal: Senior Financial Analyst, Production & Operations)
  - smartrecruiters:744000163549988 / smartrecruiters:744000159662349 (NBCUniversal: Senior Financial Analyst)
