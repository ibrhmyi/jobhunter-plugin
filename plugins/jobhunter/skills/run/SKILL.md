---
description: Run jobhunter once - record what the person did, check Gmail for replies, find new companies with a reason to write now, and write outreach worth answering. Use for /jobhunter:run, the daily jobhunter task, or "find more companies".
argument-hint: "[workspace path] [number of companies]"
allowed-tools: Read Write Edit Glob Grep WebSearch WebFetch Bash(python3 *) Bash(mkdir *) Bash(cp *) Bash(git *) Bash(cat *) Bash(ls *) Bash(printf *) Bash(dig *)
---

# jobhunter run

**Never send an email, LinkedIn request or message. The person sends everything.** Creating Gmail
*drafts* is fine when a Gmail tool is available; sending is not.

## 0. Workspace
**Find the workspace**, first match wins: a path in `$ARGUMENTS`; a `jobhunter/` folder (or a
`config.json` with `companies/`) in the current folder; else the path in `~/.config/jobhunter/workspace`.
If none exists, tell them in plain words to share their resume to get set up, and stop. Work only inside that folder (and `pages.output_dir` if pages
are on).

Refresh the engine from the plugin (never touches their data): copy `${CLAUDE_PLUGIN_ROOT}/engine/scripts`,
`${CLAUDE_PLUGIN_ROOT}/engine/app`, `${CLAUDE_PLUGIN_ROOT}/engine/templates/page.html` and
`${CLAUDE_PLUGIN_ROOT}/engine/playbook.md` over the workspace copies. Add any key that's missing from
`config.json` using `${CLAUDE_PLUGIN_ROOT}/engine/templates/config.example.json` (keep their values).

Read `config.json`, `profile.md`, `targeting.md`, `feedback.md` (if present) and `playbook.md`, and two
files in `companies/` if there are any.

## 1. Sync and record
If it's a git repo with a remote: `git pull --ff-only` (leave changes you didn't make alone).
`python3 scripts/build.py` records boxes ticked in `today.md`.

## 2. Replies (only if a Gmail tool is available in this session)
For each company with `"status": "sent"`, search Gmail for mail **from** its contacts' addresses (or their
domain) received after `sent_on`. For a real reply (not an auto-reply or bounce):
`python3 scripts/build.py mark <slug> REPLIED`. For a bounce, note it in the company file
(`"bounced": "<address>"`) and set that contact's `deliverability` to `invalid`. Report replies first.

## 3. Rewrites first
Redo every company with `"status": "rewrite"` following its `rewrite_note` and the playbook; set it back to
`"ready"`.

## 4. New companies
If `companies/` has fewer than `goal` files, find up to `per_run` new companies (or the number in
`$ARGUMENTS`) following `playbook.md` sections 1–2: **signal first** (open role, fresh round or launch).
Start with `python3 scripts/discover.py --roles --limit 25` (hiring YC startups with founders and open
roles, in seconds), then `scripts/signals.py` for other job boards and web search for the rest. Skip anything already in `companies/` or
ruled out by `feedback.md`.

## 5. Write
Create each `companies/<slug>.json` per playbook sections 3–6. Then `python3 scripts/verify.py`; fix any
`invalid` first contact. Read every new email as a busy founder would: cut filler, check each claim
against `profile.md` and the sources, keep 90–130 words, make sure no two read alike. Rewrite until it's
excellent. Set `"ready"` only when the playbook checklist passes.

## 6. Build
`python3 scripts/build.py` must exit 0; fix what it flags. If pages are on, tell the person the new pages
go live when they deploy their site (commit/push the site only if they've asked you to).

## 7. Gmail drafts (only if a Gmail tool that creates drafts is available)
For each newly ready company, create a draft to the first contact with the subject and body, so sending is
one click in Gmail. Never send. Mention that the drafts are waiting.

## 8. Save and report
If it's a git repo: `git add -A`, commit `day <YYYY-MM-DD>: +N companies, M ready, K follow-ups due`, push
if there's a remote. Then report in 3–5 lines: replies found, new companies ready (with the one you're most
excited about), follow-ups due, anything blocked, and "open `/jobhunter:app` to send".
