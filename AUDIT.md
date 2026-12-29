# Feed audit

2026-12-29T22:20+00:00 · **WARN** · Published, with warnings.

## WARN: 1 rows hold two different openings from the same board.

- What the feed did: Left as they are.
- What to do: Identity rules may be merging separate openings; each should be its own row.
  - City of New York: Bureau of Bridges-PAR Analyst (smartrecruiters:3743990017362346;smartrecruiters:3743990017624126)

## INFO: 1 linkedin job(s) left the feed without a confirmed closing.

- What the feed did: Left out (too few to suggest a broken reader).
  - Broadridge: Lead Financial Analyst - FP&A

## INFO: 323 jobs are shown from earlier runs (172 job-site listings past the 3-day search window, 68 not shown by their source for 2+ days, 43 on unchanged boards not due for a read, 40 missed by this run only); the oldest was last confirmed 2026-12-15.

- What the feed did: Kept for up to 4 days after they were last seen; the confirm column says which, and 2+ days unconfirmed holds a job at C.
  - Zoetis: Senior Analyst, Corporate Financial Analysis (last 2026-12-26)
  - Broadridge: Financial Analyst (Hybrid - NYC, Newark, NJ, Edgewood, NY) (last 2026-12-26)
  - Pernod Ricard North America: Senior Finance Analyst, Strategic Planning (last 2026-12-26)
  - Cardinal Health: Advisor, Financial Planning & Analysis (last 2026-12-22)
  - Pernod Ricard North America: Senior Finance Analyst, RGM Field (last 2026-12-26)

## INFO: 47 sets of rows share employer, title, place and description.

- What the feed did: Kept apart: employers sometimes post several seats with one description.
- What to do: If the tracker shows these twice, tell Claude so identity can merge them.
  - in-ebec4c8a6ed57234 / greenhouse:4935623101 (NiCE: People Analytics Analyst)
  - in-6557f0a28891313b / in-23c47f0daa6e052c (JPMorganChase: Technology Support Specialist)
  - smartrecruiters:3743990017644216 / smartrecruiters:3743990017603896 (City of New York: Financial Reporting Analyst)
  - smartrecruiters:3743990017529596 / smartrecruiters:3743990017103596 (City of New York: HR Workforce Operations Representative)
  - smartrecruiters:3743990017362346 / smartrecruiters:3743990017624126 (City of New York: Bureau of Bridges-PAR Analyst)
