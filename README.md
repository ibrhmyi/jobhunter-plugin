# jobhunter

**Founder intros for people who'd rather be noticed than auto-apply.** Give Claude your resume and one
sentence about the job you want. jobhunter finds companies with a reason to hear from you *this week* (an
open role, a fresh round, a launch), finds the founder who can hire you (with their real LinkedIn), checks their email will actually
deliver, and writes a short, specific note you'd be proud to send. You send it from your own Gmail.

Runs on **your own Claude account** as a Claude Code plugin. Your data stays on your computer.

## Why not auto-apply?
Mass auto-apply tools get roughly 1–6% callbacks; founders ignore templated blasts. jobhunter does the
opposite: fewer, better emails, each tied to a dated signal, a real person and facts from your resume.

## Install (once)
You need the Claude desktop app (Code tab) or Claude Code in a terminal, and Python 3.

```
/plugin marketplace add ibrhmyi/jobhunter-plugin
/plugin install jobhunter@jobhunter
```

Terminal alternative:

```bash
claude plugin marketplace add ibrhmyi/jobhunter-plugin && claude plugin install jobhunter@jobhunter
```

## Start
```
/jobhunter:setup ~/Downloads/resume.pdf Summer 2027 SWE internship at an AI startup in SF
```
Claude reads your resume, drafts your targeting and proof bank for you to confirm in one step, and writes
your first 3 emails right away.

| Command | What it does |
|---|---|
| `/jobhunter:setup [resume] [what you want]` | First-time setup and first drafts |
| `/jobhunter:run` | Finds more companies, writes their outreach, checks Gmail for replies. Setup can schedule it daily |
| `/jobhunter:app` | Your send queue (below) |

## How it finds companies
It starts from the open directory of YC startups that are hiring right now, filtered to your city,
industry and company size. For each one it reads the YC page for the founders, their real LinkedIn
profiles, and every open role with its date, salary and visa policy ("Will sponsor" or "US
citizen/visa only"). It also reads Greenhouse, Lever and Ashby job boards and the news for non-YC companies.

## The app
A local page (only on your computer) that works like an inbox for outreach:
- **To send**, best first: each company shows its **hook** (e.g. "Hiring: Software Engineer Intern · 3 days ago"),
  who to write to, and an **email check**: *Verified*, *Likely* (matches the company's pattern),
  *Unverified* (a guess) or *Won't deliver*.
- The email and LinkedIn note are **editable in place**; your edits are never overwritten.
- Copy, send from your Gmail and LinkedIn, press **Mark sent** (`s`) and it moves to the next one.
- **Skip…** and **Rewrite…** take a short reason ("no crypto", "shorter"), and future runs learn from it.
- Follow-ups come back on day 4 and day 10. Replies, reply rate and progress to your goal at the top.

## Better with
- **Gmail connected in Claude:** each email lands in your Gmail drafts, and replies are detected automatically.
- **A Hunter.io key** (`hunter_api_key` in `config.json`): stronger email checks.
- **Your own website:** a personal one-pager per company at `yoursite.com/for/<company>`.

## Your files
`~/jobhunter/`: `profile.md` (the only facts used about you), `targeting.md` (what to look for),
`feedback.md` (what you've told it), `companies/` (one file per company), `today.md` and `pipeline.csv`.
Edit any of them, or just tell Claude what to change.

jobhunter never sends anything by itself.
