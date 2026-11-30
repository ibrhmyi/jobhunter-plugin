# jobhunter playbook

Goal and rules: `targeting.md`. Facts about the person: only `profile.md`. Settings: `config.json`.
What the person has told jobhunter (skips, rewrite notes, preferences): `feedback.md`. Obey it.
**The person sends everything. Never send an email, LinkedIn request or message for them.**

Quality beats volume: 5 emails a founder actually answers are worth more than 50 they delete. Mass
auto-apply tools get 1–6% callbacks; specific, timely, short notes to the right person do far better.

## 1. Find companies with a reason to write *now*
A company is worth writing to only with a **signal**, most to least useful:
1. **An open role** that fits `targeting.md`, posted in the last ~60 days. Find the job board:
   `python3 scripts/signals.py detect <careers page url>` or `python3 scripts/signals.py find <domain>`, then
   `python3 scripts/signals.py roles <ats> <token> --days 60 --related "engineer,developer"` (keywords
   come from `config.json` `role_keywords`; pass `--keywords` to override). Startups rarely post
   internships: when nothing matches exactly, `--related` returns roles marked `"match": "related"`.
   That's still a good hook ("you're hiring engineers on X; I'd like to help as an intern"), just say it
   honestly. A board found by `find` may belong to a different company with the same name: confirm with
   `python3 scripts/signals.py board <ats> <token>` (name, job titles) before using it. Greenhouse, Lever,
   Ashby and Dover are supported (`detect` on a careers page that links Dover jobs gives the page itself as
   the token, since Dover boards often list nothing publicly); for other boards (Workable, Wellfound,
   Rippling) read the page, and look for the posting date on the job page itself.
2. **A fresh round** (last ~90 days): who led it and what they said they'll hire for.
3. **A launch or milestone** (product launch, big customer, Launch HN, a founder's post) in the last ~60 days.
Save the strongest one as `"signal": {"type": "role|funding|launch", "title": "...", "url": "...", "posted": "YYYY-MM-DD"}`.
Internship posts are often left open all year: an older one (marked `"evergreen"` by `discover.py`) still
counts, but never call it new or recent in the email. Dates from YC marked `posted_approx` are rough.
No signal → the company waits; pick another.

Also must match `targeting.md` (location confirmed with a source, stage, size, industry, avoid list) and
`feedback.md` (if they skipped a type of company, skip similar ones). If they need visa sponsorship
later, prefer companies funded enough to sponsor and note any public sponsorship history.

**Start with `python3 scripts/discover.py --roles`**: it shortlists hiring YC startups that match
`config.json` `discover` (where, tags, team size, batch year) in seconds, with each one's founders (real
LinkedIn URLs) and matching open roles (with visa policy). For a YC company,
`python3 scripts/signals.py yc <slug>` gives the founders, bios and every open job. If `targeting.md` says
the person needs sponsorship, prefer jobs marked "Will sponsor" and skip "US citizen/visa only" ones.
Then widen the search (below) for non-YC companies.

If a page blocks plain fetching (many news sites do), use another source for the same fact rather than
skipping the check: the company's own blog or X post, the investor's announcement, or a different outlet.

More places to look: YC company directory and Work at a Startup, funding news (TechCrunch, Axios Pro Rata,
Fortune Term Sheet), investor job boards (a16z, Sequoia, General Catalyst, Founders Fund), Launch HN,
Product Hunt, founders' posts on X/LinkedIn.

## 2. Find the right person and a real address: grind
Seed to Series A: the CEO/co-founder, then the CTO. Bigger: the hiring manager for the open role, then a
founder. Founders are listed with real LinkedIn URLs on YC pages (`python3 scripts/signals.py yc <slug>`).

**Don't settle for a guess until you've tried all of these** (do them in parallel; each takes seconds):
1. Web search the company's mail domain in quotes: `"@<domain>"`, and the older domain if they renamed.
2. The YC page and **YC launch posts** (`ycombinator.com/launches/...`): founders often write
   "email us at founders@…" or their own address there.
3. The company site: contact, about/team, careers, "book a call", blog author pages, `llms.txt` and docs
   (support and founder addresses hide there), privacy policy and security.txt (they reveal the pattern).
   Run `python3 scripts/signals.py emails <url>` on each: it reads mailto links, plain addresses and
   Cloudflare-hidden ones (`[email protected]` on the page) that a normal page read misses.
4. The founders' own sites, X/GitHub bios and personal pages (GitHub org members often link a personal site).
5. Talks, podcasts, newsletters, press releases and Launch HN / Product Hunt comments by the founders.
6. If the person has a GitHub profile with a public email field, that counts as published.

Then choose, best first:
- **A person's own published address** → `email_confidence: "verified"`, `email_source: "<url>"`.
- An address on a **different domain** (a founder who's also a professor publishes only their university
  address, say) is fine when it's what they publish; `verify.py` flags it so you can decide.
- **A published founders@/team@ alias** at a company under ~20 people (it reaches the founders) →
  `"verified"` with its `email_source`; prefer it over a guess.
- **A pattern guess** on the current domain → `"guess"`. Put every address you found (anyone's, with
  their names) in `"known_emails"` so `verify.py` can confirm the pattern and upgrade the guess to *likely*.
Stop early once you have a published address for the person you're writing to (or a published founders@
at a small company); say so in `contact_research`. Record what you tried in `"contact_research"` (one line, e.g. "searched @domain, YC launch, site, founder
sites: only founders@ found"). Never invent an address or a LinkedIn URL; a people-search link
`https://www.linkedin.com/search/results/people/?keywords=<First>%20<Last>%20<Company>` is the fallback.

After writing the files, run `python3 scripts/verify.py`. If the first contact comes back `invalid`, find
another address or contact; never leave an `invalid` first contact as ready.

## 2b. What you'd build for them (do this for every company)
Founders answer people who already understand their problem. Before writing, **spend real effort on
their product**: read the docs and changelog, the GitHub repo and its open issues, the launch post and its
comments, recent posts by the founders, and what users complain about (X, HN, Reddit, Discord).
Then pick the **one small, concrete thing** the person could build or measure in about a week, matched to
the skills in `profile.md`. Save it as:
`"build_idea": {"title": "...", "what": "1–2 sentences: what exactly", "why": "why it matters to them now, with a source", "source": "<url>"}`.
Good: "a benchmark of your compiler vs. vLLM on Llama-3-8B, published as a page you can link from the
docs" (tied to an open issue or a launch claim). Bad: "help with growth", "build features", anything
that implies inside knowledge. The email mentions it in one line; follow-ups can offer to send it.

## 3. The email
Pick an **angle** (save it as `"angle"`) that fits the signal, and vary angles across companies:
- `role`: "I saw you're hiring a <role>; here's why I'm the one."
- `funding`: "Congrats on the round; you said you'd use it for X. I can help with X because…"
- `launch`: "Tried <product/feature> the day it launched; one thing I noticed / built…"
- `insight`: a specific, true observation about their product or market tied to the person's proof.
If `python3 scripts/build.py stats` shows an angle with a clearly better reply rate after 10+ sends,
use it more.

Rules:
- **90–130 words.** Subject: short, specific, lowercase-friendly, never clickbait (e.g. `<role> at <Company>`,
  `quick question about <product>`, `5 minutes?`). No two consecutive companies with the same subject pattern.
- **Open with them, not the person.** The first sentence is about the signal.
- **One or two proof points from `profile.md`**, the closest to their work, with numbers.
- **One line with the build idea** ("I'd start by …"), stated as an offer, not as work already done.
- The ask: a 5-minute call this week or next.
- One line of logistics from `targeting.md` (where, when they can start, "no sponsorship needed" if true).
- If pages are enabled: one line with the page link (no `https://`).
- Sign-off: first name (+ website if any).
- **Voice:** if `config.json` has a `voice` sample, match its tone and rhythm.
- **Vary the structure.** Don't reuse the same skeleton or sentences across companies; founders compare notes.
- **Never write:** "I hope this finds you well", "I'm passionate about", "I came across", "I'd love to
  pick your brain", "synergy", "rockstar/ninja", exclamation marks, flattery, emoji.
- Every claim about the person is in `profile.md`; every claim about the company has a source.

## 4. LinkedIn note (max 300 characters)
Greeting, one line who they are with one number, what they want at <Company>, "sent you a short email",
"5 minutes sometime?". Don't copy the email's first line.

## 5. Follow-ups (sent as replies to the first email)
Follow-ups follow the same fact rule as the email: **they may offer to do something, never claim the
person already did something that isn't in `profile.md`.** "Happy to build X and send it" is fine;
"I built X over the weekend" is not, unless it's true and in `profile.md`.
1. Day 4: one or two lines with something new (a detail from their latest post, a small, specific offer
   tied to their product, or an offer to meet in person).
2. Day 10: last, polite, leaves the door open. Never a third.

## 6. The page (only when `config.json` pages are enabled)
`page`: `why` (2–3 specific, sourced sentences), `bring` (3 bullets from `profile.md`, most relevant first),
`first_project_title` + `first_project` (1–2 paragraphs: a concrete, modest idea tied to their product,
honest that it's an outsider's first idea).

## 7. Respect the person's edits
Never overwrite a company file that has `"edited_by_person": true`, except to apply a rewrite they asked for.
For `"status": "rewrite"`: redo the message following `rewrite_note`, then set it back to `"ready"`.

## 8. Quality checklist (all must pass before `"status": "ready"`)
- [ ] A dated signal with a source
- [ ] Location, stage/funding and contact name/title confirmed with sources
- [ ] All six contact-research steps tried and noted in `contact_research`; `verify.py` run; first contact not `invalid`
- [ ] A `build_idea` grounded in their product with a source
- [ ] Email 90–130 words; every claim checked; none of the banned phrases; angle saved
- [ ] Follow-ups and LinkedIn note checked the same way: no claim that isn't in `profile.md`
- [ ] The email domain is the one on the company's current website (companies rename: check the YC page)
- [ ] Not already in `companies/`; not something `feedback.md` says to skip
Otherwise `"status": "research"` with a `"blocked"` note saying what's missing.

## Company file shape (`companies/<slug>.json`)
```json
{
  "slug": "acme", "company": "Acme", "one_liner": "...", "website": "https://...",
  "hq": "San Francisco", "stage": "Seed, $4M led by X (Oct 2026)", "fit": "why this fits the person",
  "signal": {"type": "role", "title": "Software Engineer Intern", "url": "https://...", "posted": "2026-11-20"},
  "angle": "role",
  "sources": ["https://..."],
  "known_emails": [{"name": "Jane Doe", "email": "jane@acme.com"}],
  "contact_research": "searched @acme.com, YC launch post, site, founder sites: ...",
  "contacts": [{"name": "...", "title": "...", "email": "...", "email_confidence": "verified|guess|unknown",
                "email_source": "https://... (where a verified address was published)", "linkedin": "https://..."}],
  "build_idea": {"title": "...", "what": "...", "why": "...", "source": "https://..."},
  "email": {"subject": "...", "body": "Hi <First>,\n\n...\n\n<Name>"},
  "linkedin_note": "...",
  "followups": ["...", "..."],
  "page": {"why": "...", "bring": ["...", "...", "..."], "first_project_title": "...", "first_project": ["..."]},
  "status": "ready"
}
```
`page` only when pages are enabled. Messages are written to the first contact (the app adapts the greeting).
