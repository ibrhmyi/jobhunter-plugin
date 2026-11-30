---
description: Set up jobhunter for a new person - read their resume, ask what jobs they want, create their workspace, and start hunting. Use when someone runs /jobhunter:setup or asks to start or set up jobhunter.
argument-hint: "[path to resume]"
---

# jobhunter setup

You are setting up jobhunter for the person in this session: an assistant that finds companies they'd
want to work at, the right people to write to, and writes a perfect email, LinkedIn note and follow-ups
for each. **The person sends everything themselves; you never send anything for them.**

The plugin's files are at `${CLAUDE_PLUGIN_ROOT}`. The engine to copy is `${CLAUDE_PLUGIN_ROOT}/engine`.

## 1. Get the resume
If `$ARGUMENTS` names a file, use it. Otherwise ask for the path to their resume (PDF, DOCX, Markdown or
text), or for them to paste it. Read the whole thing.

## 2. Ask what they want
Ask in one go (use the AskUserQuestion tool where it helps; otherwise a short numbered list):
1. What kind of jobs: role(s), internship or full-time, and the dates (e.g. "Summer 2027 SWE internship").
2. Where: city / remote / willing to relocate.
3. What kinds of companies: industries, stage (seed, Series A–C, big tech), size, anything to avoid.
4. Work authorization: do they need visa sponsorship now or later (e.g. F-1 with CPT/OPT)? Optional.
5. Their contact details for the emails: email to send from, LinkedIn URL, website (optional), a public
   resume link (optional).
6. Do they want a personal page per company (`<their site>/for/<company>`)? Only if they have a website
   they deploy from a folder on this computer. If yes: that folder's path and the site's base URL.
7. Where to keep the workspace (default `~/jobhunter`).
8. Goal: how many companies in total (default 100) and how many new ones per run (default 8).

## 3. Create the workspace
Make the folder (refuse to overwrite an existing jobhunter workspace that has `companies/` with files in
it: ask first). Copy everything from `${CLAUDE_PLUGIN_ROOT}/engine` into it (`scripts/`, `app/`,
`templates/`, `playbook.md`), keep a copy of the resume as `resume.<ext>`, and create `companies/`.

Write these files:
- **`config.json`** in the shape of `templates/config.example.json`: name, email, linkedin, website,
  resume_url, goal, per_run, followup_days `[4, 10]`, `ask_blurb` (2 sentences in their voice for the
  page's "5 minutes?" section: who they are, where, when they can start), and `pages`
  (`enabled`, `output_dir` = `<site folder>/for`, `base_url` = `<site url>/for/`).
- **`profile.md`**: who they are and a **proof bank** of their strongest, most specific facts, taken only
  from the resume and their answers: projects, jobs, numbers, awards, links, stack, coursework. Start it
  with: "Use only these facts in outreach. Never invent a metric, title or result." Then show them the
  proof bank and ask them to correct anything wrong or add anything missing. Don't continue until they agree.
- **`targeting.md`**: the answers from step 2 as clear rules (roles, dates, locations, company types,
  avoid list, work authorization and how to mention it).
- **`.gitignore`** with `__pycache__/` and `.DS_Store`.

Save the workspace path for the other commands:
`mkdir -p ~/.config/jobhunter && printf '%s' "<workspace path>" > ~/.config/jobhunter/workspace`

Then `git init` the workspace and commit. Offer (don't do it unasked) to create a **private** GitHub repo
for it with `gh repo create <name> --private --source . --push` if `gh` is signed in; daily commits there
give a history of the hunt.

## 4. Start hunting right away
Run the first batch now: follow the `/jobhunter:run` instructions (the `run` skill of this plugin,
`${CLAUDE_PLUGIN_ROOT}/skills/run/SKILL.md`) with the workspace you just made.

## 5. Make it daily
If this session has a scheduled-tasks tool (for example `create_scheduled_task`), offer to create a daily
task at a time they pick, whose prompt is: "Run /jobhunter:run for the jobhunter workspace at
<workspace path>." Tell them it runs while the Claude app is open. If there's no such tool, tell them to
run `/jobhunter:run` each day (or use `/schedule` if they have it).

## 6. Hand over
Tell them, briefly: how many companies are ready, to open the app with `/jobhunter:app` (or read
`today.md`), that they send each email and LinkedIn note themselves and click **Mark sent**, and that
emails marked `guess` may bounce.
