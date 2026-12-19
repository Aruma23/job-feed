"""Test track input (Dec 10 2026): the application questions of the Greenhouse jobs in jobs.csv, saved to questions.json.

The apply bot's closed-question rules (the tracker's resolve82.js) are tested on real forms only as fast as the Mac practices,
about 0-3 new forms a day on Greenhouse. Greenhouse publishes each job's questions (?questions=true on the public Job Board
API), so the same rules can be run on every open job the feed lists, offline, with nothing filled in or sent. This file only
collects the public question sheets; the answers live in the tracker and never come here.

    python -I questions.py            (reads jobs.csv and boards.json, writes questions.json; stdlib + ats.py only)
"""
import csv
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I leaves the script's folder off the path
import ats  # noqa: E402

MAX_JOBS = 450            # Greenhouse rows in jobs.csv, best fit first (393 on Dec 10); 8 requests a second: about a minute
DESC_CAP = 400            # a question's description sometimes carries the real question; the rest is boilerplate
API = "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs/{jid}?questions=true"


def _fit(row):
    try:
        return float(row.get("fit_score") or 0)
    except ValueError:
        return 0.0


def board_names(db):
    """company name (lower case) -> Greenhouse slug, for job links on an employer's own page (?gh_jid=) that name no board."""
    out = {}
    for key, info in (db.get("boards") or {}).items():
        if key.startswith("greenhouse:") and (info or {}).get("company"):
            out.setdefault(str(info["company"]).strip().lower(), key.split(":", 1)[1])
    return out


def slug_for(row, names):
    for link in (row.get("job_url"), row.get("job_url_direct")):
        b = ats.board_of(link or "")
        if b.startswith("greenhouse:"):
            return b.split(":", 1)[1]
    return names.get(str(row.get("company") or "").strip().lower(), "")


def _field(f):
    return {"name": f.get("name", ""), "type": f.get("type", ""),
            "values": [str(v.get("label", "")) for v in (f.get("values") or []) if isinstance(v, dict)]}


def _question(q):
    return {"label": str(q.get("label") or ""), "required": bool(q.get("required")),
            "description": str(q.get("description") or "")[:DESC_CAP], "fields": [_field(f) for f in (q.get("fields") or [])]}


def sheet(data):
    """The parts of a Greenhouse job that are questions, trimmed to what a form shows."""
    demo = data.get("demographic_questions") or {}
    return {"questions": [_question(q) for q in data.get("questions") or []],
            "location_questions": [_question(q) for q in data.get("location_questions") or []],
            "compliance": [{"type": c.get("type", ""), "questions": [_question(q) for q in c.get("questions") or []]}
                           for c in data.get("compliance") or []],
            "demographic": [{"label": str(q.get("label") or ""), "required": bool(q.get("required")),
                             "type": q.get("type", ""), "values": [str(a.get("label", "")) for a in q.get("answer_options") or []]}
                            for q in (demo.get("questions") or [])],
            "data_compliance": [{"type": d.get("type", ""), "requires_consent": bool(d.get("requires_consent"))}
                                for d in data.get("data_compliance") or []]}


def collect(rows, db, get=ats.http, limit=MAX_JOBS):
    names = board_names(db)
    picks = sorted((r for r in rows if str(r.get("id", "")).startswith("greenhouse:")), key=lambda r: -_fit(r))[:limit]
    jobs, stats = {}, {"picked": len(picks), "saved": 0, "no_board": 0, "gone": 0, "failed": 0}
    for r in picks:
        jid, slug = r["id"].split(":", 1)[1], slug_for(r, names)
        if not slug:
            stats["no_board"] += 1
            continue
        try:
            data = ats.gh_get(slug, f"/jobs/{jid}?questions=true", get)    # v14: EU-hosted boards too
        except ats.HttpError as e:
            stats["gone" if e.code in (404, 410) else "failed"] += 1
            continue
        except Exception:
            stats["failed"] += 1
            continue
        jobs[r["id"]] = dict(company=r.get("company", ""), title=r.get("title", ""), fit=r.get("fit_score", ""), board=slug,
                             url=data.get("absolute_url") or r.get("job_url", ""), **sheet(data or {}))
        stats["saved"] += 1
    return jobs, stats


def main():
    csv.field_size_limit(10 ** 8)
    with open("jobs.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    try:
        with open("boards.json", encoding="utf-8") as f:
            db = json.load(f)
    except (OSError, ValueError):
        db = {}
    jobs, stats = collect(rows, db)
    out = {"fetched": datetime.now(timezone.utc).isoformat(timespec="seconds"), "stats": stats, "jobs": jobs}
    with open("questions.json", "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), sort_keys=True)
    print(json.dumps(stats))
    return 0 if stats["saved"] else 1


if __name__ == "__main__":
    sys.exit(main())
