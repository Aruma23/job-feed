# Feed audit

2026-12-31T14:25+00:00 · **WARN** · Published, with warnings.

## WARN: Read 690 of the 1674 company boards due this run.

- What the feed did: Boards not read keep their jobs for a few days.
- What to do: Check direct.adapter_health for failing or late systems.

## WARN: 1 rows hold two different openings from the same board.

- What the feed did: Left as they are.
- What to do: Identity rules may be merging separate openings; each should be its own row.
  - City of New York: Bureau of Bridges-PAR Analyst (smartrecruiters:3743990017362346;smartrecruiters:3743990017624126)

## INFO: 287 jobs are shown from earlier runs (92 not shown by their source for 2+ days, 84 job-site listings past the 3-day search window, 57 missed by this run only, 54 on unchanged boards not due for a read); the oldest was last confirmed 2026-12-16.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - NYU Langone Health: Financial Project Analyst- RED+F OPEX (last 2026-12-29)
  - So Jobs: Senior Financial Analyst (last 2026-12-28)
  - The Greene Group: Senior Financial Analyst ($110-120K+BONUS) (last 2026-12-29)
  - Parabit Systems: Bookkeeper (last 2026-12-29)
  - Hilco Global: Senior Associate, Integrated Delivery (last 2026-12-28)

## INFO: 46 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - in-6557f0a28891313b / in-23c47f0daa6e052c (JPMorganChase: Technology Support Specialist)
  - smartrecruiters:3743990017661926 / smartrecruiters:3743990017624086 (City of New York: Senior Data Analyst for the Division of Budget & Program Operations (City HAP Program))
  - smartrecruiters:3743990017644216 / smartrecruiters:3743990017603896 (City of New York: Financial Reporting Analyst)
  - smartrecruiters:3743990017529596 / smartrecruiters:3743990017103596 (City of New York: HR Workforce Operations Representative)
  - smartrecruiters:744000163550639 / smartrecruiters:744000157561016 (NBCUniversal: Senior Financial Analyst, Production & Operations)
