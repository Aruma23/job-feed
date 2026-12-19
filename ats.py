"""Direct employer sources for the job feed (v3, Nov 1 2026): the public job-board APIs of Greenhouse, Lever, Ashby,
SmartRecruiters and Workday, read the way their own career pages read them. No sign-in, no keys.

Gotchas handled (from running these against real boards, and from arabinowe/job-board-apis, clearfetch/ats-jobs-scraper,
repomesh/ashby-job-scraper and blakegrudzien/find-jobs):
- Greenhouse: `content` is HTML-escaped twice; unescape before stripping tags. Listing without content is cheap; details
  are fetched only for matching jobs.
- Lever: EU companies live on api.eu.lever.co; `createdAt` is milliseconds; the description is split over three fields.
- Ashby: `isRemote` is true for hybrid jobs too, so `workplaceType` decides; unlisted jobs are skipped; pay can come in
  several tiers (min of mins, max of maxes).
- SmartRecruiters: an unknown company returns 200 with zero jobs, not 404.
- Workday: needs tenant + shard + site; at most 20 a page; list dates are relative ("Posted 3 Days Ago"); cloud IPs get
  rate-limited with HTML pages, so few threads and backoff.
- Redirect links in aggregator rows (grnh.se short links, recruitics/appcast trackers) are opened to find the real board.
"""
import email.utils
import html as _html
import json
import random
import re
import threading
import time
import urllib.error
import urllib.parse
import http.client as _hc
import urllib.request
from datetime import datetime, timedelta, timezone

UA = "Mozilla/5.0 (compatible; job-feed/3)"
TIMEOUT = 20


class HttpError(Exception):
    def __init__(self, code, url):
        super().__init__(f"HTTP {code} for {url[:120]}")
        self.code = code


# ---- request manager: one place for limits, retries and backoff, shared by every board and discovery call ----
# Requests per second per provider. Concurrency alone doesn't cap the rate (a few fast workers can still exceed a limit), so
# every request waits for its provider's next free slot. Workday is limited per employer host, the rest per provider.
LIMITS = [("boards-api.greenhouse.io", 8), ("boards-api.eu.greenhouse.io", 4), ("api.eu.lever.co", 2), ("api.lever.co", 2), ("api.ashbyhq.com", 4),
          ("api.smartrecruiters.com", 4), ("myworkdayjobs.com", 2), ("breezy.hr", 2), ("recruitee.com", 3), ("teamtailor.com", 2),
          ("workable.com", 1), ("pinpointhq.com", 2), ("rippling.com", 2), ("personio.de", 2), ("personio.com", 2),
          ("data.commoncrawl.org", 15), ("index.commoncrawl.org", 0.5), ("oraclecloud.com", 2)]
PER_HOST = ("myworkdayjobs.com", "oraclecloud.com")
# v13 (Dec 19): Workday throttles the caller across all employer hosts, not per host. Dec 19 run: 691 of 921 Workday requests
# answered 429/503 while every host stayed under its own 2/s, and only 73 of 362 due boards were read. All Workday hosts now
# also share one slot, and a slow-down from any of them pauses all of them.
SHARED = {"myworkdayjobs.com": 1.5}
BLOCK_LIMIT = 15           # v13: a provider refusing this many boards with 403 and serving none this run is left alone for the run
DEFAULT_RPS = 4
STATS = {}                 # provider -> {"requests", "retries", "throttled", "failed"} for feed_status.json
_LOCK = threading.Lock()
_NEXT = {}


class Throttled(Exception):
    """v12 (Dec 10): a Workday or Oracle host kept answering 429/503 this run, so it is left alone until the next run."""


BREAKER_LIMIT = 2          # throttled answers from one Workday / Oracle host before it is left alone for the rest of the run
_THROTTLES = {}
BROKEN = set()             # hosts left alone this run (reset by reset_run at the start of each sweep)
_REFUSED, _SERVED = {}, set()   # v13: 403 count per provider this run / providers that answered at least once
DEADLINE = 0.0             # set by discover.sweep: no retry wait and no new Workday search runs past it (0 = no deadline)


def reset_run():
    global DEADLINE
    with _LOCK:
        _THROTTLES.clear()
        BROKEN.clear()
        _REFUSED.clear()
        _SERVED.clear()
    DEADLINE = 0.0
    _GH_PAY["asked"] = 0
    _GH_EU.clear()


def past_deadline(extra=0.0):
    return bool(DEADLINE) and time.time() + extra > DEADLINE


def _shared(key):
    """v13: the slot all hosts of a provider share (Workday), or None."""
    for suffix, rps in SHARED.items():
        if key == suffix or key.endswith("." + suffix):
            return "*" + suffix, rps
    return None


def _breakable(key):
    return any(key == s or key.endswith("." + s) for s in PER_HOST)


def _provider(url):
    host = urllib.parse.urlsplit(url).netloc.lower().split(":")[0]
    for suffix, rps in LIMITS:
        if host == suffix or host.endswith("." + suffix):
            return (host if suffix in PER_HOST else suffix), rps
    return host, DEFAULT_RPS


def _wait_turn(key, rps):
    with _LOCK:
        now = time.time()
        t = max(now, _NEXT.get(key, 0.0))
        _NEXT[key] = t + 1.0 / rps
    if t > now:
        time.sleep(t - now)


def _hold(key, seconds):
    """A provider said slow down: every thread waits."""
    with _LOCK:
        _NEXT[key] = max(_NEXT.get(key, 0.0), time.time() + seconds)


def _retry_after(headers):
    v = (headers or {}).get("Retry-After") if headers else None
    if not v:
        return None
    try:
        return max(1.0, float(v))
    except ValueError:
        try:
            return max(1.0, email.utils.parsedate_to_datetime(v).timestamp() - time.time())
        except Exception:
            return None


def _backoff(i):
    return min(30.0, 2 * 3 ** i) * (0.75 + random.random() / 2)


def _count(key, field):
    with _LOCK:
        d = STATS.setdefault(key, {"requests": 0, "retries": 0, "throttled": 0, "failed": 0})
        d[field] += 1


def http(url, data=None, method=None, tries=3, timeout=TIMEOUT, want_json=True, opener=None, raw=False, headers=None):
    """GET/POST through the provider's rate limit. 429/503 honour Retry-After (capped at 60 s, and every thread backs off);
    other 5xx, timeouts and HTML pages where JSON was expected back off exponentially with jitter. 400/401/403/404/410 raise
    at once: the board doesn't exist or isn't public, which is different from a request that failed."""
    body = json.dumps(data).encode() if data is not None else None
    key, rps = _provider(url)
    last = None
    for i in range(tries):
        if key in BROKEN:                      # v12: this host is throttling us; asking again only adds waits
            raise Throttled(key)
        sh = _shared(key)
        if sh:
            _wait_turn(*sh)
        _wait_turn(key, rps)
        _count(key, "requests")
        req = urllib.request.Request(url, data=body, method=method or ("POST" if body else "GET"),
                                     headers=dict({"User-Agent": UA, "Accept": "application/json" if want_json else "*/*",
                                                   **({"Content-Type": "application/json"} if body else {})}, **(headers or {})))
        try:
            with (opener or SAFE_OPENER.open)(req, timeout=timeout) as r:
                payload = r.read()
                _SERVED.add(key)
                if raw:
                    return payload
                if not want_json:
                    return payload.decode("utf-8", "replace")
                try:
                    return json.loads(payload.decode("utf-8", "replace"))
                except ValueError:
                    last = HttpError(-1, url)            # an HTML "slow down" page instead of JSON
                    wait = _backoff(i)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410, 400, 401, 403):
                if e.code == 403 and not _breakable(key):
                    # v13 (Dec 19): from Dec 18 Rippling answered 403 to all 713 boards. Each was counted as that board's own
                    # failure and the refusals tied up sweep workers. A whole provider refusing everyone is a block, not 713 bad
                    # boards: past BLOCK_LIMIT refusals with nothing served, the provider is left alone for the run (counted as
                    # throttled, so no board is marked failing). It is asked again next run.
                    with _LOCK:
                        _REFUSED[key] = _REFUSED.get(key, 0) + 1
                        if _REFUSED[key] >= BLOCK_LIMIT and key not in _SERVED:
                            BROKEN.add(key)
                raise HttpError(e.code, url)
            last = HttpError(e.code, url)
            if e.code in (429, 503):
                _count(key, "throttled")
                if _breakable(key):            # v12: a per-employer host (Workday, Oracle) gets BREAKER_LIMIT tries a run
                    with _LOCK:
                        _THROTTLES[key] = _THROTTLES.get(key, 0) + 1
                        if _THROTTLES[key] >= BREAKER_LIMIT:
                            BROKEN.add(key)
                    if key in BROKEN:
                        _count(key, "failed")
                        raise Throttled(key)
                wait = min(60.0, _retry_after(e.headers) or _backoff(i + 1))
                _hold(key, wait)
                if _shared(key):
                    _hold(_shared(key)[0], min(wait, 20.0))   # v13: Workday's limit is shared, so every host waits
            else:
                wait = _backoff(i)
        except UnsafeURL:                       # a refused destination: no retries
            raise
        except Exception as e:  # timeouts, resets
            last = e
            wait = _backoff(i)
        if i < tries - 1:
            if past_deadline(wait):            # v12: the sweep's time is up; don't sleep past it to retry
                break
            _count(key, "retries")
            time.sleep(wait)
    _count(key, "failed")
    raise last


def content_length(url):
    """Size of a file, from a one-byte range request."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Range": "bytes=0-0"})
    key, rps = _provider(url)
    _wait_turn(key, rps)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        cr = r.headers.get("Content-Range") or ""
        m = re.search(r"/(\d+)$", cr)
        return int(m.group(1)) if m else int(r.headers.get("Content-Length") or 0)


class Jobs(list):
    """A board's jobs. complete=False when the read covers only part of the board (Workday searches, capped paging): a job
    missing from a partial read is not closed until its own page says so."""
    complete = True


def text_of(h):
    """HTML (possibly escaped twice) to plain text with line breaks kept."""
    s = _html.unescape(_html.unescape(str(h or "")))
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h\d|tr)>", "\n", s)
    s = re.sub(r"(?i)<li[^>]*>", "\n- ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    return re.sub(r"\n\s*\n+", "\n", s).strip()


def ms_date(ms):
    try:
        return datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc).date().isoformat()
    except Exception:
        return ""


def wd_posted(s, today=None):
    """Workday's 'Posted Today' / 'Posted Yesterday' / 'Posted 3 Days Ago' / 'Posted 30+ Days Ago' to a date."""
    today = today or datetime.now(timezone.utc).date()
    s = str(s or "").lower()
    if "today" in s:
        return today.isoformat()
    if "yesterday" in s:
        return (today - timedelta(days=1)).isoformat()
    m = re.search(r"(\d+)\+?\s*days?", s)
    return (today - timedelta(days=int(m.group(1)))).isoformat() if m else ""


def board_of(url):
    """'greenhouse:slug', 'lever:slug', 'ashby:slug', 'smartrecruiters:Company', 'workday:tenant|wd5|Site' or ''."""
    u = str(url or "")
    m = re.search(r"greenhouse\.io/(?:embed/job_board\?for=)?([A-Za-z0-9_-]+)", u)
    if m and m.group(1) not in ("embed", "v1", "boards"):
        return "greenhouse:" + m.group(1).lower()
    m = re.search(r"jobs\.(?:eu\.)?lever\.co/([A-Za-z0-9_-]+)", u)
    if m:
        return "lever:" + m.group(1).lower()
    m = re.search(r"jobs\.ashbyhq\.com/([A-Za-z0-9_.%-]+)", u)
    if m and m.group(1).lower() not in ("api", "b", "meeting"):
        return "ashby:" + urllib.parse.unquote(m.group(1))
    m = re.search(r"(?:jobs|careers)\.smartrecruiters\.com/([A-Za-z0-9_-]+)", u)
    if m and m.group(1).lower() not in ("external-referrals", "oneclick-ui", "api", "sr-jobs", "static", "robots", "sitemap"):
        return "smartrecruiters:" + m.group(1)
    m = re.search(r"https?://([a-z0-9-]+)\.(wd\d+)\.myworkdayjobs\.com/(?:[a-z]{2}-[A-Za-z]{2}/)?([A-Za-z0-9_-]+)", u)
    if m and m.group(3).lower() not in ("wday", "job", "robots", "login", "sitemap") and len(m.group(3)) > 2 and m.group(1) not in ("www", "api"):
        return f"workday:{m.group(1)}|{m.group(2)}|{m.group(3)}"
    m = ORACLE_SITE.search(u)
    if m:
        return f"oracle:{m.group(1).lower()}|{m.group(2)}"
    m = re.search(r"apply\.workable\.com/([A-Za-z0-9_-]+)", u)
    if m and m.group(1).lower() not in ("api", "j", "careers", "static", "assets"):
        return "workable:" + m.group(1).lower()
    m = re.search(r"ats\.rippling\.com/(?:[a-z]{2}-[A-Z]{2}/)?([A-Za-z0-9_-]+)", u)
    if m and m.group(1).lower() not in ("api", "static", "assets", "_next"):
        return "rippling:" + m.group(1).lower()
    m = re.search(r"https?://([a-z0-9-]+)\.jobs\.personio\.(de|com)\b", u, re.I)
    if m and m.group(1).lower() not in ("www", "api"):
        return "personio:" + m.group(1).lower()
    m = re.search(r"https?://([a-z0-9-]+)\.(breezy\.hr|recruitee\.com|teamtailor\.com|pinpointhq\.com)\b", u, re.I)
    if m and m.group(1).lower() not in SUBDOMAIN_RESERVED:
        kind = {"breezy.hr": "breezy", "recruitee.com": "recruitee", "teamtailor.com": "teamtailor", "pinpointhq.com": "pinpoint"}[m.group(2).lower()]
        return kind + ":" + m.group(1).lower()
    return ""


SUBDOMAIN_RESERVED = {"www", "app", "api", "help", "support", "blog", "status", "docs", "marketing", "career", "careers", "partner",
                      "partners", "developers", "developer", "cdn", "assets", "static", "mail", "go", "info", "jobs", "demo", "login",
                      "auth", "admin", "sandbox", "staging", "test", "academy", "community", "updates", "changelog", "security"}


REDIRECTS = re.compile(r"^https?://(grnh\.se|click\.appcast\.io|jsv3\.recruitics\.com|[a-z0-9.-]*jobs?\.?redirect|[a-z0-9-]+\.contacthr\.com)", re.I)


def unwrap(url, resolve=None):
    """A tracking or short link to the real posting: recruitics carries it in rx_url; grnh.se and appcast redirect."""
    u = str(url or "")
    q = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
    for k in ("rx_url", "url", "dest", "redirect"):
        if q.get(k) and q[k][0].startswith("http"):
            return q[k][0]
    if REDIRECTS.match(u) and resolve:
        try:
            return resolve(u) or u
        except Exception:
            return u
    return u


class UnsafeURL(ValueError):
    pass


def _bad_ip(a):
    import ipaddress
    ip = ipaddress.ip_address(str(a).split("%")[0])
    return not ip.is_global or ip.is_multicast


def _refuse_name(u):
    """Scheme and host checks that need no DNS: a non-web scheme, localhost-style names, a literal private address."""
    import ipaddress
    p = urllib.parse.urlsplit(str(u or ""))
    host = (p.hostname or "").strip(".").lower()
    if p.scheme not in ("http", "https") or not host or host == "localhost" or host.endswith((".localhost", ".internal", ".local")):
        raise UnsafeURL(f"not a public web link: {str(u)[:80]}")
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        return host
    if _bad_ip(literal):
        raise UnsafeURL(f"{host} is not a public address")
    return host


def public_url(u):
    """u when it is an http(s) link to a public host; UnsafeURL otherwise. Links in job postings are written by strangers: a
    loopback, private, link-local or cloud-metadata address, or a non-web scheme, is never requested. This is the early
    refusal; what binds is the connected socket's own address (_PeerChecked), so a DNS answer that changes between this
    lookup and the connection (rebinding) is caught there."""
    import socket
    host = _refuse_name(u)
    try:
        addrs = {a[4][0] for a in socket.getaddrinfo(host, None)}
    except (OSError, UnicodeError):
        raise UnsafeURL(f"{host} doesn't resolve")    # Nov 18 (2nd review): fail closed; the request couldn't work anyway
    if any(_bad_ip(a) for a in addrs):
        raise UnsafeURL(f"{host} points inside a private network")
    return u


class _PeerChecked:
    """Refuses a connection whose socket landed on a non-public address: every request, every redirect hop, after DNS."""
    def connect(self):
        super().connect()
        if _PROXIED():                                  # a configured proxy is the peer; it does its own egress control
            return
        try:
            peer = self.sock.getpeername()[0]
        except OSError:
            return
        if _bad_ip(peer):
            self.sock.close()
            raise UnsafeURL(f"{self.host} connected to non-public address {peer}")


def _PROXIED():
    return bool(urllib.request.getproxies())


class _SafeHTTPConnection(_PeerChecked, _hc.HTTPConnection):
    pass


class _SafeHTTPSConnection(_PeerChecked, _hc.HTTPSConnection):
    pass


class _SafeHTTP(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_SafeHTTPConnection, req)


class _SafeHTTPS(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_SafeHTTPSConnection, req, context=self._context)


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    max_redirections = 8

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _refuse_name(urllib.parse.urljoin(req.full_url, newurl))   # the connect-time check covers what DNS answers
        return super().redirect_request(req, fp, code, msg, headers, newurl)


# Nov 18 (2nd review): the default for every request ats.http makes, not only redirect resolution and employer checks. The
# peer check costs one getpeername() per connection; scheme limits apply to each redirect.
SAFE_OPENER = urllib.request.build_opener(_SafeHTTP, _SafeHTTPS, _SafeRedirect)


def resolve_redirect(u, opener=None):
    """Follows redirects (HEAD, then GET) and returns where the link lands. Only public http(s) hosts, at every hop."""
    op = (opener or SAFE_OPENER).open
    public_url(u)
    req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": UA})
    try:
        with op(req, timeout=TIMEOUT) as r:
            return r.geturl()
    except urllib.error.HTTPError as e:
        if e.code in (405, 403):
            with op(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=TIMEOUT) as r:
                return r.geturl()
        raise


# ---------------- one board -> jobs ----------------
# Each job: id (the same key the tracker's finder uses), title, company, location, remote, url, posted, pay_min, pay_max,
# interval, description (only for jobs that pass `want`, to keep requests and the CSV small).

GH_HOSTS = ("https://boards-api.greenhouse.io", "https://boards-api.eu.greenhouse.io")
_GH_EU = set()            # v14: boards found on Greenhouse's EU host this run


def gh_get(slug, path, get=http):
    """A Greenhouse board API call. v14: boards hosted on Greenhouse's EU site (job-boards.eu.greenhouse.io) answer 404 on the
    US API, so they were marked gone; a 404 now tries the EU API once, and a board found there is asked there for the rest
    of the run (the same way Lever's EU boards are read)."""
    if slug in _GH_EU:
        return get(f"{GH_HOSTS[1]}/v1/boards/{slug}{path}")
    try:
        return get(f"{GH_HOSTS[0]}/v1/boards/{slug}{path}")
    except HttpError as e:
        if e.code != 404:
            raise
    data = get(f"{GH_HOSTS[1]}/v1/boards/{slug}{path}")
    _GH_EU.add(slug)
    return data


def greenhouse(slug, want, get=http):
    """One request for the whole board with descriptions (?content=true) instead of one per matching job."""
    data = gh_get(slug, "/jobs?content=true", get)
    jobs = data.get("jobs") or []
    co = next((j.get("company_name") for j in jobs if j.get("company_name")), "")
    if not co:
        try:
            co = gh_get(slug, "", get).get("name") or slug
        except Exception:
            co = slug
    out = Jobs()
    for j in jobs:
        loc = (j.get("location") or {}).get("name", "")
        job = {"id": f"greenhouse:{j['id']}", "title": j.get("title", ""), "company": co, "location": loc, "remote": "remote" in loc.lower(),
               "url": j.get("absolute_url", ""), "posted": str(j.get("first_published") or j.get("updated_at") or "")[:10], "description": ""}
        if want(job):
            content = j.get("content")
            if content is None:                         # an older API answer without content: ask for the job
                try:
                    content = gh_get(slug, f"/jobs/{j['id']}", get).get("content")
                except Exception:
                    content = ""
            job["description"] = text_of(content)
            pay = re.findall(r"\$\s?(\d{2,3}(?:,\d{3})+)", job["description"])
            if len(pay) >= 2:
                job["pay_min"], job["pay_max"], job["interval"] = pay[0].replace(",", ""), pay[1].replace(",", ""), "yearly"
            elif not re.search(r"\$\s?\d", job["description"]):
                rng = greenhouse_pay(slug, j["id"], get)    # v14: the pay-transparency box, kept outside the description
                if rng:
                    job["pay_min"], job["pay_max"], job["interval"] = rng[0], rng[1], "yearly"
        out.append(job)
    return out


GH_PAY_MAX = 150          # v14: pay-transparency lookups a run (one request each, only for wanted jobs with no pay in the text)
_GH_PAY = {"asked": 0}


def greenhouse_pay(slug, job_id, get=http):
    """(low, high) yearly dollars from a Greenhouse job's pay-transparency box (?pay_transparency=true -> pay_input_ranges,
    in cents), or None. Many boards show the range in that box on the job page while the description carries no figure, so
    the feed saw no pay and a pay floor could not be checked. Only a single USD range is used (several ranges by place are
    left alone, as reqs.pay_from_text does for text); hourly-looking figures (under $200) are left alone too."""
    if _GH_PAY["asked"] >= GH_PAY_MAX:
        return None
    _GH_PAY["asked"] += 1
    try:
        d = gh_get(slug, f"/jobs/{job_id}?pay_transparency=true", get)
    except Exception:
        return None
    return pay_of_ranges((d or {}).get("pay_input_ranges") if isinstance(d, dict) else None)


def pay_of_ranges(ranges):
    usd = []
    for r in ranges or []:
        if not isinstance(r, dict) or str(r.get("currency_type") or "USD").upper() != "USD":
            continue
        try:
            lo, hi = int(r.get("min_cents") or 0) // 100, int(r.get("max_cents") or 0) // 100
        except (TypeError, ValueError):
            continue
        lo = lo or hi
        if 20000 <= lo <= hi <= 1000000 and hi <= 4 * lo:
            usd.append((str(lo), str(hi)))
    usd = list(dict.fromkeys(usd))
    return usd[0] if len(usd) == 1 else None


def lever(slug, want, get=http):
    try:
        data = get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    except HttpError as e:
        if e.code != 404:
            raise
        data = get(f"https://api.eu.lever.co/v0/postings/{slug}?mode=json")
    out = []
    for j in data if isinstance(data, list) else []:
        cat = j.get("categories") or {}
        locs = cat.get("allLocations") or [cat.get("location") or ""]
        wt = str(j.get("workplaceType") or "").lower()
        desc = "\n\n".join([j.get("descriptionPlain") or ""] + [f"{x.get('text', '')}\n{text_of(x.get('content'))}" for x in j.get("lists") or []] + [j.get("additionalPlain") or ""])
        sr = j.get("salaryRange") or {}
        out.append({"id": f"lever:{j.get('id')}", "title": j.get("text", ""), "company": slug, "location": "; ".join(filter(None, locs)),
                    "remote": wt == "remote", "url": j.get("hostedUrl", ""), "posted": ms_date(j.get("createdAt")), "description": desc.strip(),
                    "pay_min": sr.get("min") or "", "pay_max": sr.get("max") or "", "interval": "yearly" if "year" in str(sr.get("interval", "")).lower() else (sr.get("interval") or "")})
    return out


def ashby(slug, want, get=http):
    data = get(f"https://api.ashbyhq.com/posting-api/job-board/{urllib.parse.quote(slug)}?includeCompensation=true")
    out = []
    for j in data.get("jobs") or []:
        if j.get("isListed") is False:
            continue
        locs = [j.get("location") or ""] + [s.get("location") or "" for s in j.get("secondaryLocations") or []]
        wt = str(j.get("workplaceType") or "")
        lo = hi = None
        for t in ((j.get("compensation") or {}).get("compensationTiers") or []):
            for c in t.get("components") or []:
                if str(c.get("compensationType", "")).lower() == "salary":
                    lo = c.get("minValue") if lo is None else min(lo, c.get("minValue") or lo)
                    hi = c.get("maxValue") if hi is None else max(hi, c.get("maxValue") or hi)
        out.append({"id": f"ashby:{j.get('id')}", "title": j.get("title", ""), "company": data.get("name") or slug, "location": "; ".join(filter(None, locs)) + ("; Remote" if wt == "Remote" else ""),
                    "remote": wt == "Remote", "url": j.get("jobUrl", ""), "posted": str(j.get("publishedAt") or "")[:10], "description": j.get("descriptionPlain") or "",
                    "pay_min": lo or "", "pay_max": hi or "", "interval": "yearly" if lo else ""})
    return out


def smartrecruiters(company, want, get=http):
    out, offset = Jobs(), 0
    out.complete = False
    while offset < 300:
        data = get(f"https://api.smartrecruiters.com/v1/companies/{company}/postings?limit=100&offset={offset}")
        items = data.get("content") or []
        for j in items:
            loc = j.get("location") or {}
            job = {"id": f"smartrecruiters:{j.get('id')}", "title": j.get("name", ""), "company": (j.get("company") or {}).get("name") or company,
                   "location": ", ".join(filter(None, [loc.get("city"), loc.get("region"), loc.get("country")])), "remote": bool(loc.get("remote")),
                   "url": f"https://jobs.smartrecruiters.com/{company}/{j.get('id')}", "posted": str(j.get("releasedDate") or "")[:10], "description": ""}
            if want(job):
                try:
                    d = get(j.get("ref") or f"https://api.smartrecruiters.com/v1/companies/{company}/postings/{j.get('id')}")
                    secs = ((d.get("jobAd") or {}).get("sections") or {})
                    job["description"] = "\n\n".join(text_of((secs.get(k) or {}).get("text")) for k in ("jobDescription", "qualifications", "additionalInformation"))
                except Exception:
                    pass
            out.append(job)
        if len(items) < 100 or offset + 100 >= int(data.get("totalFound") or 0):
            out.complete = True
            break
        offset += 100
    return out


WORKDAY_SEARCHES = ["financial planning", "FP&A", "financial analyst", "strategic finance", "workforce planning", "business planning"]
WORKDAY_PAGES = 3          # 20 a page; an empty or identical page ends the search (duplicates across different queries do not)


def workday(spec, want, get=http):
    tenant, shard, site = spec.split("|")
    base = f"https://{tenant}.{shard}.myworkdayjobs.com"
    api = f"{base}/wday/cxs/{tenant}/{site}"
    seen, out = set(), Jobs()
    out.complete = False                      # searches, not the whole board: a missing job is checked on its own page
    out.searches = [0, len(WORKDAY_SEARCHES)]  # v12: searches finished / searches meant to run
    out.cut = ""                              # v12: why the read stopped early: throttled | out of time | a search failed
    out.qstats = {}                           # v12: per search: [listing requests, jobs the filters kept]
    for q in WORKDAY_SEARCHES:
        if past_deadline():
            out.cut = out.cut or "out of time"
            break
        total = None
        seen_pages = set()
        stop = done = False
        qs = out.qstats.setdefault(q, [0, 0])
        for page in range(WORKDAY_PAGES):
            if page and past_deadline():
                out.cut, stop = "out of time", True
                break
            qs[0] += 1
            try:
                data = get(f"{api}/jobs", data={"appliedFacets": {}, "limit": 20, "offset": 20 * page, "searchText": q})
            except Throttled:
                out.cut, stop = "throttled", True
                break
            except HttpError as e:
                if e.code in (404, 400, 422) and not out and page == 0 and q == WORKDAY_SEARCHES[0]:
                    raise
                if e.code in (429, 503):       # v12: the host is throttling: the next search would hit the same wall
                    out.cut, stop = "throttled", True
                else:
                    out.cut = out.cut or "a search failed"
                break
            if total is None:
                total = int(data.get("total") or 0)        # only the first page carries the real total
            postings = data.get("jobPostings") or []
            page_ids = tuple(str(j.get("externalPath") or "") for j in postings)
            if not page_ids or page_ids in seen_pages:
                done = True
                break                                      # empty page or API ignored the offset; duplicates across queries do not stop paging
            seen_pages.add(page_ids)
            for j in postings:
                path = j.get("externalPath")
                if not path or path in seen:
                    continue
                seen.add(path)
                job = {"id": f"workday:{path.split('_')[-1]}", "title": j.get("title", ""), "company": tenant, "location": j.get("locationsText", ""),
                       "remote": "remote" in str(j.get("locationsText", "")).lower(), "url": f"{base}/{site}{path}", "posted": wd_posted(j.get("postedOn")), "description": ""}
                if want(job):
                    qs[1] += 1
                    try:
                        d = get(f"{api}{path}").get("jobPostingInfo") or {}
                        job["description"] = text_of(d.get("jobDescription"))
                        if d.get("startDate"):
                            job["posted"] = str(d["startDate"])[:10]
                        if d.get("location"):
                            job["location"] = "; ".join([d["location"]] + (d.get("additionalLocations") or []))
                    except Exception:
                        pass
                out.append(job)
            if 20 * (page + 1) >= (total or 0):
                done = True
                break
        else:
            done = True                                    # read every page allowed
        if done:
            out.searches[0] += 1
        if stop:
            break
    if out.cut == "throttled" and not out:
        raise Throttled(base)                              # nothing read: not a read, not a failure
    if out.searches[0] == out.searches[1]:
        out.cut = ""
    return out


# ---- more application systems (Nov 1 2026; formats checked live with probe.py) ----
def _num(x):
    return "" if x in (None, "") else (str(int(x)) if isinstance(x, float) and x.is_integer() else str(x))


def _loc(*parts):
    return ", ".join(p for p in (str(x or "").strip() for x in parts) if p)


def _flat_location(x):
    """A location object of unknown shape -> 'City, Region, Country' from whatever string fields it has."""
    if isinstance(x, str):
        return x
    if isinstance(x, list):
        return "; ".join(filter(None, (_flat_location(i) for i in x)))
    if isinstance(x, dict):
        for k in ("name", "label", "full_name", "location"):
            if isinstance(x.get(k), str) and x[k].strip():
                return x[k]
        return _loc(*(x.get(k) if isinstance(x.get(k), str) else (x.get(k) or {}).get("name", "") if isinstance(x.get(k), dict) else ""
                      for k in ("city", "addressLocality", "province", "state", "region", "addressRegion", "country", "addressCountry")))
    return ""


def workable(slug, want, get=http):
    data = get(f"https://apply.workable.com/api/v1/widget/accounts/{slug}?details=true")
    out = Jobs()
    for j in data.get("jobs") or []:
        locs = j.get("locations") or [{"city": j.get("city"), "region": j.get("state"), "country": j.get("country")}]
        loc = "; ".join(_loc(l.get("city"), l.get("region"), l.get("country")) for l in locs if not l.get("hidden"))
        out.append({"id": f"workable:{j.get('shortcode')}", "title": j.get("title", ""), "company": data.get("name") or slug,
                    "location": loc + ("; Remote" if j.get("telecommuting") else ""), "remote": bool(j.get("telecommuting")),
                    "url": f"https://apply.workable.com/{slug}/j/{j.get('shortcode')}/", "posted": str(j.get("published_on") or j.get("created_at") or "")[:10],
                    "description": text_of(j.get("description"))})
    return out


def breezy(slug, want, get=http):
    data = get(f"https://{slug}.breezy.hr/json")
    out = Jobs()
    for j in data if isinstance(data, list) else []:
        l = j.get("location") or {}
        loc = _loc(l.get("city"), (l.get("state") or {}).get("id") if isinstance(l.get("state"), dict) else l.get("state"),
                   (l.get("country") or {}).get("name") if isinstance(l.get("country"), dict) else l.get("country")) or l.get("name", "")
        job = {"id": f"breezy:{j.get('id')}", "title": j.get("name", ""), "company": ((j.get("company") or {}).get("name")) or slug,
               "location": loc + ("; Remote" if l.get("is_remote") else ""), "remote": bool(l.get("is_remote")), "url": j.get("url", ""),
               "posted": str(j.get("published_date") or "")[:10], "description": ""}
        pay = re.findall(r"\$\s?(\d{2,3}(?:,\d{3})+)", str(j.get("salary") or ""))
        if len(pay) >= 2:
            job.update(pay_min=pay[0].replace(",", ""), pay_max=pay[1].replace(",", ""), interval="yearly")
        if want(job) and job["url"]:
            try:
                page = get(job["url"], want_json=False)
                m = re.search(r'(?is)<div class="description">(.*?)</div>\s*(?:<div class="apply|<footer|<div class="(?:job-)?footer)', page)
                job["description"] = text_of(m.group(1) if m else "")
            except Exception:
                pass
        out.append(job)
    return out


def recruitee(slug, want, get=http):
    data = get(f"https://{slug}.recruitee.com/api/offers/")
    out = Jobs()
    for j in data.get("offers") or []:
        locs = j.get("locations") or []
        loc = "; ".join(_loc(l.get("city"), l.get("state"), l.get("country")) for l in locs) or _loc(j.get("city"), j.get("state_name"), j.get("country"))
        sal = j.get("salary") or {}
        out.append({"id": f"recruitee:{j.get('id') or j.get('guid')}", "title": j.get("title", ""), "company": j.get("company_name") or slug,
                    "location": loc + ("; Remote" if j.get("remote") else ""), "remote": bool(j.get("remote")), "url": j.get("careers_url", ""),
                    "posted": str(j.get("published_at") or "")[:10], "description": text_of(j.get("description")) + "\n\n" + text_of(j.get("requirements")),
                    "pay_min": sal.get("min") or "", "pay_max": sal.get("max") or "",
                    "interval": "yearly" if "year" in str(sal.get("period") or "").lower() else (sal.get("period") or "")})
    return out


def teamtailor(slug, want, get=http):
    data = get(f"https://{slug}.teamtailor.com/jobs.json")
    out = Jobs()
    for j in data.get("items") or []:
        jp = j.get("_jobposting") or {}
        locs = jp.get("jobLocation") or []
        loc = _flat_location([(l.get("address") if isinstance(l, dict) else l) for l in (locs if isinstance(locs, list) else [locs])])
        remote = "TELECOMMUTE" in str(jp.get("jobLocationType") or "").upper()
        out.append({"id": f"teamtailor:{j.get('id')}", "title": j.get("title", ""), "company": (jp.get("hiringOrganization") or {}).get("name") or data.get("title") or slug,
                    "location": loc + ("; Remote" if remote else ""), "remote": remote, "url": j.get("url", ""), "posted": str(j.get("date_published") or "")[:10],
                    "description": text_of(j.get("content_html"))})
    return out


def pinpoint(slug, want, get=http):
    data = get(f"https://{slug}.pinpointhq.com/postings.json")
    out = Jobs()
    for j in data.get("data") or []:
        wt = str(j.get("workplace_type") or "").lower()
        freq = str(j.get("compensation_frequency") or "").lower()
        out.append({"id": f"pinpoint:{j.get('id')}", "title": j.get("title", ""), "company": slug, "location": _flat_location(j.get("location")) + ("; Remote" if wt == "remote" else ""),
                    "remote": wt == "remote", "url": j.get("url", ""), "posted": "",
                    "description": "\n\n".join(text_of(j.get(k)) for k in ("description", "key_responsibilities", "skills_knowledge_expertise")),
                    "pay_min": _num(j.get("compensation_minimum")), "pay_max": _num(j.get("compensation_maximum")),
                    "interval": {"year": "yearly", "hour": "hourly", "month": "monthly"}.get(freq, freq)})
    return out


def rippling(slug, want, get=http, pages=10):
    out, page = Jobs(), 0
    out.complete = False
    while page < pages:
        data = get(f"https://ats.rippling.com/api/v2/board/{slug}/jobs?page={page}&pageSize=50")
        for j in data.get("items") or []:
            locs = j.get("locations") or []
            remote = any(str(l.get("workplaceType") or "").upper() == "REMOTE" for l in locs)
            job = {"id": f"rippling:{j.get('id')}", "title": j.get("name", ""), "company": slug,
                   "location": "; ".join(_loc(l.get("city"), l.get("stateCode") or l.get("state"), l.get("country")) or l.get("name", "") for l in locs) + ("; Remote" if remote else ""),
                   "remote": remote, "url": j.get("url", ""), "posted": "", "description": ""}
            if want(job):
                d = {}
                try:
                    d = get(f"https://ats.rippling.com/api/v2/board/{slug}/jobs/{j.get('id')}")
                except Exception:
                    pass
                if not (d.get("description") or d.get("descriptions") or d.get("content")):
                    # Nov 18: the detail API answers 404 for every job (probe run 44368737011), so every kept Rippling job came
                    # without a description. The public job page carries the same posting in its Next.js data.
                    try:
                        jid = re.sub(r"[^A-Za-z0-9-]", "", str(j.get("id") or ""))   # built here, never the reply's own url
                        d = rippling_page(get(f"https://ats.rippling.com/{slug}/jobs/{jid}", want_json=False))
                    except Exception:
                        d = {}
                desc = d.get("description") or d.get("descriptions") or d.get("content") or ""
                if isinstance(desc, dict):                     # {"company": "...", "role": "..."}: the role first
                    desc = "\n\n".join(str(desc[k]) for k in sorted(desc, key=lambda k: k != "role") if desc[k])
                job["description"] = text_of(desc)
                job["posted"] = str(d.get("createdOn") or "")[:10]
                name = ((d.get("board") or {}).get("companyName") or "").strip()
                if name:
                    job["company"] = name                      # "Clarity Clinic", not the board slug "clarity-clinic"
            out.append(job)
        page += 1
        if page >= int(data.get("totalPages") or 0):
            out.complete = True
            break
    return out


def rippling_page(html):
    """apiData.jobPost from a Rippling job page's __NEXT_DATA__ (description {company, role}, createdOn, board.companyName)."""
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', str(html or ""), re.S)
    if not m:
        return {}
    data = json.loads(m.group(1))
    return ((data.get("props") or {}).get("pageProps") or {}).get("apiData", {}).get("jobPost") or {}


def personio(slug, want, get=http):
    data = get(f"https://{slug}.jobs.personio.de/search.json")
    out = Jobs()
    for j in data if isinstance(data, list) else []:
        out.append({"id": f"personio:{j.get('id')}", "title": j.get("name", ""), "company": j.get("subcompany") or slug,
                    "location": "; ".join(j.get("offices") or [j.get("office") or ""]), "remote": "remote" in str(j.get("office") or "").lower(),
                    "url": f"https://{slug}.jobs.personio.de/job/{j.get('id')}", "posted": "", "description": str(j.get("description") or "")})
    return out


# ---- Oracle Recruiting Cloud (Candidate Experience), Nov 14 2026: format proven by shadow.py in run #82 on 6 tenants ----
ORACLE_SITE = re.compile(r"https?://([a-z0-9.-]+\.oraclecloud\.com)/hcmUI/CandidateExperience/[a-z]{2}(?:-[A-Z]{2})?/sites/([A-Za-z0-9_]+)", re.I)
ORACLE_PAGE = 25
ORACLE_PAGES = 3


def oracle_list_url(host, site, keyword, limit=ORACLE_PAGE, offset=0):
    finder = (f"findReqs;siteNumber={site},facetsList=LOCATIONS;WORK_LOCATIONS;TITLES;CATEGORIES;POSTING_DATES,"
              f"limit={limit},offset={offset},keyword=\"{keyword}\",sortBy=POSTING_DATES_DESC")
    return (f"https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true"
            f"&expand=requisitionList.secondaryLocations&finder=" + urllib.parse.quote(finder, safe="=;,\""))


def oracle_detail_url(host, site, jid):
    finder = f"ById;Id=\"{jid}\",siteNumber={site}"
    return (f"https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails?expand=all&onlyData=true&finder="
            + urllib.parse.quote(finder, safe="=;,\""))


def _oracle_text(d):
    return text_of(" ".join(str(d.get(k) or "") for k in ("ExternalDescriptionStr", "ExternalResponsibilitiesStr",
                                                          "ExternalQualificationsStr")))


def oracle(spec, want, get=http):
    """Searches, like Workday (big employers list thousands of jobs worldwide): the same finance searches, newest first, 25 a
    page, up to ORACLE_PAGES pages; the description only for jobs `want` keeps. complete is False, so a job missing from the
    searches is checked on its own page or kept, never closed by absence."""
    host, site = spec.split("|")
    tenant = host.split(".")[0]
    base = f"https://{host}/hcmUI/CandidateExperience/en/sites/{site}"
    seen, out = set(), Jobs()
    out.complete = False
    for q in WORKDAY_SEARCHES:
        seen_pages = set()
        for page in range(ORACLE_PAGES):
            try:
                data = get(oracle_list_url(host, site, q, offset=ORACLE_PAGE * page))
            except HttpError as e:
                if e.code in (404, 400, 401, 403) and not out and page == 0 and q == WORKDAY_SEARCHES[0]:
                    raise
                break
            item = (data.get("items") or [{}])[0]
            reqs = item.get("requisitionList") or []
            total = int(item.get("TotalJobsCount") or 0)
            page_ids = tuple(str(j.get("Id") or "") for j in reqs)
            if not page_ids or page_ids in seen_pages:
                break                                      # empty page or API ignored the offset; duplicates across queries do not stop paging
            seen_pages.add(page_ids)
            for j in reqs:
                jid = str(j.get("Id") or "")
                if not jid or jid in seen:
                    continue
                seen.add(jid)
                extra = [x.get("Name") for x in (j.get("secondaryLocations") or []) if isinstance(x, dict) and x.get("Name")]
                loc = "; ".join([str(j.get("PrimaryLocation") or "")] + extra).strip("; ")
                job = {"id": f"oracle:{tenant}:{jid}", "title": j.get("Title") or "", "company": tenant, "location": loc,
                       "remote": bool(re.search(r"remote", loc + " " + str(j.get("WorkplaceType") or ""), re.I)),
                       "url": f"{base}/job/{jid}", "posted": str(j.get("PostedDate") or "")[:10], "description": ""}
                if want(job):
                    try:
                        job["description"] = _oracle_text((get(oracle_detail_url(host, site, jid)).get("items") or [{}])[0])
                    except Exception:
                        pass
                out.append(job)
            if ORACLE_PAGE * (page + 1) >= total:
                break
    return out


FETCH = {"greenhouse": greenhouse, "lever": lever, "ashby": ashby, "smartrecruiters": smartrecruiters, "workday": workday,
         "workable": workable, "breezy": breezy, "recruitee": recruitee, "teamtailor": teamtailor, "pinpoint": pinpoint,
         "rippling": rippling, "personio": personio, "oracle": oracle}
KINDS = tuple(FETCH)


def fetch_board(board, want, get=http):
    kind, _, slug = board.partition(":")
    jobs = FETCH[kind](slug, want, get)
    if not isinstance(jobs, Jobs):
        jobs = Jobs(jobs)
    return jobs


def peek(board, get=http):
    """Light check of a board for the registry: its jobs without descriptions. Workday: one search near New York."""
    kind, _, slug = board.partition(":")
    if kind == "workday":
        tenant, shard, site = slug.split("|")
        data = get(f"https://{tenant}.{shard}.myworkdayjobs.com/wday/cxs/{tenant}/{site}/jobs",
                   data={"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": "New York"}, tries=2)
        return Jobs({"title": j.get("title", ""), "location": j.get("locationsText", ""), "remote": "remote" in str(j.get("locationsText", "")).lower(),
                     "company": tenant} for j in data.get("jobPostings") or [])
    if kind == "rippling":
        return rippling(slug, lambda j: False, get, pages=3)
    if kind == "greenhouse":                         # the list without descriptions: a fraction of the bytes
        data = gh_get(slug, "/jobs", get)
        return Jobs({"title": j.get("title", ""), "location": (j.get("location") or {}).get("name", ""), "company": j.get("company_name") or slug,
                     "remote": "remote" in str((j.get("location") or {}).get("name", "")).lower()} for j in data.get("jobs") or [])
    return fetch_board(board, lambda j: False, get)


def still_open(job_url, get=http):
    """For jobs missing from a partial read: True (its page is up), False (gone), None (can't tell)."""
    u = str(job_url or "")
    m = re.match(r"(https://([a-z0-9-]+)\.(wd\d+)\.myworkdayjobs\.com)/(?:[a-z]{2}-[A-Za-z]{2}/)?([^/]+)(/job/.+)$", u)
    try:
        if m:
            get(f"{m.group(1)}/wday/cxs/{m.group(2)}/{m.group(4)}{m.group(5)}", tries=2)
            return True
        m = re.match(r"https://jobs\.smartrecruiters\.com/([^/]+)/(\d+)", u)
        if m:
            get(f"https://api.smartrecruiters.com/v1/companies/{m.group(1)}/postings/{m.group(2)}", tries=2)
            return True
        m = re.match(r"(https://([a-z0-9.-]+\.oraclecloud\.com))/hcmUI/CandidateExperience/[a-z]{2}(?:-[A-Z]{2})?/sites/([A-Za-z0-9_]+)/job/(\d+)", u, re.I)
        if m:                                          # found = open; an empty answer can't be told from a format change
            items = get(oracle_detail_url(m.group(2), m.group(3), m.group(4)), tries=2).get("items") or []
            return True if items and items[0].get("Id") else None
        m = re.match(r"https://ats\.rippling\.com/([^/]+)/jobs/([0-9a-f-]+)", u)
        if m:
            get(f"https://ats.rippling.com/api/v2/board/{m.group(1)}/jobs/{m.group(2)}", tries=2)
            return True
    except HttpError as e:
        return False if e.code in (404, 410) else None
    except Exception:
        return None
    return None


def probe(name, get=http):
    """Guesses a company's board from its name on Greenhouse, Lever, Ashby and SmartRecruiters. '' if none."""
    words = re.sub(r"[^a-z0-9 ]", "", str(name or "").lower().replace("&", " and ")).split()
    words = [w for w in words if w not in ("inc", "llc", "ltd", "corp", "corporation", "co", "company", "the", "group", "holdings")]
    if not words:
        return ""
    slugs = list(dict.fromkeys([ "".join(words), "-".join(words)] + (["".join(words[:-1])] if len(words) > 1 and words[-1] in ("health", "labs", "technologies", "financial", "capital", "media", "partners", "ai") else [])))
    for s in slugs:
        for kind, url, ok in (("greenhouse", f"https://boards-api.greenhouse.io/v1/boards/{s}/jobs", lambda d: isinstance(d, dict) and d.get("jobs") is not None),
                              ("lever", f"https://api.lever.co/v0/postings/{s}?mode=json&limit=1", lambda d: isinstance(d, list) and len(d) > 0),
                              ("ashby", f"https://api.ashbyhq.com/posting-api/job-board/{s}", lambda d: isinstance(d, dict) and len(d.get("jobs") or []) > 0)):
            try:
                if ok(get(url, tries=1)):
                    return f"{kind}:{s}"
            except Exception:
                pass
    # SmartRecruiters company IDs are usually the name in CamelCase ("BoschGroup"); an unknown one answers 200 with no jobs
    for s in dict.fromkeys(["".join(w.capitalize() for w in words), "".join(words)]):
        try:
            d = get(f"https://api.smartrecruiters.com/v1/companies/{s}/postings?limit=1", tries=1)
            if isinstance(d, dict) and int(d.get("totalFound") or 0) > 0:
                return f"smartrecruiters:{s}"
        except Exception:
            pass
    return ""
