---
description: Set up jobhunter - turn a resume and one sentence about the job you want into ready-to-send outreach within minutes. Use when someone runs /jobhunter:setup or asks to start or set up jobhunter.
argument-hint: "[path to resume] [what you're looking for]"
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

If it's a returning user (`~/.config/jobhunter/workspace` points at a folder with `companies/` in it), say
so and offer `/jobhunter:run` instead of starting over.

## 2. Draft everything, then confirm once
From the resume and the sentence, draft:
- **Targeting:** roles, dates, location(s), company stage/size/industries, `role_keywords` for job boards.
- **Proof bank:** their 6–10 strongest, most specific facts (projects, jobs, numbers, awards, links, stack).
- **Contact details** found on the resume: name, email, LinkedIn, website.

Show it as one short, scannable summary and ask them to confirm or correct, plus anything you couldn't
infer, in the same message (use AskUserQuestion where it helps):
- the email address they'll send from (if not on the resume);
- whether they need visa sponsorship now or later (optional; it changes which companies fit);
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

`mkdir -p ~/.config/jobhunter && printf '%s' "<workspace path>" > ~/.config/jobhunter/workspace`, then
`git init` and commit. Offer (don't do it unasked) a **private** GitHub repo via
`gh repo create <name> --private --source . --push`.

## 4. First drafts, fast
Run a quick first batch of **3 companies** following `${CLAUDE_PLUGIN_ROOT}/skills/run/SKILL.md`, steps 4–7
(signal first, verify, build). Speed matters here: pick the 3 clearest fits and keep research tight.
Then open the app (`${CLAUDE_PLUGIN_ROOT}/skills/app/SKILL.md`) so they see their first drafts.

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
