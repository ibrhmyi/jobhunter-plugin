#!/usr/bin/env python3
"""Shortlist companies to research, fast, from the open YC directory of companies that are hiring.

  python3 scripts/discover.py                   # uses config.json "discover" settings
  python3 scripts/discover.py --limit 30 --roles # also look up each company's job board and matching roles
                                                # (in parallel; roles older than --days, default 90, are dropped
                                                # except internships, which are flagged "evergreen")
  python3 scripts/discover.py --where "san francisco" --tags "developer tools,infrastructure,ai" \
      --min-team 3 --max-team 150 --since 2023

Source: https://yc-oss.github.io/api/ (a public, regularly refreshed mirror of YC's company directory),
cached for a day in .cache/. Skips companies already in companies/ and ones named in feedback.md.
Prints JSON: name, website, yc_url, batch, team_size, location, tags, one_liner, score, and with --roles
the job board and up to 3 matching roles. This is a shortlist for research, not a verdict: the run still
checks fit, signal, location and people for each one.
"""
import datetime as dt, json, re, sys, time, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

SOURCE = "https://yc-oss.github.io/api/companies/hiring.json"
CACHE = build.ROOT / ".cache" / "yc_hiring.json"
SEASON = {"winter": 0, "spring": 1, "summer": 2, "fall": 3}


def fetch():
    if CACHE.exists() and time.time() - CACHE.stat().st_mtime < 86400:
        return json.loads(CACHE.read_text())
    req = urllib.request.Request(SOURCE, headers={"User-Agent": "Mozilla/5.0 (jobhunter)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    CACHE.parent.mkdir(exist_ok=True)
    CACHE.write_bytes(data)
    return json.loads(data)


def batch_year(batch):
    m = re.search(r"(\d{4})", batch or "")
    return int(m.group(1)) if m else 0


def batch_key(batch):
    m = re.match(r"(\w+)\s+(\d{4})", batch or "")
    return (int(m.group(2)), SEASON.get(m.group(1).lower(), 0)) if m else (0, 0)


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def main():
    d = build.CFG.get("discover", {})
    where = [w.strip().lower() for w in (arg("--where") or ",".join(d.get("where", []))).split(",") if w.strip()]
    tags = [t.strip().lower() for t in (arg("--tags") or ",".join(d.get("tags", []))).split(",") if t.strip()]
    min_team = int(arg("--min-team", d.get("min_team", 2)))
    max_team = int(arg("--max-team", d.get("max_team", 200)))
    since = int(arg("--since", d.get("since", 2021)))
    limit = int(arg("--limit", 25))

    have = {norm(c.get("company")) for c in build.load()} | {norm(c.get("slug")) for c in build.load()}
    fb = (build.ROOT / "feedback.md").read_text().lower() if (build.ROOT / "feedback.md").exists() else ""

    out = []
    for c in fetch():
        if c.get("status") not in (None, "Active") or not c.get("isHiring", True):
            continue
        loc = (c.get("all_locations") or "").lower()
        if where and not any(w in loc for w in where):
            continue
        size = c.get("team_size") or 0
        if size and not (min_team <= size <= max_team):
            continue
        if batch_year(c.get("batch")) < since:
            continue
        if norm(c.get("name")) in have or (c.get("name") and c["name"].lower() in fb):
            continue
        text = " ".join([*(c.get("tags") or []), *(c.get("industries") or []), c.get("one_liner") or "",
                         c.get("long_description") or ""]).lower()
        hits = [t for t in tags if re.search(rf"\b{re.escape(t)}\b", text)]
        if tags and not hits:
            continue
        # More matching tags, newer batch and a smaller team (more likely to answer) rank higher.
        score = len(hits) * 3 + (batch_year(c.get("batch")) - since) + (2 if size and size <= 40 else 0)
        out.append({"name": c.get("name"), "website": c.get("website"), "yc_url": c.get("url"),
                    "batch": c.get("batch"), "team_size": size, "location": c.get("all_locations"),
                    "tags": (c.get("tags") or [])[:6], "one_liner": c.get("one_liner"), "score": score,
                    "_key": batch_key(c.get("batch"))})
    out.sort(key=lambda x: (x["score"], x["_key"]), reverse=True)
    out = out[:limit]
    for x in out:
        x.pop("_key")

    if "--roles" in sys.argv:
        import signals
        from concurrent.futures import ThreadPoolExecutor
        kw = build.CFG.get("role_keywords") or []
        pats = [re.compile(rf"\b{re.escape(k)}(?:s|ship|ships)?\b", re.I) for k in kw]
        max_age = int(arg("--days", d.get("max_age_days", 90)))
        cutoff = (dt.date.today() - dt.timedelta(days=max_age)).isoformat()

        early = any(re.search(r"\b(intern|new grad|graduate|junior|entry)", k, re.I) for k in kw)

        def years(j):
            m = re.search(r"(\d+)\+?\s*year", str(j.get("min_experience") or ""))
            return int(m.group(1)) if m else 0

        def pick(jobs):
            """Exact matches first (internships, keyword titles), then fresh engineering seats; 3 at most."""
            fresh = lambda j: bool(j.get("posted")) and j["posted"] >= cutoff  # undated counts as not fresh
            exact = [dict(j, match="exact") for j in jobs if (j.get("type", "").lower() == "internship"
                     or any(p.search(j["title"]) for p in pats))]
            is_intern = lambda j: j.get("type", "").lower() == "internship" or re.search(r"\bintern", j["title"], re.I)
            kept = []
            for j in exact:
                if fresh(j):
                    kept.append(j)
                elif is_intern(j):
                    kept.append(dict(j, evergreen=True))  # internship posts are often left open all year
            # Early-career targets (intern / new grad): a "3+ years" seat is still a hiring signal, but not
            # a match, so it's demoted to related and listed after seats they could actually get.
            senior = lambda j: early and years(j) >= 3
            exact, demoted = [j for j in kept if not senior(j)], [dict(j, match="related") for j in kept if senior(j)]
            related = demoted + [dict(j, match="related") for j in jobs if fresh(j) and RELATED.search(j["title"])
                                 and j["title"] not in {e["title"] for e in kept}]
            related.sort(key=lambda j: j.get("posted") or "", reverse=True)
            related.sort(key=senior)
            keep = ("title", "posted", "posted_approx", "visa", "url", "match", "evergreen", "type", "min_experience")
            return [{k: j[k] for k in keep if k in j} for j in (exact + related)[:3]]

        def lookup(x):
            slug = (x.get("yc_url") or "").rstrip("/").split("/")[-1]
            try:
                info = signals.yc(slug) if slug else None
            except (OSError, ValueError):
                info = None
            if info:
                x["founders"] = [{"name": f["name"], "title": f["title"], "linkedin": f["linkedin"]} for f in info["founders"]]
                x["roles"], x["open_roles"], x["board"] = pick(info["jobs"]), len(info["jobs"]), {"ats": "yc", "token": slug}
                if x["roles"]:
                    return x
            board = signals.find(x["website"] or x["name"]) if (x.get("website") or x.get("name")) else None
            if board:
                try:
                    roles = signals.roles(board["ats"], board["token"])
                    x["board"], x["open_roles"] = board, len(roles)
                    x["roles"] = pick([dict(r, type="") for r in roles])
                except (OSError, ValueError):
                    pass
            x.setdefault("roles", [])
            return x

        RELATED = signals.RELATED
        with ThreadPoolExecutor(max_workers=8) as pool:
            out = list(pool.map(lookup, out))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
