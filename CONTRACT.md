# Job record contract

Contract version: 9 (Nov 18, 2026: `fit_evidence`; v8 Nov 14, v7 Nov 1). `feed_status.json` → `contract.version` says which version a run wrote. Every component (this
feed, the tracker's finder and gate, the Hub, the Mac runner) reads and writes jobs by these rules. `tests/test_v6.py` fails if a
column in `scrape.py` is missing here or a value falls outside its list.

## Who owns what

| Owner | Fields | Rule |
|---|---|---|
| Feed (this repo, public) | everything in `jobs.csv` | Facts about the posting: where it came from, its history, how fresh and how verified it is. Never anything about the person using it. |
| Tracker (private Sheet) | lead state and decisions: unseen, reviewed, saved, approved, applied, unknown, rejected, closed; skip reasons; packages; approvals | The feed never writes these. A feed refresh may update posting facts on a lead but never a decision, and never re-opens an applied, skipped or closed lead. |
| Mac runner | submission records | Only it records a submission, and only with positive confirmation. An UNKNOWN is never retried automatically. |

## Identity

- `id` is the canonical ID. A job keeps the `id` it was first published under for life; a closed job that comes back keeps it too (`status` = reappeared), so the tracker sees the same lead, with its decision.
- Company-board jobs use the board's own key (`greenhouse:123`, `workday:R12345`, `workable:AB12`, and from v8
  `oracle:<tenant>:<requisition>` for Oracle Recruiting Cloud, e.g. `oracle:jpmc:210807776`). Aggregator jobs use the site's posting key (`in-…`, `li-…`).
- `source_ids` lists every ID merged into the row (the same opening seen on several sites). The tracker must treat a lead whose key is any of these as the same job.
- `req_id` is the employer's requisition number when one is known.
- Two openings with the same title at one company stay two rows unless a requisition ID, the employer's link, or company + title + place says they are one.
- `repost_of`: when an opening closes and the same employer + title + place is posted again under a new ID, the new row names the earlier ID. The tracker carries the earlier lead's decision (skipped, applied) instead of showing it as new.

## Columns

Posting: `id`, `site`, `title`, `company`, `location`, `is_remote`, `date_posted`, `job_url`, `job_url_direct`, `min_amount`,
`max_amount`, `interval`, `description`, `also_on`, `region`, `req_id`, `source_ids`. A `description` over 6,000 characters
(v8, textfit.py) keeps its first 4,000 as they are, then the posting's own later lines that carry requirements, pay or work
arrangements (boilerplate left out); skipped stretches are marked "[...]".

Lifecycle (history.py): `first_seen`, `last_seen`, `status` (new | changed | reappeared | unchanged; new/changed/reappeared only
for 3 days), `changes` (the latest real change in words), `last_change`, `age_days`. A job is closed only when its board was read
completely without it or its own page answers 404/410; closed jobs leave the feed. A re-dated ad with nothing else changed is a
"refreshed" event in history.json, not a change.

Fit and requirements (relevance.py, reqs.py): `fit_score` (0-100), `fit_category`, `fit_why`, `fit_by` (rules | model),
`fit_evidence` (v9: grounded | partial | unsupported | title_only | rules — how much of the posting backs the fit: grounded = 2+
distinct cited duties are in the description (60% of each phrase's content words, rounded up; the title never counts;
rephrasings of one duty count once) and at least half of those cited; partial = one, or under half; unsupported = none, or
none cited; a cached grade is rechecked against the current description each run and can only go down; title_only = no description to read; rules = scored by the duty words the rules found. priority.py holds title_only and
unsupported at C and partial at B),
`skills`, `years_min`, `education`, `seniority`, `pay_low`, `pay_high` (yearly dollars; v8: when the pay fields are empty, the
range the posting states in its text, read strictly: next to pay words, a New York range when several places are listed,
nothing when it is ambiguous; v14: also a second figure without "$", figures without commas, one "k" for both, a single stated salary, and ranges in another currency skipped; Greenhouse jobs with no figure in the text take a single USD range from the job's pay-transparency box).

Target profile (Nov 18, 2026; target.py is the one place it is written): the feed publishes analyst to senior analyst roles
that require at most 4 years. A job whose `seniority` is manager, director+, intern or lead (reqs.py: Manager, Senior Manager,
Supervisor, Team Lead, AVP, VP/SVP/EVP, Director, Head of, Citi grades C13+; Dec 12: any Lead or Founding title except a
Lead Analyst, which stays at the edge and ranks at most B), or whose posting
requires 5 or more years (a figure that is only preferred doesn't count), or which is a student or campus-cohort program
(co-op, new grad, class of, a start year in the title; these count as `intern`), or which requires a language besides
English, or whose title is a markets or deals role (investment banking, trading, equity / credit research, private equity,
M&A, capital markets, underwriting, valuation; a finance-team title such as "FP&A Analyst, Capital Markets" stays), or which
is a contract, temporary or part-time job, is not published, not sent for review and not searched for. Tiers: B needs `fit_score` 65+, A needs 75+ (listing
points never lift a partial fit). `feed_status.json` → `target` says what the run published against the profile (`violations` must be 0) and what
the gate left out (`gate`). Such a job leaving the feed is not a closing: the audit counts it as left out on purpose.

Freshness (freshness.py):
- `freshness`: fresh (≤ 7 days) | active (≤ 30, or a real change in the last 14) | aging (≤ 60) | stale (> 60) | gone (the employer's own board, read completely, no longer lists it).
- `ghost_risk`: low | medium | high. Age alone is at most medium; high needs two signals (120+ days, evergreen wording, reposted 2+ times, re-dated 3+ times without change) or "gone".
- `freshness_why`, `reposts` (count, 180 days), `repost_of`.

Employer trust (trust.py):
- `trust`: verified (the employer's own site links to the board, or the job is on the employer's own domain, or `domains.txt` says good) | consistent (the board's name matches the employer, or the employer's listing applies through it) | unverified (nothing confirms it: the default, never a rejection) | suspicious (applicant-directed scam wording, a lookalike or chat-app apply link, or `domains.txt` says bad).
- `trust_why`.

Priority (priority.py): `priority` (A | B | C | D), `priority_score` (0-100), `priority_why`. It orders work and never decides:
the tracker's gate makes every accept/reject call. D also marks what the gate would likely reject, suspicious jobs and jobs gone
from the employer's board. High ghost risk, 5+ years required (a figure the posting marks preferred doesn't count; `years_min`
still carries the most demanding figure), or a fit under 50 caps it at C. v8 adds three caps at C: an accounting-heavy
`fit_category`, an intermediary or unnamed employer (`employer_type`), and `confirm` = unconfirmed.

Who is behind the listing (employer.py, v8): `employer_type`: direct | staffing | search_firm | marketplace | undisclosed | unknown
(the default: not enough evidence either way). `employer_type_why`: the evidence with its confidence ("high: ...", "medium: ...").
A staffing listing is not a scam (`trust` answers that); this says whether the company hiring is the one posting. Signals: known
firm names, the name itself ("... Staffing", "... Executive Search"), recruitment phrasing in the posting ("our client is
seeking"), and MASS+ copies of one ad.

Source confirmation (freshness.py, v8): `confirm`: current (its source showed it this run) | not_due (its company board was skipped
this run because its fingerprint hadn't changed) | window (a job-site listing older than the sites' 3-day search window, which
no search can show again) | recent (missed by this run only) | unconfirmed (not shown by its source for 2+ days). `last_seen` is
the date of that last confirmation.

Employer intelligence (intel.py, v7): `employer_signal` (what this employer's fitting postings show together: openings, posted in
the last 14 days vs the 14 before, teams with 2+ openings, roles hired more than once, pay or title changes; empty when nothing
meets a threshold) and `related_ids` (up to 5 other fitting openings at the same employer, best tier first). employers.json has
the full list.

Self-audit (audit.py, v7): every run is checked before publishing (AUDIT.md, `feed_status.json` → `audit`: level ok | warn | block,
`complete`, items with what happened, what the feed did, what to do). A run that lost many jobs with no confirmed closing restores
them from the last published feed and is marked `complete: false` and `partial: true`; the tracker must not close leads on it.

Search credit (scheduler.py, v8; `search_stats.json`, not part of the jobs.csv contract): a qualified job new to the feed gives each
of the k searches that returned it 1/k of a discovery (`qnew`), `excl` counts the ones only that search found, and jobs waiting
for the model's review are settled from the published verdict on the next run (`feed_status.json` → `scheduler.settled`).
Mined trial phrases carry `mined` (why they were proposed). `direct.cap` reports what the company-board cap trimmed.

## Invariants (tested)

1. The same opening from several sources is one row with one `id`.
2. Re-running the feed never creates a duplicate row or a new `id` for a known job, and never touches tracker decisions.
3. A closed job can't come back as a new opportunity: the same ID returns as "reappeared"; a new ID for the same opening carries `repost_of`.
4. A failed, partial or suspiciously small board read closes nothing (the last good snapshot is kept); an empty read of a board
   that listed jobs lately is suspicious whatever its size, until it repeats. A job still on its board that stops matching is
   dropped as reclassified, never recorded as closed.
5. Unknown employers and sites are "unverified", not rejected; only scam signals or a confirmed-bad domain make a job "suspicious".
6. Jobs never vanish silently: anything that leaves the feed is closed, aged out, merged, held for review, reclassified or
   trimmed; otherwise the audit restores it and marks the run incomplete.

7. Lack of review capacity never drops a job: a held job stays queued (boards.json `held`) until it is reviewed or shown gone
   (its board read in full without it, its own page gone, or its board removed from the list).

Review state (v8.1, not part of the jobs.csv contract): `classify_cache.json` `usage` (requests and tokens for the current
Pacific day, the daily ceiling, whether a daily limit was hit, 14 days of history) and `audit` (the false-negative sample by
day); `feed_status.json` `classifier` adds `usage`, `reused`, `held_waiting`, `held_oldest_days` and `false_negatives`
(sampled, reviewed, fits, 7-day totals, and `flag` when more than 1 in 8 sampled rejects were fits); `direct.held` counts what
the saved queue carried, closed or dropped, and `direct.held_oldest_days` the longest wait.

## Still to do in the tracker (engine)

Key leads by `id` for all thirteen board systems (v8 adds `oracle:`) and match on `source_ids`; carry decisions across `repost_of`; read `freshness`,
`trust`, `priority` into Leads; keep "suspicious" and "gone" jobs out of auto-queue; show `feed_status.json` → `direct.adapter_health`
and `coverage` in the Hub.
