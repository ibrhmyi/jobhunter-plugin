# jobhunter

A Claude Code plugin that runs a job hunt for you on **your own Claude account**. Give it your resume and
say what you're looking for. Every day it:

1. finds companies that fit (recently funded, right location, right stage),
2. finds the founders or hiring managers to write to, with their email and LinkedIn,
3. writes a specific, fact-checked email, a LinkedIn note and two follow-ups for each,
4. optionally builds a personal one-pager for each company on your website (`yoursite.com/for/<company>`),
5. shows everything in a small app where you copy, send and click **Mark sent**.

**You send everything yourself.** jobhunter never emails or messages anyone.

## Install (once)
You need the Claude desktop app (Code tab) or Claude Code in a terminal, and Python 3.

In a Claude Code session, run:

```
/plugin marketplace add ibrhmyi/jobhunter-plugin
/plugin install jobhunter@jobhunter
```

Or from a terminal:

```bash
claude plugin marketplace add ibrhmyi/jobhunter-plugin && claude plugin install jobhunter@jobhunter
```

## Use
| Command | What it does |
|---|---|
| `/jobhunter:setup [resume.pdf]` | Reads your resume, asks what jobs you want, creates your workspace (`~/jobhunter`), and finds the first companies right away |
| `/jobhunter:run` | Finds more companies and writes their outreach; records what you sent. Set it to run daily during setup |
| `/jobhunter:app` | Opens the app: every company, contact, email, LinkedIn, page and the exact message |

Your data stays on your computer in your workspace folder (and in a private GitHub repo if you ask setup
to make one).

## Good to know
- Emails marked **guess** follow the usual `first@company.com` pattern and may bounce. **verified** ones were
  published by the company or person.
- Everything jobhunter says about you comes from `profile.md`, which setup builds from your resume and you
  approve. Edit it any time.
- What to target lives in `targeting.md`. Edit it to change direction.
