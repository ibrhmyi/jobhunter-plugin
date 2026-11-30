# jobhunter playbook

The person's goal is in `targeting.md`; facts about them are only in `profile.md`; settings in `config.json`.
The person sends everything themselves. Never send an email, LinkedIn request or message for them.

## 1. Who to target
Follow `targeting.md`: roles, industries, locations, company stage and size, timing, anything to avoid.
Prefer companies that raised money in the last 12 months (they're hiring) and whose product clearly fits
the person's proof in `profile.md`. Check the company is really in the required location (careers page,
YC profile, press) and record the source.

If `targeting.md` says the person needs visa sponsorship (now or after graduating), prefer companies that
are big enough or funded enough to sponsor, and note any public sponsorship history you find.

Sources: YC directory and Work at a Startup, recent funding news (TechCrunch, Axios Pro Rata, Fortune
Term Sheet), investor portfolio job boards (a16z, Sequoia, General Catalyst, Founders Fund...), company
careers pages, founders' posts.

## 2. Who to contact (1–2 people per company)
Small companies (seed to Series A): CEO / co-founder first, then CTO. Bigger: the hiring manager or head of
the team that fits the role, then a founder. For each: name, title, email, email confidence, LinkedIn.

- **LinkedIn:** a profile URL found in a source. If none, a people-search link:
  `https://www.linkedin.com/search/results/people/?keywords=<First>%20<Last>%20<Company>`. Never invent one.
- **Email:** published somewhere (site, GitHub, YC page, talk, post) → `verified`. Otherwise the founder
  pattern `first@<the domain the company actually uses>` → `guess`. Never mark a guess as verified.

## 3. The email (this is the product: it must be perfect)
- **Subject:** short and plain, e.g. `5 minutes? <role> for <Company>`.
- **Length:** 90–130 words.
- **Structure:**
  1. One line: I want to work at <Company> (as what, when, from `targeting.md`).
  2. One specific, true, sourced detail about them (product, launch, round, post) and why it excites the person.
  3. One or two lines of proof from `profile.md`, the closest to their work. Numbers, not adjectives.
  4. Optional: one line about the person's school/background if `profile.md` has a strong hook.
  5. If `config.json` has pages enabled: `I made a one-pager for you: <page url without https://>`.
  6. The ask: `Do you have 5 minutes for a call this week or next?`
  7. One line of logistics from `targeting.md` (where they are, when they can start, work authorization
     if it helps, e.g. "no sponsorship needed").
  8. Sign-off: first name, then website if there is one.
- **Tone:** direct, confident, warm. No "I hope this finds you well", "I'm passionate about", flattery,
  exclamation marks or buzzwords.
- **Facts:** every claim about the person is in `profile.md`; every claim about the company has a source
  in the company file.

## 4. LinkedIn note (connection request, max 300 characters)
Greeting, who they are in one line with one number of proof, what they want at <Company>, "sent you a short
email", "5 minutes sometime?".

## 5. Follow-ups
Two, short: day 4 (one line, a new detail or offer to meet in person) and day 10 (last, polite, leaves the
door open). Never a third.

## 6. The page (only when pages are enabled in `config.json`)
`page` object: `why` (2–3 specific, sourced sentences), `bring` (3 bullets from `profile.md`, most relevant
first), `first_project_title` + `first_project` (1–2 paragraphs: one concrete, modest idea tied to their
product, honest that it's an outsider's first idea).

## 7. Quality checklist (all must pass before `"status": "ready"`)
- [ ] Location confirmed with a source
- [ ] Stage / funding confirmed with a dated source
- [ ] Contact's name and title confirmed with a source
- [ ] Email domain checked; confidence marked honestly
- [ ] Email 90–130 words, every claim checked against `profile.md` and the sources
- [ ] Not already in `companies/`
Otherwise `"status": "research"` with a `"blocked"` note saying what's missing.

## Company file shape (`companies/<slug>.json`)
```json
{
  "slug": "acme", "company": "Acme", "one_liner": "...", "website": "https://...",
  "hq": "San Francisco", "stage": "Seed, $4M led by X (Oct 2026)", "fit": "why this fits the person",
  "sources": ["https://..."],
  "contacts": [{"name": "...", "title": "...", "email": "...", "email_confidence": "verified|guess|unknown",
                "linkedin": "https://..."}],
  "email": {"subject": "...", "body": "Hi <First>,\n\n...\n\n<Name>"},
  "linkedin_note": "...",
  "followups": ["...", "..."],
  "page": {"why": "...", "bring": ["...", "...", "..."], "first_project_title": "...", "first_project": ["..."]},
  "status": "ready"
}
```
`page` only when pages are enabled. The email is written to the first contact.
