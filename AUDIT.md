# Feed audit

2026-11-30T01:37+00:00 · **WARN** · Published, with warnings.

## WARN: Read 1409 of the 8589 company boards due this run.

- What the feed did: Boards not read keep their jobs for a few days.
- What to do: Check direct.adapter_health for failing or late systems.

## WARN: indeed brought 247 rows, against a usual 504.

- What the feed did: Earlier jobs are kept for a few days, so nothing is lost yet.
- What to do: Check whether indeed is blocking the feed or changed its format.

## INFO: 2 linkedin job(s) left the feed without a confirmed closing.

- What the feed did: Left out (too few to suggest a broken reader).
  - DLA Piper: Sr FP&A Analyst
  - Plaid: GTM Strategic Finance

## INFO: 688 jobs are shown from earlier runs (341 on unchanged boards not due for a read, 220 job-site listings past the 3-day search window, 65 not shown by their source for 2+ days, 62 missed by this run only); the oldest was last confirmed 2026-11-26.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - intandem: Operations Lead, Strategic Growth Initiatives (last 2026-11-28)
  - TMS LLC: Grants Data and Analytics Specialist | Remote | In-Person Interview | Local to Indiana (last 2026-11-27)
  - LinkedIn: GTM Strategy & Operations Associate (last 2026-11-28)
  - Fifth Third Bank: Associate Payments Strategist - Financial Institutions Group (last 2026-11-27)
  - elevenlabs: Deal Operations Strategist (last 2026-11-28)

## INFO: 54 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - in-40532b7920502b9d / in-aaf6048bc9e0b5fb (Genpact: Business Development Executive)
  - li-4476052200 / greenhouse:8273992 (DoorDash: Associate, Finance & Strategy - Marketplace)
  - li-4476484227 / greenhouse:8278668 (DoorDash: Associate, Finance & Strategy - DashPass)
  - in-187a05cfd3a96420 / in-5e972c8457e8a80c (Virtual Enterprises International: Development Associate)
  - workday:R-01376070 / workday:R-01376069 (thermofisher: Sr Project & Budget Analyst)
