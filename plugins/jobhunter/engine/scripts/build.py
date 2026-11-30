#!/usr/bin/env python3
"""jobhunter build: company files -> pipeline.csv, today.md and (optionally) /for pages.

  python3 scripts/build.py            # record ticks in today.md, then rebuild everything
  python3 scripts/build.py --check    # validate company files only
  python3 scripts/build.py mark <slug> SEND|FOLLOWUP|REPLIED|CLOSE|SKIP|REWRITE|UNDO ["note"]
                                      # record something by hand (e.g. a reply found in Gmail)
  python3 scripts/build.py stats      # reply rate by angle, for choosing what to write next
  python3 scripts/build.py upgrade    # add settings that newer versions introduced (keeps every value)

Run from anywhere; it works on the workspace this script lives in.
Each company is companies/<slug>.json.
Statuses: research -> ready -> sent -> replied | closed; ready can also go to skipped (with a reason) or
rewrite (with a note for the next run).
Settings live in config.json (see templates/config.example.json).
"""
import csv, datetime as dt, html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPANIES = ROOT / "companies"
TODAY = dt.date.today()
REQUIRED = ["slug", "company", "website", "hq", "stage", "sources", "contacts", "email", "linkedin_note"]


def config():
    c = json.loads((ROOT / "config.json").read_text())
    c.setdefault("goal", 100)
    c.setdefault("followup_days", [4, 10])
    c.setdefault("pages", {"enabled": False})
    return c


CFG = config()


def page_url(slug):
    p = CFG["pages"]
    return f"{p['base_url'].rstrip('/')}/{slug}/" if p.get("enabled") and p.get("base_url") else ""


def load():
    COMPANIES.mkdir(exist_ok=True)
    out = []
    for p in sorted(COMPANIES.glob("*.json")):
        c = json.loads(p.read_text())
        c["_path"] = p
        out.append(c)
    return out


def save(c):
    p = c.pop("_path")
    p.write_text(json.dumps(c, indent=2, ensure_ascii=False) + "\n")
    c["_path"] = p


BANNED = ["hope this finds you", "i'm passionate", "i am passionate", "i came across", "pick your brain",
          "synergy", "rockstar", "ninja", "circle back", "touch base", "i'm reaching out", "i am reaching out",
          "dream company", "huge fan"]
DELIV_RANK = {"verified": 0, "likely": 1, "unverified": 2, "invalid": 4}


def queue_order(c):
    """Best first, the same order as the app: follow-ups due, surest email, freshest hook."""
    first = (c.get("contacts") or [{}])[0]
    posted = (c.get("signal") or {}).get("posted") or "0000-00-00"
    return (0 if followup_due(c) else 1, DELIV_RANK.get(first.get("deliverability"), 3),
            "".join(chr(255 - ord(ch)) for ch in posted), c.get("company", ""))


def problems(c):
    errs = [f"missing {k}" for k in REQUIRED if not c.get(k)]
    if CFG["pages"].get("enabled") and not c.get("page"):
        errs.append("missing page")
    if c.get("slug") and c["_path"].stem != c["slug"]:
        errs.append("file name must match slug")
    words = len((c.get("email") or {}).get("body", "").split())
    if c.get("status") == "ready" and not 90 <= words <= 130:
        errs.append(f"email is {words} words (keep it 90-130)")
    if c.get("status") == "ready":
        texts = [(c.get("email") or {}).get("body", ""), (c.get("email") or {}).get("subject", ""),
                 c.get("linkedin_note", ""), *c.get("followups", [])]
        hits = sorted({b for t in texts for b in BANNED if b in t.lower()})
        if any("!" in t for t in texts):
            hits.append("exclamation mark")
        if hits:
            errs.append("banned phrasing: " + ", ".join(hits))
    if len(c.get("linkedin_note", "")) > 300:
        errs.append("LinkedIn note over 300 characters")
    if re.search(r"TODO|TBD|lorem|\[\[", json.dumps({k: v for k, v in c.items() if k != "_path"}, ensure_ascii=False)):
        errs.append("placeholder text left in")
    first = (c.get("contacts") or [{}])[0]
    if c.get("status") == "ready" and first.get("deliverability") == "invalid":
        errs.append(f"{first.get('name')}'s email can't receive mail: find another address or contact")
    for p in c.get("contacts", []):
        if p.get("email_confidence") not in ("verified", "guess", "unknown"):
            errs.append(f"{p.get('name')}: email_confidence must be verified/guess/unknown")
    return errs


# ---------- recording what the person did ----------
TICK = re.compile(r"^- \[[xX]\] (SEND|FOLLOWUP|REPLIED|CLOSE) ([a-z0-9-]+)")


def apply_ticks(companies):
    f = ROOT / "today.md"
    if not f.exists():
        return []
    by_slug = {c["slug"]: c for c in companies}
    done = []
    for line in f.read_text().splitlines():
        m = TICK.match(line.strip())
        if m and m.group(2) in by_slug and apply_action(by_slug[m.group(2)], m.group(1)):
            done.append(f"{m.group(1)} {m.group(2)}")
    return done


def followup_due(c):
    days = CFG["followup_days"]
    if c.get("status") != "sent" or not c.get("sent_on"):
        return None
    n = len(c.get("followups_sent", []))
    if n >= len(days):
        return None
    due = dt.date.fromisoformat(c["sent_on"]) + dt.timedelta(days=days[n])
    return (n, due) if due <= TODAY else None


FEEDBACK = ROOT / "feedback.md"
EDITABLE = {"subject", "body", "linkedin_note", "followup1", "followup2"}


def note_feedback(line):
    """feedback.md is what the person has told jobhunter; every run reads it."""
    head = "# What I've told jobhunter\n\nEvery run reads this. Edit freely.\n\n"
    text = FEEDBACK.read_text() if FEEDBACK.exists() else head
    FEEDBACK.write_text(text + f"- {TODAY.isoformat()}: {line}\n")


def edit_field(c, field, value):
    """The person rewrote part of a message in the app. Their words win; runs won't overwrite them."""
    if field not in EDITABLE or not isinstance(value, str):
        return False
    value = value.strip()
    if field == "subject":
        c.setdefault("email", {})["subject"] = value
    elif field == "body":
        c.setdefault("email", {})["body"] = value
    elif field == "linkedin_note":
        c["linkedin_note"] = value
    else:
        fu = c.setdefault("followups", ["", ""])
        while len(fu) < 2:
            fu.append("")
        fu[int(field[-1]) - 1] = value
    c["edited_by_person"] = True
    save(c)
    return True


def apply_action(c, kind, note=""):
    """Record one thing the person did (today.md or the app). Saves; returns True if it applied."""
    today = TODAY.isoformat()
    note = (note or "").strip()[:500]
    if kind == "SKIP" and c.get("status") in ("ready", "research", "rewrite"):
        c["status"], c["skip_reason"] = "skipped", note
        note_feedback(f"Skipped {c['company']}" + (f": {note}" if note else ""))
    elif kind == "REWRITE" and c.get("status") in ("ready", "research"):
        c["status"], c["rewrite_note"] = "rewrite", note
        note_feedback(f"Asked to rewrite {c['company']}" + (f": {note}" if note else ""))
    elif kind == "UNDO" and c.get("status") in ("skipped", "rewrite"):
        c.pop("skip_reason", None)
        c["status"] = "ready"
    elif kind == "SEND" and c.get("status") == "ready":
        c["status"], c["sent_on"] = "sent", today
    elif kind == "FOLLOWUP" and followup_due(c):
        c.setdefault("followups_sent", []).append(today)
    elif kind == "REPLIED" and c.get("status") in ("sent", "ready"):
        c["status"], c["replied_on"] = "replied", today
    elif kind == "CLOSE":
        c["status"] = "closed"
    elif kind == "UNDO" and c.get("status") in ("sent", "replied", "closed"):
        for k in ("sent_on", "replied_on", "followups_sent"):
            c.pop(k, None)
        c["status"] = "ready"
    else:
        return False
    save(c)
    return True


# ---------- /for/<slug> pages (optional) ----------
def esc(s):
    return html.escape(s or "", quote=True)


def render_page(c):
    out_dir = Path(CFG["pages"]["output_dir"]).expanduser()
    tpl = (ROOT / "templates" / "page.html").read_text()
    pg = c["page"]
    first = c["contacts"][0]["name"].split()[0]
    links = [("Email me", f"mailto:{CFG['email']}?subject=" + f"Re: {c['email']['subject']}".replace(" ", "%20"))]
    for label, key in (("Website", "website"), ("Resume", "resume_url"), ("LinkedIn", "linkedin")):
        if CFG.get(key):
            links.append((label, CFG[key]))
    fill = {
        "NAME": esc(CFG["name"]),
        "COMPANY": esc(c["company"]),
        "FIRST": esc(first),
        "WHY": esc(pg["why"]),
        "BRING": "\n".join(f"        <li>{esc(b)}</li>" for b in pg["bring"]),
        "IDEA_TITLE": esc(pg["first_project_title"]),
        "IDEA": "\n".join(f"      <p>{esc(p)}</p>" for p in pg["first_project"]),
        "ASK": esc(CFG.get("ask_blurb", "")),
        "LINKS": "\n".join(f'        <a href="{esc(u)}" target="_blank" rel="noreferrer">{esc(l)}</a>' for l, u in links),
    }
    for k, v in fill.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    out = out_dir / c["slug"] / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(tpl)


# ---------- pipeline.csv + today.md ----------
def write_pipeline(companies):
    cols = ["slug", "company", "status", "stage", "hq", "contact", "title", "email", "deliverability",
            "linkedin", "page", "sent_on", "followups_sent", "replied_on", "website"]
    with open(ROOT / "pipeline.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for c in companies:
            p = (c.get("contacts") or [{}])[0]
            w.writerow([c["slug"], c["company"], c.get("status", "research"), c.get("stage", ""), c.get("hq", ""),
                        p.get("name", ""), p.get("title", ""), p.get("email", ""),
                        p.get("deliverability") or p.get("email_confidence", ""),
                        p.get("linkedin", ""), page_url(c["slug"]), c.get("sent_on", ""),
                        len(c.get("followups_sent", [])), c.get("replied_on", ""), c.get("website", "")])


def block(text):
    return "```\n" + (text or "").strip() + "\n```"


def write_today(companies):
    ready = sorted([c for c in companies if c.get("status") == "ready"], key=queue_order)
    due = [(c, *followup_due(c)) for c in sorted(companies, key=queue_order) if followup_due(c)]
    n = lambda s: sum(1 for c in companies if c.get("status", "research") == s)
    contacted = n("sent") + n("replied") + n("closed")
    L = [f"# jobhunter: {TODAY:%A %d %B %Y}", "",
         f"**{contacted} / {CFG['goal']} contacted** · {n('replied')} replied · {n('ready')} ready to send · "
         f"{len(due)} follow-ups due", "",
         "Send each one yourself, then tick its box (`- [x]`) or use the app (`/jobhunter:app`).",
         "Ordered best first: follow-ups due, then the surest email address, then the freshest reason to write.", ""]
    if due:
        L += ["## Follow-ups due", ""]
        for c, i, d in due:
            p = c["contacts"][0]
            text = c.get("followups", [])[i] if len(c.get("followups", [])) > i else ""
            L += [f"- [ ] FOLLOWUP {c['slug']}: {c['company']}, follow-up {i + 1} to {p['name']} ({p.get('email', '')})",
                  "", block(text or "(write a one-line follow-up with a new detail)"), ""]
    if ready:
        L += ["## Send today", ""]
    for c in ready:
        page = page_url(c["slug"])
        L += [f"### {c['company']}", "", f"{c.get('one_liner', '')}  ",
              f"Stage: {c['stage']} · HQ: {c['hq']} · [site]({c['website']})" + (f" · page: {page}" if page else ""), ""]
        for p in c["contacts"]:
            L.append(f"- **{p['name']}**, {p['title']}: `{p.get('email') or 'no email found'}` "
                     f"({p.get('deliverability') or p.get('email_confidence', 'unknown')}"
                     f"{': ' + p['deliverability_note'] if p.get('deliverability_note') else ''}) · [LinkedIn]({p['linkedin']})")
        if c.get("signal"):
            sg = c["signal"]
            L.append(f"- Hook: {sg.get('title', '')}" + (f" ({sg['posted']})" if sg.get("posted") else "") +
                     (f" · {sg['url']}" if sg.get("url") else ""))
        L += ["", f"**Subject:** {c['email']['subject']}", "", block(c["email"]["body"]), "",
              "**LinkedIn note:**", "", block(c["linkedin_note"]), "",
              f"- [ ] SEND {c['slug']}", f"- [ ] REPLIED {c['slug']}", ""]
    waiting = [c for c in companies if c.get("status") == "sent" and not followup_due(c)]
    if waiting:
        L += ["## Waiting on reply", ""] + [f"- [ ] REPLIED {c['slug']}: {c['company']} (sent {c['sent_on']})" for c in waiting] + [""]
    (ROOT / "today.md").write_text("\n".join(L))


def stats(companies):
    """Reply rate by angle (the kind of hook an email led with), once there's something to learn from."""
    out = {}
    for c in companies:
        if c.get("status") not in ("sent", "replied", "closed"):
            continue
        a = c.get("angle") or "unlabeled"
        row = out.setdefault(a, {"sent": 0, "replied": 0})
        row["sent"] += 1
        row["replied"] += c.get("status") == "replied"
    for row in out.values():
        row["reply_rate"] = round(row["replied"] / row["sent"], 2) if row["sent"] else 0
    return out


def upgrade_config():
    """Add keys from templates/config.example.json that this config lacks, at any depth. Never overwrites."""
    example = json.loads((ROOT / "templates" / "config.example.json").read_text())
    cfg = json.loads((ROOT / "config.json").read_text())
    added = []

    def merge(dst, src, path=""):
        for k, v in src.items():
            if k not in dst:
                dst[k] = v
                added.append(path + k)
            elif isinstance(v, dict) and isinstance(dst[k], dict):
                merge(dst[k], v, path + k + ".")
    merge(cfg, example)
    if added:
        (ROOT / "config.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    return added


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "upgrade":
        added = upgrade_config()
        print("added settings: " + ", ".join(added) if added else "settings up to date")
        return
    if len(sys.argv) >= 4 and sys.argv[1] == "mark":
        by = {c["slug"]: c for c in load()}
        c = by.get(sys.argv[2])
        if not c:
            sys.exit(f"no company {sys.argv[2]}")
        kind = sys.argv[3].upper()
        ok = apply_action(c, kind, sys.argv[4] if len(sys.argv) > 4 else "")
        if not ok:
            print(f"nothing to change ({c['company']} is {c.get('status', 'research')})")
        else:
            msg = f"recorded: {c['company']} is now {c.get('status')}"
            days = CFG["followup_days"]
            n = len(c.get("followups_sent", []))
            if c.get("status") == "sent" and n < len(days):
                due = dt.date.fromisoformat(c["sent_on"]) + dt.timedelta(days=days[n])
                msg += f"; follow-up {n + 1} due {due:%a %b %d} if no reply"
            print(msg)
        companies = load()
        write_pipeline(companies)
        write_today(companies)
        return
    if len(sys.argv) >= 2 and sys.argv[1] == "stats":
        print(json.dumps(stats(load()), indent=1))
        return
    companies = load()
    bad = {c["_path"].name: problems(c) for c in companies}
    bad = {k: v for k, v in bad.items() if v}
    for name, errs in bad.items():
        print(f"✗ {name}: " + "; ".join(errs))
    if "--check" in sys.argv:
        sys.exit(1 if bad else 0)
    for d in apply_ticks(companies):
        print("recorded", d)
    if CFG["pages"].get("enabled"):
        for c in companies:
            if c.get("status") in ("ready", "sent", "replied") and c["_path"].name not in bad:
                render_page(c)
    write_pipeline(companies)
    write_today(companies)
    print(f"{len(companies)} companies · today.md written" + (" · pages built" if CFG["pages"].get("enabled") else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
