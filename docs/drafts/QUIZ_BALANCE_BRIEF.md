# Brief: rebalance quiz options

Project: /Users/coschool/Documents/Manual_2_AI_QA (QA Shift course). Quizzes are YAML in
content/quizzes/<module>.yaml (format: "Quiz files" section of content/CONTENT_GUIDE.md). Backups of
the current files already exist in docs/drafts/quizzes-before-balance/.

Problem: in almost every question the correct option is much longer than the wrong ones, so
learners can pass by picking the longest answer.

Goal for each of your quiz files: `uv run pytest -q tests/test_content.py -k length` must not list
your modules. The rule: the correct option is the unique longest in at most 30% of the quiz's
questions, and the average correct-option length is at most 1.15x the average wrong-option length.
Aim well inside it: correct option often shorter than at least one distractor.

How:
- Rewrite options only. Keep every question's `id`, `text`, `why` and the `answer` index unchanged.
  The correct option must stay correct, unambiguous and mean the same thing (you may tighten its
  wording). Keep 4 options.
- Make wrong options plausible: real misconceptions a tester would hold, each clearly wrong to
  someone who studied the module. Add concrete detail rather than filler words. Good sources: the
  "Common misconceptions" tables in the module's lessons (pull them with grep; do not read whole
  lessons).
- No option may be a giveaway by wording either ("always", "never", "all of the above"), and no
  two options may be near-duplicates.
- Write the YAML with yaml.safe_dump (sort_keys=False, allow_unicode=True, width=100) so colons are
  quoted; keep module_id, title and pass_mark.
- Check: `uv run pytest -q tests/test_content.py` passes for your modules (other helpers fix other
  modules at the same time, so only judge your own lines). Then print, per quiz, the unique-longest
  count and the length ratio.
- Edit nothing except your listed quiz files. No emoji, no exclamation marks.

Report in a few lines: per quiz, before and after (longest-correct count, ratio), and any question
where you were unsure the correct option is still unambiguous.
