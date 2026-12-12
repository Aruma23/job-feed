# Feed audit

2026-12-12T14:32+00:00 · **WARN** · Published, with warnings.

## WARN: 1 rows hold two different openings from the same board.

- What the feed did: Left as they are.
- What to do: Identity rules may be merging separate openings; each should be its own row.
  - City of New York: Bureau of Bridges- PAR Analyst (smartrecruiters:3743990017389576;smartrecruiters:3743990017333326)

## INFO: 271 jobs are shown from earlier runs (148 job-site listings past the 3-day search window, 51 not shown by their source for 2+ days, 38 missed by this run only, 34 on unchanged boards not due for a read); the oldest was last confirmed 2026-12-08.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - MongoDB: Senior Financial Analyst (last 2026-12-10)
  - YAI - Seeing Beyond Disability: G&A Financial Analyst (last 2026-12-09)
  - The Cigna Group: Strategy Acceleration Office Value Management Principal (last 2026-12-09)
  - PJT Partners: Analyst - Strategic Advisory (Power, Utilities & Renewables) (last 2026-12-09)
  - Ramp: Solutions Consultant, Stack (last 2026-12-09)

## INFO: 46 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - li-4498848498 / greenhouse:8462996 (MongoDB: Senior Financial Analyst)
  - li-4500033714 / greenhouse:8463001 (MongoDB: Senior Financial Analyst)
  - oracle:jpmc:210813051 / oracle:jpmc:210800771 (JPMorganChase: Payments- Treasury Services- Deal Pricing Associate)
  - smartrecruiters:744000163550639 / smartrecruiters:744000157561016 (NBCUniversal: Senior Financial Analyst, Production & Operations)
  - smartrecruiters:744000163549988 / smartrecruiters:744000159662349 (NBCUniversal: Senior Financial Analyst)
