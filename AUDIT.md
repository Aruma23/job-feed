# Feed audit

2026-12-29T01:32+00:00 · **WARN** · Published, with warnings.

## WARN: 1 rows hold two different openings from the same board.

- What the feed did: Left as they are.
- What to do: Identity rules may be merging separate openings; each should be its own row.
  - City of New York: Bureau of Bridges-PAR Analyst (smartrecruiters:3743990017362346;smartrecruiters:3743990017624126)

## INFO: 733 jobs are shown from earlier runs (352 on unchanged boards not due for a read, 174 job-site listings past the 3-day search window, 128 missed by this run only, 79 not shown by their source for 2+ days); the oldest was last confirmed 2026-12-15.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - Zoetis: Senior Analyst, Corporate Financial Analysis (last 2026-12-26)
  - Broadridge: Financial Analyst (Hybrid - NYC, Newark, NJ, Edgewood, NY) (last 2026-12-26)
  - Pernod Ricard North America: Senior Finance Analyst, Strategic Planning (last 2026-12-26)
  - globalfoundries: Sr. Financial Analyst (last 2026-12-26)
  - BlackRock: Associate, Corporate Strategy & Planning (last 2026-12-24)

## INFO: 42 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - in-ebec4c8a6ed57234 / greenhouse:4935623101 (NiCE: People Analytics Analyst)
  - smartrecruiters:3743990017529596 / smartrecruiters:3743990017103596 (City of New York: HR Workforce Operations Representative)
  - smartrecruiters:744000163550639 / smartrecruiters:744000157561016 (NBCUniversal: Senior Financial Analyst, Production & Operations)
  - smartrecruiters:744000163549988 / smartrecruiters:744000159662349 (NBCUniversal: Senior Financial Analyst)
  - smartrecruiters:744000160304459 / smartrecruiters:744000158057539 (NBCUniversal: Senior Financial Analyst – NBC Sports)
