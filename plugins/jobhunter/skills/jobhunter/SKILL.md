---
description: jobhunter in plain conversation. Use whenever the person talks about their job hunt or outreach in their own words, like "I sent the Luminal one", "Acme replied", "skip crypto companies", "make the Dedalus email shorter", "what should I send today", "find me more companies", "how am I doing", "look for fintech instead", or "help me find an internship". No slash command needed.
allowed-tools: Read Write Edit Glob Grep WebSearch WebFetch Bash(python3 *) Bash(mkdir *) Bash(cp *) Bash(git *) Bash(cat *) Bash(ls *) Bash(printf *) Bash(dig *) Bash(curl *)
---

# jobhunter, by conversation

The person may not be technical. Never ask them to open files, run commands or edit JSON: do it for
them and answer in plain words. **Never send an email or message for them.**

## Find their workspace
**Find the workspace**, first match wins: a path in `$ARGUMENTS`; a `jobhunter/` folder (or a
`config.json` with `companies/`) in the current folder; else the path in `~/.config/jobhunter/workspace`.
If there's none, they haven't set up yet: invoke the `jobhunter:setup` skill (ask for their resume and
what they want).
Run commands from inside the workspace folder. If `python3` is missing, see "No Python" below.
**Keep the workspace current first** (takes a second, never touches their data): from the workspace run
`cp -R "${CLAUDE_PLUGIN_ROOT}/engine/scripts" "${CLAUDE_PLUGIN_ROOT}/engine/app" "${CLAUDE_PLUGIN_ROOT}/engine/playbook.md" . && cp "${CLAUDE_PLUGIN_ROOT}/engine/templates/"* templates/`
then `python3 scripts/build.py upgrade` (adds any new settings, keeps theirs).
When you show their sends, say in one line why the first one is first (the list is ordered: follow-ups
due, then the surest email address, then the freshest reason to write).

## What they say → what you do
| They say | You do |
|---|---|
| "I sent X" / "sent the first two" | `python3 scripts/build.py mark <slug> SEND` for each; confirm in one line and say what's next |
| "I sent the follow-up to X" | `python3 scripts/build.py mark <slug> FOLLOWUP` |
| "X replied" / "X wants to talk" | `python3 scripts/build.py mark <slug> REPLIED`; congratulate them, then offer to prep them for the call: what X does, the founder's background, 3 smart questions, and how to talk about their build idea |
| "skip X" / "not interested in crypto" | `python3 scripts/build.py mark <slug> SKIP "<reason>"` (it's saved to `feedback.md` for future runs); for a general rule, also add it to `targeting.md` |
| "make X shorter / mention my Plaid work" | rewrite X's message yourself now, following `playbook.md`, and show them the new version |
| "what should I send today?" / "show me" | run `python3 scripts/build.py`, then show each ready company in chat: name, why it's a fit in one line, who to send to (with the email check in words), the subject and the email in a copyable block, and the LinkedIn note. Mention `/jobhunter:app` for the visual version |
| "find me more" / "keep going" | invoke the `jobhunter:run` skill with the workspace path |
| "how am I doing?" | from `pipeline.csv`: contacted, replies, reply rate, follow-ups due, and one suggestion |
| "look for <other things> instead" | update `targeting.md` and `config.json` `discover`/`role_keywords`, confirm in plain words, offer to find companies now |
| "it's done, I got an offer" | congratulate them; offer to pause the daily run |

Slugs: match the company name they say to `companies/*.json` (case-insensitive, partial names are fine).
If two match, ask which.

## No Python
On a Mac without Python, the first `python3` command opens a prompt to install Apple's developer tools.
Tell them plainly: "Your Mac will ask to install developer tools; click Install, it takes a few minutes,
then tell me when it's done." Until then, keep going without the scripts: read and write the company files
yourself, and show their sends in chat instead of the app.
