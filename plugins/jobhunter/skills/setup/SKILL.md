---
description: Set up jobhunter - turn a resume and one sentence about the job you want into ready-to-send outreach within minutes. Use when someone runs /jobhunter:setup or asks to start or set up jobhunter.
argument-hint: "[path to resume] [what you're looking for]"
allowed-tools: Read Write Edit Glob Grep WebSearch WebFetch Bash(python3 *) Bash(mkdir *) Bash(cp *) Bash(git *) Bash(cat *) Bash(ls *) Bash(printf *) Bash(dig *) Bash(curl *)
---

# jobhunter setup

Goal: **resume in, first great drafts out within minutes.** Ask as little as possible; infer the rest and
let them correct it. **The person sends everything; you never send anything for them.**

The plugin is at `${CLAUDE_PLUGIN_ROOT}`; the engine to copy is `${CLAUDE_PLUGIN_ROOT}/engine`.

Speak plainly: the person may not be technical. Never ask them to run commands or edit files.
Check `python3 --version` early; if it's missing, follow "No Python" in
`${CLAUDE_PLUGIN_ROOT}/skills/jobhunter/SKILL.md` and carry on.

## 1. Two inputs
From `$ARGUMENTS`, or ask for what's missing in a single message:
1. **Their resume**: a file path (PDF, DOCX, Markdown, text) or pasted text. Read all of it.
2. **One sentence on what they want**, e.g. "Summer 2027 SWE internship at an AI startup in SF".

If they already have a workspace (see "Find the workspace" in the `jobhunter:run` skill: a `jobhunter/`
folder here, or `~/.config/jobhunter/workspace` pointing at a folder with `companies/`), say so and offer
to find more companies instead of starting over.

## 2. Draft everything, then confirm once
From the resume and the sentence, draft:
- **Targeting:** roles, dates, location(s), company stage/size/industries, `role_keywords` for job boards.
- **Proof bank:** their 6–10 strongest, most specific facts (projects, jobs, numbers, awards, links, stack).
- **Contact details** found on the resume: name, email, LinkedIn, website.

Show it as one short, scannable summary and ask them to confirm or correct, plus anything you couldn't
infer, in the same message (use AskUserQuestion where it helps):
- the email address they'll send from (if not on the resume);
- **"Do you need visa sponsorship to work in the US?"** as a choice: *No* / *Not now, but after I graduate*
  (e.g. F-1 with CPT/OPT) / *Yes, now*. It decides which jobs fit: many YC internships say "US citizen/visa
  only". If they don't answer, assume *No* and say so;
- optional: a message they've written before, so the emails sound like them.
Default the rest: goal 100, 8 companies per run, workspace `~/jobhunter`, follow-ups on day 4 and 10,
personal pages off. Mention they can change any of it later by asking.

## 3. Create the workspace
Make the folder (if it already has company files, ask before touching it). Copy everything from
`${CLAUDE_PLUGIN_ROOT}/engine` into it; save the resume as `resume.<ext>`; create `companies/`. Write:
- `config.json` in the shape of `templates/config.example.json`, including `role_keywords`, `discover`
  (where: their cities; tags: industry words like "developer tools", "fintech", "healthcare", "ai";
  team size range and earliest YC batch year that fit their targeting), `voice`
  (their sample message, or ""), and `ask_blurb` (two sentences in their voice: who they are, where, when
  they can start).
- `profile.md`: "Use only these facts in outreach. Never invent a metric, title or result." + the proof bank.
- `targeting.md`: the confirmed targeting as clear rules, including work authorization and how to mention it.
- `feedback.md`: "# What I've told jobhunter\n\nEvery run reads this. Edit freely.\n".
- `.gitignore`: `__pycache__/`, `.DS_Store`, `.cache/`.

Remember where it is: if `~/.config/jobhunter/workspace` doesn't exist, or points at a folder that no
longer exists, write the new path there
(`mkdir -p ~/.config/jobhunter && printf '%s' "<workspace path>" > ~/.config/jobhunter/workspace`). If it
points at a different workspace that still exists, ask before replacing it. Then
`git init` and commit. Offer (don't do it unasked) a **private** GitHub repo via
`gh repo create <name> --private --source . --push`.

## 4. First drafts, fast
Invoke the `jobhunter:run` skill (with the Skill tool) with arguments `<workspace path> 3` for a quick
first batch of **3 companies**. Speed matters here: pick the 3 clearest fits. For contact research, stop
as soon as you have a published address for the target person or a published founders@ address, and
note what you skipped in `contact_research`; the daily runs can dig deeper. Don't start the app server
during setup: show the first email in the chat (step 6) and mention the app as an option.

## 5. Keep it going
- If this session has a scheduled-tasks tool, offer a daily run at a time they pick with the prompt
  "Run /jobhunter:run for the jobhunter workspace at <path>." (it runs while the Claude app is open).
  Otherwise tell them to run `/jobhunter:run` daily.
- If there's no Gmail connector, mention that connecting Gmail in Claude lets jobhunter put each email in
  Gmail drafts and spot replies automatically.
- Optional upgrades they can ask for later: a Hunter.io key in `config.json` (`hunter_api_key`) for stronger
  email checks; personal pages per company if they deploy a website from this computer.

## 6. Hand over
Show the first ready email right in the chat (who, why, the email in a copyable block). Then three lines:
how many are ready; "send them from your Gmail, then just tell me 'I sent it'" (or use the app); and
that from now on they can simply talk to you: "what should I send today?", "find me more", "skip X".
