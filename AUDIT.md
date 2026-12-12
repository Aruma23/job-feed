# Feed audit

2026-12-12T04:31+00:00 · **WARN** · Published, with warnings.

## WARN: Read 3286 of the 8685 company boards due this run.

- What the feed did: Boards not read keep their jobs for a few days.
- What to do: Check direct.adapter_health for failing or late systems.

## INFO: 718 jobs are shown from earlier runs (334 on unchanged boards not due for a read, 154 job-site listings past the 3-day search window, 135 missed by this run only, 95 not shown by their source for 2+ days); the oldest was last confirmed 2026-12-08.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - MongoDB: Senior Financial Analyst (last 2026-12-10)
  - YAI - Seeing Beyond Disability: G&A Financial Analyst (last 2026-12-09)
  - The Cigna Group: Strategy Acceleration Office Value Management Principal (last 2026-12-09)
  - PJT Partners: Analyst - Strategic Advisory (Power, Utilities & Renewables) (last 2026-12-09)
  - Anthropic: Public Sector Partner Program Lead (last 2026-12-09)

## INFO: 51 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - li-4498848498 / greenhouse:8462996 (MongoDB: Senior Financial Analyst)
  - li-4500033714 / greenhouse:8463001 (MongoDB: Senior Financial Analyst)
  - li-4500051031 / greenhouse:8462999 (MongoDB: Senior Financial Analyst)
  - in-f2a0926e690de053 / greenhouse:4660868006 (CoreWeave: Corporate Development Associate)
  - in-161fbcbb3f089715 / greenhouse:6288487004 (K Health: Senior Strategic Insights Analyst)
