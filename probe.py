"""Live checks run on GitHub Actions (the sandbox where the feed is written can't reach these sites).
python probe.py cc|ats|all — prints what Common Crawl's index files and each new application system actually return."""
import json
import sys
import time

import ats
import ccindex

PREFIXES = {"workable": "com,workable,apply)/", "breezy": "hr,breezy,", "recruitee": "com,recruitee,", "teamtailor": "com,teamtailor,",
            "pinpoint": "com,pinpointhq,", "rippling": "com,rippling,ats)/", "personio": "de,personio,jobs,",
            "greenhouse": "io,greenhouse,boards)/", "greenhouse2": "io,greenhouse,job-boards)/", "smartrecruiters": "com,smartrecruiters,jobs)/", "lever": "co,lever,jobs)/", "ashby": "com,ashbyhq,jobs)/", "workday": "com,myworkdayjobs,"}
ENDPOINTS = {"workable": ["https://apply.workable.com/api/v1/widget/accounts/{t}?details=true"],
             "breezy": ["https://{t}.breezy.hr/json"],
             "recruitee": ["https://{t}.recruitee.com/api/offers/"],
             "teamtailor": ["https://{t}.teamtailor.com/jobs.json", "https://{t}.teamtailor.com/jobs.rss"],
             "pinpoint": ["https://{t}.pinpointhq.com/postings.json"],
             "rippling": ["https://api.rippling.com/platform/api/ats/v1/board/{t}/jobs", "https://ats.rippling.com/api/v2/board/{t}/jobs"],
             "personio": ["https://{t}.jobs.personio.de/search.json", "https://{t}.jobs.personio.de/xml"]}


def shape(x, depth=0):
    if isinstance(x, dict):
        return {k: shape(v, depth + 1) for k, v in list(x.items())[:40]} if depth < 3 else "{...}"
    if isinstance(x, list):
        return [shape(x[0], depth + 1), f"... {len(x)} items"] if x else []
    if isinstance(x, str):
        return x[:80]
    return x


def cc():
    t0 = time.time()
    cr = ccindex.crawls()
    print("crawls", len(cr), cr[:4])
    crawl = cr[0]
    url = ccindex.BASE.format(crawl=crawl) + "cluster.idx"
    total = ccindex.size_of(url)
    print("cluster.idx bytes", total)
    tokens = {}
    for kind, prefix in PREFIXES.items():
        t1 = time.time()
        lines, nxt = ccindex.find_blocks(crawl, prefix, max_lines=4000, size=total)
        keys = [l["key"] for l in lines]
        toks = sorted({ats.board_of(ccindex.surt_to_url(k)) for k in keys} - {""})
        need = sum(1 for a, b in zip(lines, lines[1:]) if ats.board_of(ccindex.surt_to_url(a["key"])) != ats.board_of(ccindex.surt_to_url(b["key"])))
        print(f"{kind}: {len(lines)} blocks, more={nxt is not None}, tokens from keys={len(toks)}, blocks to read={need}, {time.time() - t1:.1f}s",
              (keys[:1] + keys[-1:]) if keys else "")
        if lines:
            recs = ccindex.read_block(crawl, lines[min(1, len(lines) - 1)])
            btoks = sorted({ats.board_of(u) for _, u in recs} - {""})
            print(f"   one block: {len(recs)} records, {len(btoks)} boards, e.g. {btoks[:6]} {recs[0][1][:90] if recs else ''}")
            allt = set(btoks)
            for b in lines[:40]:                       # every block of the prefix: how many boards in all
                allt |= {ats.board_of(u) for _, u in ccindex.read_block(crawl, b)} - {""}
            print(f"   all {min(40, len(lines))} blocks: {len(allt)} boards")
            tokens[kind] = sorted(allt)[:60]
    print("cc total", round(time.time() - t0, 1), "s; requests", json.dumps(ats.STATS))
    json.dump(tokens, open("probe_tokens.json", "w"))
    return tokens


def ats_check(tokens):
    """Each new system through its real adapter: the normalized first job of the first boards that have jobs."""
    for kind in ("workable", "breezy", "recruitee", "teamtailor", "pinpoint", "rippling", "personio"):
        shown = tried = 0
        for b in tokens.get(kind, []):
            if shown >= 2 or tried >= 25:
                break
            tried += 1
            try:
                jobs = ats.fetch_board(b, lambda j: True, ats.http)
            except Exception as e:
                print(f"{b}: {type(e).__name__} {str(e)[:80]}")
                continue
            if not jobs:
                continue
            shown += 1
            j = jobs[0]
            print(f"{b}: {len(jobs)} jobs, complete={jobs.complete}; first: id={j['id']} | {j['title'][:50]} | loc={j['location'][:70]!r} | remote={j['remote']} | "
                  f"posted={j.get('posted')} | url={j['url'][:80]} | pay={j.get('pay_min')}-{j.get('pay_max')} {j.get('interval', '')} | "
                  f"desc {len(j.get('description') or '')} chars: {(j.get('description') or '')[:120]!r} | board_of(url)={ats.board_of(j['url'])}")
        print(f"{kind}: {tried} tried, {shown} with jobs")


def rippling_detail(slugs=("clarity-clinic", "advisor360-llc", "vouch-inc")):
    """Nov 18: every kept Rippling job came without a description (adapter_health: 35 of 35). One list and one detail per board."""
    for slug in slugs:
        try:
            data = ats.http(f"https://ats.rippling.com/api/v2/board/{slug}/jobs?page=0&pageSize=50", tries=1)
            items = data.get("items") or []
            print(slug, "list ok:", len(items), "items; keys", sorted(items[0])[:20] if items else [])
            if not items:
                continue
            j = items[0]
            for u in (f"https://ats.rippling.com/api/v2/board/{slug}/jobs/{j.get('id')}", j.get("url") or ""):
                if not u:
                    continue
                try:
                    d = ats.http(u, tries=1, want_json=u.startswith("https://ats.rippling.com/api"))
                    print("  detail", u[:110], "->", json.dumps(shape(d))[:700] if not isinstance(d, str) else f"html {len(d)} chars; "
                          + ("has __NEXT_DATA__" if "__NEXT_DATA__" in d else "no __NEXT_DATA__"))
                    if isinstance(d, str) and "__NEXT_DATA__" in d:
                        import re
                        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', d, re.S)
                        nd = json.loads(m.group(1))
                        def walk(x, path):
                            if isinstance(x, dict):
                                for k, v in x.items():
                                    if any(w in k.lower() for w in ("descr", "content", "role", "pay", "salary", "comp", "posted", "created", "workplace")):
                                        print("    ", path + "." + k, "=", json.dumps(shape(v))[:240])
                                    walk(v, path + "." + k)
                            elif isinstance(x, list):
                                for i, v in enumerate(x[:2]):
                                    walk(v, f"{path}[{i}]")
                        walk(nd, "")
                except Exception as e:
                    print("  detail", u[:110], "->", type(e).__name__, str(e)[:160])
        except Exception as e:
            print(slug, "list failed:", type(e).__name__, str(e)[:160])


def workday_pace(n_slow=30, n_fast=15, gap=4.0):
    """Dec 12: why most Workday boards come back throttled since Dec 2 (0 of 905 requests on Nov 30, about 3 in 4 since,
    with no code change). One listing request per board, the same request the feed makes. Slow: one at a time, a few
    seconds apart. Fast: 6 at once, like the feed. If slow reads pass and fast ones fail, pacing is the fix; if the very
    first request to a host fails even when slow, the block is on the address, not the speed. Reads only; writes nothing."""
    import urllib.error
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor
    db = json.load(open("boards.json", encoding="utf-8"))["boards"]
    wd = sorted((k for k in db if k.startswith("workday:")), key=lambda k: (-(db[k].get("hits") or 0), -(db[k].get("nyc") or 0), k))
    def one(b):
        tenant, shard, site = b.split(":", 1)[1].split("|")
        url = f"https://{tenant}.{shard}.myworkdayjobs.com/wday/cxs/{tenant}/{site}/jobs"
        body = json.dumps({"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": "financial analyst"}).encode()
        req = urllib.request.Request(url, data=body, method="POST", headers={"User-Agent": ats.UA, "Accept": "application/json",
                                                                             "Content-Type": "application/json"})
        t = time.time()
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                raw = r.read()
                ok = raw[:1] == b"{"
                return b, r.status if ok else "html", round(time.time() - t, 1), r.headers.get("Server", ""), "", ""
        except urllib.error.HTTPError as e:
            return b, e.code, round(time.time() - t, 1), e.headers.get("Server", ""), e.headers.get("Retry-After", ""), (e.headers.get("Content-Type") or "")[:30]
        except Exception as e:
            return b, type(e).__name__, round(time.time() - t, 1), "", "", ""
    def show(label, res):
        codes = {}
        for r in res:
            codes[str(r[1])] = codes.get(str(r[1]), 0) + 1
        print(f"== {label}: {len(res)} boards, answers {codes}")
        for r in res:
            print("  ", r[0][:60], "->", r[1], f"{r[2]}s", "server=" + str(r[3]), "retry-after=" + str(r[4]), r[5])
    slow = []
    for b in wd[:n_slow]:
        slow.append(one(b))
        time.sleep(gap)
    show(f"slow, one at a time, {gap}s apart", slow)
    time.sleep(60)
    with ThreadPoolExecutor(max_workers=6) as ex:
        fast = list(ex.map(one, wd[n_slow:n_slow + n_fast]))
    show("fast, 6 at once", fast)
    time.sleep(30)
    again = []
    for b in wd[:5]:
        again.append(one(b))
        time.sleep(gap)
    show("slow again, first 5 boards", again)


if __name__ == "__main__":
    what = (sys.argv[1:] or ["all"])[0]
    if what == "workday":
        workday_pace()
        sys.exit(0)
    if what == "rippling":
        for slug in ("clarity-clinic", "advisor360-llc", "vouch-inc"):      # the adapter itself, end to end
            try:
                js = ats.rippling(slug, lambda j: True, pages=1)
                print("adapter", slug, len(js), "jobs;", sum(1 for j in js if len(j["description"]) > 80), "with a description;",
                      "company", js[0]["company"] if js else "-", "posted", js[0]["posted"] if js else "-")
            except Exception as e:
                print("adapter", slug, "failed:", type(e).__name__, str(e)[:160])
        sys.exit(0)
    toks = cc() if what in ("cc", "all") else json.load(open("probe_tokens.json"))
    if what in ("ats", "all"):
        ats_check(toks)
