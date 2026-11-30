#!/usr/bin/env python3
"""Find open roles on a company's public job board, so outreach can point at a real, recent opening.

  python3 scripts/signals.py detect https://acme.com/careers
      -> {"ats": "greenhouse", "token": "acme"}  (or null if no known board is linked)
  python3 scripts/signals.py find acme.com
      -> tries the boards directly with slugs made from the name or domain
  python3 scripts/signals.py roles greenhouse acme [--keywords "intern,software"] [--days 60] [--related "engineer"]
      -> JSON list of matching roles, newest first: title, location, url, posted (YYYY-MM-DD or ""),
         match ("exact" = a keyword matched; "related" = only a --related word matched, used when
         nothing exact is open: startups rarely post internships, but hiring engineers means budget)
  python3 scripts/signals.py yc <yc-slug>
      -> founders (real LinkedIn URLs, bios), company facts and open jobs with type, posted date, salary and
         visa policy ("Will sponsor" / "US citizen/visa only") from the company's YC page. Best source for
         YC startups, which often post only there.
  python3 scripts/signals.py emails <url>
      -> every email address on a page, including mailto links and Cloudflare-hidden ones (contact,
         team, about, careers and launch pages are good places to try)
  python3 scripts/signals.py board greenhouse acme
      -> {"name": ..., "jobs": N} to confirm a board found by `find` really is this company's

Supports Greenhouse, Lever, Ashby and Dover boards (for Dover, the token can be the careers page URL:
Dover boards often list nothing publicly, so the job links on the company's page are read instead). Keywords default to config.json "role_keywords".
Prints JSON only; exits 0 with [] when the board has nothing that matches.
"""
import datetime as dt, json, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (jobhunter)"}
BOARD_PATTERNS = [
    ("greenhouse", r"(?:boards|job-boards)(?:\.eu)?\.greenhouse\.io/(?:embed/job_board\?for=)?([A-Za-z0-9_-]+)"),
    ("lever", r"jobs\.(?:eu\.)?lever\.co/([A-Za-z0-9_.-]+)"),
    ("ashby", r"jobs\.ashbyhq\.com/([A-Za-z0-9_.%-]+)"),
    ("dover", r"(?:app|jobs)\.dover\.com/(?:apply/)?([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"),
]
UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
DOVER = "https://app.dover.com/api/v1"
SKIP_TOKENS = {"embed", "js", "v1", "api"}


def get(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")
    except urllib.error.URLError as e:
        # Python from python.org on a Mac often lacks certificates; curl uses the system's.
        if "CERTIFICATE" not in str(e).upper():
            raise
        import subprocess
        out = subprocess.run(["curl", "-sL", "--max-time", str(timeout), "-A", UA["User-Agent"], url],
                             capture_output=True, timeout=timeout + 5)
        if out.returncode != 0:
            raise
        return out.stdout.decode("utf-8", "replace")


def detect(url):
    try:
        page = get(url)
    except OSError:
        return None
    for ats, pat in BOARD_PATTERNS:
        for m in re.finditer(pat, page):
            if m.group(1).lower() not in SKIP_TOKENS:
                if ats == "dover":  # Dover boards often list nothing publicly; the careers page links each job
                    return {"ats": ats, "token": url}
                return {"ats": ats, "token": m.group(1)}
    return None


def _ago_to_date(ago):
    """YC shows '24 days', 'about 1 month', 'over 1 year': an approximate YYYY-MM-DD.
    'over N years' is pushed back half a year so it never looks fresher than it is."""
    m = re.search(r"(\d+)\s+(day|week|month|year)", ago or "")
    if not m:
        return ""
    days = int(m.group(1)) * {"day": 1, "week": 7, "month": 30, "year": 365}[m.group(2)]
    if "over" in (ago or ""):
        days += 182 if m.group(2) == "year" else 15
    return (dt.date.today() - dt.timedelta(days=days)).isoformat()


# Titles that mean "an engineering seat", for when nothing matches the person's keywords exactly.
RELATED = re.compile(r"\b(engineer\w*|developer|technical staff|techincal staff|swe|scientist|researcher|research)\b", re.I)


def page_emails(url):
    """Every email on a page: mailto links, plain text, and Cloudflare-hidden addresses (data-cfemail)."""
    import html as _html
    page = get(url)
    found = set()
    def cf(hexs):
        try:
            key = int(hexs[:2], 16)
            return "".join(chr(int(hexs[i:i + 2], 16) ^ key) for i in range(2, len(hexs), 2))
        except ValueError:
            return ""
    for h in re.findall(r'data-cfemail="([0-9a-fA-F]+)"', page) + re.findall(r"/cdn-cgi/l/email-protection#([0-9a-fA-F]+)", page):
        found.add(cf(h))
    text = _html.unescape(page)
    # Pages that embed JSON escape < and > as \u003c / \u003e; undo that so it can't glue onto addresses.
    text = re.sub(r"\\u00([0-9a-fA-F]{2})", lambda m: chr(int(m.group(1), 16)), text)
    found |= {urllib.parse.unquote(m) for m in re.findall(r"mailto:([^\"'?>\s<]+)", text)}
    found |= set(re.findall(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,24}\b", text))
    valid = re.compile(r"[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,24}")
    junk = ("example.com", "sentry", "wixpress", ".png", ".jpg", ".svg", ".webp", "@2x", "domain.com", "email.com")
    clean = {e.strip().strip(".,;:)(<>[]'\"").lower() for e in found}
    return sorted(e for e in clean if valid.fullmatch(e) and not any(j in e for j in junk))


def yc(slug):
    """A YC company page: founders (with real LinkedIn URLs and bios), company facts and open jobs."""
    import html as _html
    page = get(f"https://www.ycombinator.com/companies/{slug}/jobs")
    m = re.search(r'data-page="([^"]+)"', page)
    if not m:
        raise ValueError("no YC company data on that page")
    props = json.loads(_html.unescape(m.group(1))).get("props", {})
    c = props.get("company") or {}
    return {
        "company": {k: c.get(k) for k in ("name", "website", "location", "team_size", "batch_name",
                                          "year_founded", "linkedin_url", "one_liner")},
        "yc_url": f"https://www.ycombinator.com/companies/{slug}",
        "founders": [{"name": f.get("full_name"), "title": f.get("title") or "Co-founder",
                      "linkedin": f.get("linkedin_url") or "", "twitter": f.get("twitter_url") or "",
                      "bio": f.get("founder_bio") or ""} for f in c.get("founders") or []],
        "jobs": [{"title": j.get("title", ""), "type": j.get("type", ""), "location": j.get("location", ""),
                  "url": f"https://www.ycombinator.com{j.get('url', '')}", "posted": _ago_to_date(j.get("createdAt")),
                  "posted_ago": j.get("createdAt", ""), "posted_approx": bool(re.search(r"about|over|almost", j.get("createdAt", ""))), "visa": j.get("visa", ""), "salary": j.get("salaryRange", ""),
                  "min_experience": j.get("minExperience", "")} for j in props.get("jobPostings") or []],
    }


def find(name_or_domain):
    """Careers pages are often JavaScript, so also try the boards directly with slugs made from the name."""
    base = re.sub(r"^https?://(www\.)?", "", name_or_domain.strip().lower()).split("/")[0]
    stem = base.split(".")[0] if "." in base else base
    slugs = list(dict.fromkeys([stem, re.sub(r"[^a-z0-9]", "", stem), stem.replace(" ", "-"), base.replace(".", "")]))
    for slug in [s for s in slugs if s]:
        for ats in ("greenhouse", "ashby", "lever"):
            try:
                if roles(ats, slug) is not None:
                    return {"ats": ats, "token": slug}
            except (OSError, ValueError):
                continue
    return None


def _day(value):
    if not value:
        return ""
    if isinstance(value, (int, float)):  # Lever: milliseconds
        return dt.datetime.fromtimestamp(value / 1000, dt.timezone.utc).date().isoformat()
    return str(value)[:10]


def roles(ats, token):
    if ats == "greenhouse":
        data = json.loads(get(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs"))
        return [{"title": j.get("title", ""), "location": (j.get("location") or {}).get("name", ""),
                 "url": j.get("absolute_url", ""), "posted": _day(j.get("first_published") or j.get("updated_at"))}
                for j in data.get("jobs", [])]
    if ats == "lever":
        data = json.loads(get(f"https://api.lever.co/v0/postings/{token}?mode=json"))
        return [{"title": j.get("text", ""), "location": (j.get("categories") or {}).get("location", ""),
                 "url": j.get("hostedUrl", ""), "posted": _day(j.get("createdAt"))} for j in data]
    if ats == "ashby":
        data = json.loads(get(f"https://api.ashbyhq.com/posting-api/job-board/{token}"))
        return [{"title": j.get("title", ""), "location": j.get("location", ""),
                 "url": j.get("jobUrl", ""), "posted": _day(j.get("publishedAt"))} for j in data.get("jobs", [])]
    if ats == "dover":
        return dover_roles(token)
    raise ValueError(f"unknown board type {ats}")


def dover_roles(token):
    """Dover: token is the client id or a careers page that links to Dover jobs. Each job's own record
    gives its title, posting date, location and visa support."""
    ids, client = [], token
    if token.startswith("http"):
        page = get(token)
        pairs = re.findall(rf"(?:app|jobs)\.dover\.com/(?:apply/)?({UUID})/({UUID})", page)
        ids = [j for _, j in pairs]
        client = pairs[0][0] if pairs else (re.findall(rf"dover\.com/(?:apply/)?({UUID})", page) or [""])[0]
    if client:
        try:
            listed = json.loads(get(f"{DOVER}/careers-page/{client}/jobs?limit=100")).get("results") or []
            ids += [r["id"] for r in listed if isinstance(r, dict) and r.get("id")]
        except (OSError, ValueError):
            pass
    out = []
    for jid in dict.fromkeys(ids):
        try:
            j = json.loads(get(f"{DOVER}/inbound/application-portal-job/{jid}"))
        except (OSError, ValueError):
            continue
        if j.get("active") is False or j.get("is_private"):
            continue
        locs = [l.get("name", "") for l in j.get("locations") or [] if l.get("name")]
        out.append({"title": j.get("title", ""), "location": "; ".join(locs),
                    "workplace": (j.get("workplace_type") or "").lower(),
                    "url": f"https://app.dover.com/apply/{j.get('client_id') or client}/{jid}",
                    "posted": _day(j.get("created")),
                    "visa": "Will sponsor" if j.get("visa_support") else "No sponsorship listed"})
    if token.startswith("http") and not out and not client:
        raise ValueError("no Dover job links on that page")
    return out


def keywords_default():
    try:
        cfg = json.loads((Path(__file__).resolve().parent.parent / "config.json").read_text())
        return cfg.get("role_keywords") or []
    except (OSError, ValueError):
        return []


def main():
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] == "detect":
        print(json.dumps(detect(a[1]) or find(a[1])))
        return
    if len(a) >= 2 and a[0] == "emails":
        try:
            print(json.dumps(page_emails(a[1])))
        except OSError as e:
            print(json.dumps({"error": str(e)}))
            sys.exit(1)
        return
    if len(a) >= 2 and a[0] == "yc":
        try:
            print(json.dumps(yc(a[1].rstrip("/").split("/")[-1]), indent=1))
        except (OSError, ValueError) as e:
            print(json.dumps({"error": str(e)}))
            sys.exit(1)
        return
    if len(a) >= 3 and a[0] == "board":
        try:
            jobs = roles(a[1], a[2])
            name = ""
            if a[1] == "greenhouse":
                name = json.loads(get(f"https://boards-api.greenhouse.io/v1/boards/{a[2]}")).get("name", "")
            elif a[1] == "dover" and jobs:
                client = jobs[0]["url"].rstrip("/").split("/")[-2]
                name = json.loads(get(f"{DOVER}/careers-page/{client}")).get("name", "")
            sample = sorted({urllib.parse.urlparse(j["url"]).netloc for j in jobs if j.get("url")})[:3]
            print(json.dumps({"name": name, "jobs": len(jobs), "job_hosts": sample,
                              "sample_titles": [j["title"] for j in jobs[:5]]}, indent=1))
        except (OSError, ValueError) as e:
            print(json.dumps({"error": str(e)}))
        return
    if len(a) >= 2 and a[0] == "find":
        print(json.dumps(find(" ".join(a[1:]))))
        return
    if len(a) >= 3 and a[0] == "roles":
        kw = keywords_default()
        if "--keywords" in a:
            kw = [k.strip() for k in a[a.index("--keywords") + 1].split(",") if k.strip()]
        days = int(a[a.index("--days") + 1]) if "--days" in a else 0
        try:
            found = roles(a[1], a[2])
        except (OSError, ValueError) as e:
            print(json.dumps({"error": str(e)}))
            sys.exit(1)
        def matching(words):
            # Whole words (plus -s / -ship), so "intern" finds Internship but not International.
            pats = [re.compile(rf"\b{re.escape(k)}(?:s|ship|ships)?\b", re.I) for k in words]
            return [r for r in found if any(p.search(r["title"]) for p in pats)]
        related = [k.strip() for k in a[a.index("--related") + 1].split(",")] if "--related" in a else []
        if kw:
            exact = matching(kw)
            if exact or not related:
                found = [dict(r, match="exact") for r in exact]
            else:
                found = [dict(r, match="related") for r in matching(related)]
        if days:
            cutoff = (dt.date.today() - dt.timedelta(days=days)).isoformat()
            found = [r for r in found if not r["posted"] or r["posted"] >= cutoff]
        found.sort(key=lambda r: r["posted"], reverse=True)
        print(json.dumps(found[:25], indent=1))
        return
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()
