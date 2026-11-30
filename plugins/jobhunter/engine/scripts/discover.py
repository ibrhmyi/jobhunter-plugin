#!/usr/bin/env python3
"""Shortlist companies to research, fast, from the open YC directory of companies that are hiring.

  python3 scripts/discover.py                   # uses config.json "discover" settings
  python3 scripts/discover.py --limit 30 --roles # also look up each company's job board and matching roles
  python3 scripts/discover.py --where "san francisco" --tags "developer tools,infrastructure,ai" \
      --min-team 3 --max-team 150 --since 2023

Source: https://yc-oss.github.io/api/ (a public, regularly refreshed mirror of YC's company directory),
cached for a day in .cache/. Skips companies already in companies/ and ones named in feedback.md.
Prints JSON: name, website, yc_url, batch, team_size, location, tags, one_liner, score, and with --roles
the job board and up to 3 matching roles. This is a shortlist for research, not a verdict: the run still
checks fit, signal, location and people for each one.
"""
import json, re, sys, time, urllib.request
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
        kw = build.CFG.get("role_keywords") or []
        for x in out:
            slug = (x.get("yc_url") or "").rstrip("/").split("/")[-1]
            try:
                info = signals.yc(slug) if slug else None
            except (OSError, ValueError):
                info = None
            if info:
                x["founders"] = [{"name": f["name"], "title": f["title"], "linkedin": f["linkedin"]} for f in info["founders"]]
                jobs = info["jobs"]
                pats = [re.compile(rf"\b{re.escape(k)}(?:s|ship|ships)?\b", re.I) for k in kw]
                exact = [j for j in jobs if j["type"].lower() == "internship" or any(p.search(j["title"]) for p in pats)]
                related = [j for j in jobs if re.search(r"\b(engineer|developer)\b", j["title"], re.I)]
                pick = exact or related
                x["roles"] = [{"title": j["title"], "posted": j["posted"], "visa": j["visa"], "url": j["url"],
                               "match": "exact" if exact else "related"} for j in pick[:3]]
                x["open_roles"] = len(jobs)
                x["board"] = {"ats": "yc", "token": slug}
                if x["roles"]:
                    continue
            board = signals.find(x["website"] or x["name"]) if (x["website"] or x["name"]) else None
            x["board"] = board
            if board:
                try:
                    roles = signals.roles(board["ats"], board["token"])
                    pats = [re.compile(rf"\b{re.escape(k)}(?:s|ship|ships)?\b", re.I) for k in kw]
                    exact = [r for r in roles if any(p.search(r["title"]) for p in pats)]
                    related = [r for r in roles if re.search(r"\b(engineer|developer)\b", r["title"], re.I)]
                    pick = exact or related
                    x["roles"] = [dict(r, match="exact" if exact else "related") for r in pick[:3]]
                    x["open_roles"] = len(roles)
                except (OSError, ValueError):
                    x["roles"] = []
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
