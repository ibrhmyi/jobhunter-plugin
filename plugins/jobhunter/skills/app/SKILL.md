---
description: Open the jobhunter app - every company with its contact, email, LinkedIn, page and the exact message, plus buttons to mark what was sent. Use for /jobhunter:app or "show me my sends".
allowed-tools: Read Write Edit Glob Grep WebSearch WebFetch Bash(python3 *) Bash(mkdir *) Bash(cp *) Bash(git *) Bash(cat *) Bash(ls *) Bash(printf *) Bash(dig *) Bash(curl *)
---

# jobhunter app

1. **Find the workspace**, first match wins: a path in `$ARGUMENTS`; a `jobhunter/` folder (or a `config.json` with `companies/`) in the current folder; else the path in `~/.config/jobhunter/workspace`. If none, they haven't set up yet.
2. **Keep the workspace current first** (takes a second, never touches their data): from the workspace run `cp -R "${CLAUDE_PLUGIN_ROOT}/engine/scripts" "${CLAUDE_PLUGIN_ROOT}/engine/app" "${CLAUDE_PLUGIN_ROOT}/engine/playbook.md" . && cp "${CLAUDE_PLUGIN_ROOT}/engine/templates/"* templates/` then `python3 scripts/build.py upgrade` (adds any new settings, keeps theirs). Then run `python3 scripts/build.py` so `today.md` is current.
3. Start the app in the background from the workspace: `python3 scripts/app.py` (it opens
   http://127.0.0.1:4321 in their browser and only listens on this computer). If port 4321 is busy, add
   `--port 4400`.
4. Tell them in two or three lines: the **To send** queue is ordered best first; each company shows the
   hook, who to write to (with an email check: Verified, Likely, Unverified, Won't deliver), and the email
   and LinkedIn note, which they can edit in place. Copy, send from their own Gmail/LinkedIn, then
   **Mark sent** (or press `s`) and it moves to the next one. **Skip…** and **Rewrite…** take a short reason
   that future runs learn from. Follow-ups come back on day 4 and day 10.
   Stop the app any time (Ctrl+C, or ask you to stop it).

If you can't start background processes here (or Python is missing), don't hand them a command: show
the ready emails in the chat instead, the way the `jobhunter:jobhunter` skill does for "what should I send
today?".
