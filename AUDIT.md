# Feed audit

2026-12-14T16:37+00:00 · **WARN** · Published, with warnings.

## WARN: 1 job ids now belong to a different employer than last run.

- What the feed did: Kept the new value.
- What to do: An id must stay with one opening; check the source.
  - in-75b2c96b6af443df: now Agency DEPT OF HEALTH/MENTAL HYGIENE

## INFO: 318 jobs are shown from earlier runs (208 job-site listings past the 3-day search window, 48 not shown by their source for 2+ days, 46 missed by this run only, 16 on unchanged boards not due for a read); the oldest was last confirmed 2026-12-09.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - New York Institute of Finance: Claims Processing Associate - No Exp. (last 2026-12-11)
  - Ares Management: Senior Associate, Global Real Estate Strategy (Office of the COO) (last 2026-12-11)
  - Avis Budget Group: Financial Analyst (last 2026-12-10)
  - J.Crew: Analyst - Store Operations (last 2026-12-11)
  - Avis Budget Group: Revenue Management Analyst (last 2026-12-10)

## INFO: 48 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - li-4498848498 / greenhouse:8462996 (MongoDB: Senior Financial Analyst)
  - li-4500033714 / greenhouse:8463001 (MongoDB: Senior Financial Analyst)
  - li-4474864698 / greenhouse:8265444 (DoorDash: Senior Associate, Finance & Strategy - Deal Desk)
  - in-d9eed250557e0215 / greenhouse:8983321002 (Brex: Commissions Analyst)
  - oracle:jpmc:210813051 / oracle:jpmc:210800771 (JPMorganChase: Payments- Treasury Services- Deal Pricing Associate)
