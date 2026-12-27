# Feed audit

2026-12-27T19:27+00:00 · **WARN** · Published, with warnings.

## WARN: 1 rows hold two different openings from the same board.

- What the feed did: Left as they are.
- What to do: Identity rules may be merging separate openings; each should be its own row.
  - City of New York: Bureau of Bridges-PAR Analyst (smartrecruiters:3743990017362346;smartrecruiters:3743990017624126)

## INFO: 324 jobs are shown from earlier runs (160 job-site listings past the 3-day search window, 71 not shown by their source for 2+ days, 53 on unchanged boards not due for a read, 40 missed by this run only); the oldest was last confirmed 2026-12-13.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - BlackRock: Associate, Corporate Strategy & Planning (last 2026-12-24)
  - Datavant: Workforce Management Real Time Analyst (last 2026-12-24)
  - Cardinal Health: Advisor, Financial Planning & Analysis (last 2026-12-22)
  - Brown & Brown Insurance: Finance Business Partner (last 2026-12-25)
  - humana: Senior Financial Planning & Analysis Professional (last 2026-12-24)

## INFO: 44 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - smartrecruiters:3743990017624086 / smartrecruiters:3743990016990546 (City of New York: Senior Data Analyst for the Division of Budget & Program Operations (City HAP Program))
  - smartrecruiters:3743990017603896 / smartrecruiters:3743990017529996 (City of New York: Financial Reporting Analyst)
  - smartrecruiters:3743990017529596 / smartrecruiters:3743990017103596 (City of New York: HR Workforce Operations Representative)
  - smartrecruiters:744000163550639 / smartrecruiters:744000157561016 (NBCUniversal: Senior Financial Analyst, Production & Operations)
  - smartrecruiters:744000163549988 / smartrecruiters:744000159662349 (NBCUniversal: Senior Financial Analyst)
