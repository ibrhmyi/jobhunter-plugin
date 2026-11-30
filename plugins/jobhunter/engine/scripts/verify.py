#!/usr/bin/env python3
"""Check every contact's email before anyone sends it, so guesses don't bounce and hurt the Gmail account.

  python3 scripts/verify.py             # check contacts that haven't been checked (or changed)
  python3 scripts/verify.py --all       # re-check everyone
  python3 scripts/verify.py acme        # one company

For each contact it sets "deliverability" and "deliverability_note":
  verified    the address was published (email_confidence "verified") and the domain takes mail
  likely      it follows the pattern of addresses this company has published (company "known_emails")
  unverified  a plain guess at a domain that takes mail: may bounce
  invalid     the domain doesn't accept email at all: don't send
With "hunter_api_key" in config.json, Hunter's verifier result overrides these.
Domains are looked up with `dig` (or DNS-over-HTTPS if dig is missing) and cached in .cache/mx.json.
"""
import json, re, shutil, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

CACHE = build.ROOT / ".cache" / "mx.json"
GENERIC = {"contact", "hello", "hi", "info", "team", "support", "jobs", "careers", "hiring", "founders", "press", "sales"}


def _cache():
    try:
        return json.loads(CACHE.read_text())
    except (OSError, ValueError):
        return {}


def has_mx(domain, cache):
    if domain in cache:
        return cache[domain]
    ok = None
    if shutil.which("dig"):
        try:
            out = subprocess.run(["dig", "+short", "+time=3", "+tries=1", "MX", domain],
                                 capture_output=True, text=True, timeout=8).stdout.strip()
            if not out:  # no MX: mail falls back to the A record
                out = subprocess.run(["dig", "+short", "+time=3", "+tries=1", "A", domain],
                                     capture_output=True, text=True, timeout=8).stdout.strip()
            ok = bool(out) and "timed out" not in out
        except (subprocess.SubprocessError, OSError):
            ok = None
    if ok is None:
        try:
            q = urllib.parse.urlencode({"name": domain, "type": "MX"})
            req = urllib.request.Request(f"https://cloudflare-dns.com/dns-query?{q}",
                                         headers={"Accept": "application/dns-json"})
            with urllib.request.urlopen(req, timeout=8) as r:
                ok = bool(json.load(r).get("Answer"))
        except (OSError, ValueError):
            return None  # unknown: don't cache, don't judge
    cache[domain] = ok
    return ok


def split_name(name):
    parts = [re.sub(r"[^a-z]", "", p.lower()) for p in name.split()]
    parts = [p for p in parts if p]
    return (parts[0], parts[-1]) if len(parts) >= 2 else ((parts[0], "") if parts else ("", ""))


PATTERNS = {
    "first": lambda f, l: f,
    "first.last": lambda f, l: f"{f}.{l}",
    "firstlast": lambda f, l: f"{f}{l}",
    "flast": lambda f, l: f"{f[:1]}{l}",
    "f.last": lambda f, l: f"{f[:1]}.{l}",
    "first_last": lambda f, l: f"{f}_{l}",
    "firstl": lambda f, l: f"{f}{l[:1]}",
    "last": lambda f, l: l,
}


def short_names(first):
    """The first name and its short forms (Benjamin -> ben, benj, ...), since people write ben@ not benjamin@."""
    return [first] + [first[:k] for k in range(3, len(first))]


def learn_patterns(known):
    """known: [{"email": "...", "name": "..."}] published at this company -> set of pattern names."""
    found = set()
    for k in known or []:
        if not isinstance(k, dict) or "@" not in k.get("email", "") or not k.get("name"):
            continue
        local = k["email"].split("@")[0].lower()
        if local in GENERIC or local in ("founder", "founders", "team"):
            continue  # shared inboxes say nothing about how people's addresses look
        f, l = split_name(k["name"])
        for name, make in PATTERNS.items():
            if f and (l or name == "first") and any(make(n, l) == local for n in short_names(f)):
                found.add(name)
    return found


def hunter(email, key):
    q = urllib.parse.urlencode({"email": email, "api_key": key})
    try:
        with urllib.request.urlopen(f"https://api.hunter.io/v2/email-verifier?{q}", timeout=15) as r:
            d = json.load(r).get("data", {})
    except (OSError, ValueError):
        return None
    return {"deliverable": "verified", "undeliverable": "invalid", "risky": "unverified"}.get(d.get("result")), \
        f"Hunter: {d.get('result')} (score {d.get('score')})"


def check(company, cache, key=None):
    patterns = learn_patterns(company.get("known_emails"))
    changed = False
    for p in company.get("contacts", []):
        email = (p.get("email") or "").strip().lower()
        if not email or "@" not in email:
            p["deliverability"], p["deliverability_note"] = "invalid", "no email found"
            changed = True
            continue
        local, domain = email.split("@", 1)
        mx = has_mx(domain, cache)
        if mx is False:
            level, note = "invalid", f"{domain} doesn't accept email"
        elif p.get("email_confidence") == "verified" or p.get("email_source"):
            level, note = "verified", "published" + (f" at {p['email_source']}" if p.get("email_source") else " by the company or person")
        else:
            f, l = split_name(p.get("name", ""))
            hit = [n for n in patterns if any(PATTERNS[n](v, l) == local for v in short_names(f))]
            if hit:
                level, note = "likely", f"matches this company's {hit[0]}@ pattern"
            elif patterns:
                level, note = "unverified", f"company uses {sorted(patterns)[0]}@, this doesn't match"
            else:
                level, note = "unverified", "pattern guess: may bounce"
            if mx is None:
                note += " (couldn't check the domain)"
        site = re.sub(r"^https?://(www\.)?", "", (company.get("website") or "").lower()).split("/")[0]
        if site and level != "invalid" and not (domain == site or domain.endswith("." + site) or site.endswith("." + domain)):
            note += f"; not the company's domain ({site}): fine if it's where they publish, but say why in the email if it matters"
        if local in ("founders", "founder", "team") and level != "invalid":
            note += "; goes to the founders"
        elif local in GENERIC:
            note += "; shared inbox, lower reply odds"
        if key and level != "invalid":
            h = hunter(email, key)
            if h and h[0]:
                level, note = h
        if (p.get("deliverability"), p.get("deliverability_note")) != (level, note):
            p["deliverability"], p["deliverability_note"] = level, note
            changed = True
    return changed


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    cache = _cache()
    key = build.CFG.get("hunter_api_key") or None
    counts, flags = {}, []
    for c in build.load():
        if args and c["slug"] not in args:
            continue
        # Without a Hunter key a re-check is free (MX answers are cached), so unsent companies are always
        # re-checked and pick up newer checks; with a key, only unchecked contacts spend credits.
        needs = ("--all" in sys.argv or any("deliverability" not in p for p in c.get("contacts", []))
                 or (not key and c.get("status") not in ("sent", "replied", "skipped", "closed")))
        if needs and check(c, cache, key):
            build.save(c)
        for p in c.get("contacts", []):
            counts[p.get("deliverability", "unchecked")] = counts.get(p.get("deliverability", "unchecked"), 0) + 1
            note = p.get("deliverability_note") or ""
            if c.get("status") == "ready" and (p.get("deliverability") in ("invalid", "unverified") or "not the company's domain" in note):
                flags.append(f"  {c['slug']}: {p.get('email') or p.get('name')}: {p.get('deliverability')}, {note}")
    CACHE.parent.mkdir(exist_ok=True)
    CACHE.write_text(json.dumps(cache, indent=1))
    print("contacts: " + (", ".join(f"{v} {k}" for k, v in sorted(counts.items())) or "none"))
    if flags:
        print("check these before sending:\n" + "\n".join(flags))


if __name__ == "__main__":
    main()
