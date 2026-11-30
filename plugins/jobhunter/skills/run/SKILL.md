---
description: Run jobhunter once - record what the person sent, research new companies and contacts, and write perfect outreach. Use for /jobhunter:run, the daily jobhunter task, or "find more companies".
argument-hint: "[workspace path] [number of companies]"
---

# jobhunter run

**Never send an email, LinkedIn request or message yourself. The person sends everything.**

## 0. Find the workspace
Use the path in `$ARGUMENTS` if it has one; otherwise `cat ~/.config/jobhunter/workspace`. If neither
exists, tell them to run `/jobhunter:setup` first and stop. Work only inside that folder (and, if pages are
enabled, the `pages.output_dir` in its `config.json`).

Read `config.json`, `profile.md`, `targeting.md` and `playbook.md`, and one or two files in `companies/`
if there are any. If the plugin has a newer engine than the workspace, refresh the engine files only
(copy `${CLAUDE_PLUGIN_ROOT}/engine/scripts`, `/app`, `/templates/page.html` and `/playbook.md` over the
workspace's copies; never touch `companies/`, `config.json`, `profile.md`, `targeting.md`).

## 1. Sync and record
If the workspace is a git repo with a remote, `git pull --ff-only` (leave changes you didn't make alone).
Run `python3 scripts/build.py` to record the boxes ticked in `today.md`.

## 2. Find new companies
Count files in `companies/`. If fewer than `goal`, research up to `per_run` new companies (or the number
in `$ARGUMENTS`) that match `targeting.md` and `playbook.md` sections 1–2. Use web search and fetch
company sites, careers pages, YC profiles and funding news. Skip any company already in `companies/`.
Record every source URL.

## 3. Write each one
Create `companies/<slug>.json` (shape at the end of `playbook.md`): email, LinkedIn note, two follow-ups
and, if pages are enabled, the page, following playbook sections 3–6 and using only facts from
`profile.md`. `"status": "ready"` only when the section 7 checklist fully passes; otherwise `"research"`
with a `"blocked"` note.

## 4. Read every new email as a picky founder would
Cut filler, check each claim against `profile.md` and the sources, check 90–130 words and a specific,
sourced hook. Rewrite until it's excellent.

## 5. Build
`python3 scripts/build.py` must exit 0; fix whatever it flags. If pages are enabled, the pages are now in
`pages.output_dir`: tell the person they go live when they deploy their site (commit and push it only if
they've asked you to).

## 6. Save
If it's a git repo: `git add -A`, commit `day <YYYY-MM-DD>: +N companies, M ready, K follow-ups due`, and
push if there's a remote.

## 7. Report
3–5 lines: new companies, ready to send, follow-ups due, anything blocked, and "open `/jobhunter:app` to send".
