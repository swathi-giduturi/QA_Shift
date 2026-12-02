# Agent sources: how the helpers were briefed

QA Shift was built by one coordinator session in Claude Code that launched background helpers
("subagents"). No custom agent definitions or custom skills were written for this project: every
helper was a general-purpose agent, and all of its behaviour came from the brief it was given.
So the briefs are the source. This folder keeps them for future updates.

## What is here

| Path | Contents |
|---|---|
| `BRIEFS_INDEX.md` | All 104 helper launches in order: date, model, description, link to the brief |
| `briefs/` | One file per launch with the exact brief text |
| `SCHEDULED_AND_FOLLOWUPS.md` | The auto-run prompts (scheduled every 2 h, later 6 h) and the 34 follow-up messages sent to helpers (resumes after usage limits, corrections) |
| `memory/` | The project memory files from `~/.claude/projects/.../memory/` on the original machine |
| `../drafts/REWRITE_BRIEF.md`, `ESSENTIALS_BRIEF.md`, `QUIZ_BALANCE_BRIEF.md` | Standing briefs that many helper prompts point to |
| `../drafts/PHASE*_DEMO_NOTES.md` | Notes on how the demo model behaves, given to content writers |
| `../session/qa-shift-session-full-2026-12-02.zip` | Full session log: coordinator transcript, 61 helper transcripts, tool results, memory |

Counts by model: Sonnet 54, Opus 30, Haiku 6, session default 14. Fourteen launches were forks of
the coordinator. The only skill invoked in the whole session was the built-in `claude-api` skill, once.

## How to reuse a brief

1. Open `BRIEFS_INDEX.md` and find the closest earlier task (a content module, an app feature, a
   quiz fix, a close-out).
2. Copy that brief and change the scope: files to read, what to deliver, ports, done criteria.
3. Launch one helper with it. Follow the token and model policy in `../WORK_QUEUE.md`.
4. Close out as the coordinator: targeted tests, restart the app, export HTML, one line in
   `../SESSION_NOTES.md`.

The later briefs are the better templates. Compare an early one with `briefs/104-*.md`: the late
ones name the exact files to read, cap the lesson count and word count, fix the port range, and
cap the report length. That change cut helper cost by about a quarter.

## Parts every brief should keep

- What QA Shift is, in two sentences, and which queue item this is.
- The exact files to read, and "do not read beyond these unless a command fails".
- The deliverables as a numbered list with sizes (lessons, words, questions, pass mark).
- The content rules: Essentials box, balanced quiz options, attack strings only in code blocks,
  no literal `TASK: ` marker, measured numbers only.
- A private port range, "do not call or restart :8000", "check a process is yours before killing it".
- "Never publish which bugs a mystery seed selects", "do not commit", "do not edit WORK_QUEUE.md".
- The tests to run, and a word limit on the final report.

## Turning these into permanent agents (optional)

If you want named agents instead of pasted briefs, create `.claude/agents/<name>.md` in the
repository with a short frontmatter (`name`, `description`, `model`) and put the standing part of
a brief in the body. Three would cover almost everything done here: a lesson writer (Sonnet), an
app-feature builder (Sonnet), and a close-out checker (Haiku or Sonnet). This was not done during
the build; the briefs above are the starting text.
