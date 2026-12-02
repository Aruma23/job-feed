# Feed audit

2026-12-02T09:23+00:00 · **WARN** · Published, with warnings.

## WARN: Read 1004 of the 10039 company boards due this run.

- What the feed did: Boards not read keep their jobs for a few days.
- What to do: Check direct.adapter_health for failing or late systems.

## WARN: 5 job ids now belong to a different employer than last run.

- What the feed did: Kept the new value.
- What to do: An id must stay with one opening; check the source.
  - workday:JR-94089: now Live Nation
  - workday:JR-91709: now Live Nation
  - workday:JR-93751: now Live Nation
  - workday:JR-94316: now Live Nation
  - workday:JR-94298: now Live Nation

## INFO: 1 linkedin job(s) left the feed without a confirmed closing.

- What the feed did: Left out (too few to suggest a broken reader).
  - Plaid: GTM Strategic Finance

## INFO: 638 jobs are shown from earlier runs (224 not shown by their source for 2+ days, 157 job-site listings past the 3-day search window, 130 on unchanged boards not due for a read, 127 missed by this run only); the oldest was last confirmed 2026-11-28.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - Children's Specialized ABA: Financial Analyst (last 2026-11-29)
  - Robert Half: Strategy Analyst (last 2026-11-29)
  - Oerlikon: Lead Manufacturing Engineer (last 2026-11-30)
  - Plaid: Strategic Finance Lead, Product & Engineering (last 2026-11-30)
  - HOOD CULTURE SOCIETY LLC: Business Development & Marketing Specialist (last 2026-11-30)

## INFO: 55 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - li-4476052200 / greenhouse:8273992 (DoorDash: Associate, Finance & Strategy - Marketplace)
  - li-4476484227 / greenhouse:8278668 (DoorDash: Associate, Finance & Strategy - DashPass)
  - smartrecruiters:744000163550639 / smartrecruiters:744000157561016 (NBCUniversal: Senior Financial Analyst, Production & Operations)
  - smartrecruiters:744000163549988 / smartrecruiters:744000159662349 / smartrecruiters:744000152538369 (NBCUniversal: Senior Financial Analyst)
  - workday:R-01376070 / workday:R-01376069 (thermofisher: Sr Project & Budget Analyst)
