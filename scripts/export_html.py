"""Export each course phase as one self-contained HTML file for offline reference.

    uv run python scripts/export_html.py

Writes exports/QA-Shift-Phase-<n>-<title>.html for every available phase, plus
exports/QA-Shift-Course-Overview.html. Quizzes include an answer key (instructor copy).
"""

from __future__ import annotations

import html
import re
from datetime import date
from pathlib import Path

from qa_shift.config import ROOT
from qa_shift.content import Course

OUT = ROOT / "exports"
CSS_APP = (ROOT / "qa_shift" / "static" / "style.css").read_text(encoding="utf-8")
CSS_EXPORT = """
.doc { display: grid; grid-template-columns: 270px minmax(0, 1fr); gap: 40px; align-items: start; padding-block: 32px 80px; }
.toc { position: sticky; top: 16px; max-height: calc(100vh - 32px); overflow-y: auto; font-size: .88rem; display: flex; flex-direction: column; gap: 2px; }
.toc a { color: var(--ink-soft); text-decoration: none; padding: 3px 8px; border-radius: 6px; display: block; }
.toc a:hover { background: var(--card); }
.toc .m { font-family: var(--mono); font-size: .7rem; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); margin-top: 12px; padding: 0 8px; }
.lesson { border-top: 2px solid var(--line); padding-top: 32px; margin-top: 40px; scroll-margin-top: 16px; }
.module-head { margin-top: 56px; display: flex; flex-direction: column; gap: 8px; }
.cover { display: flex; flex-direction: column; gap: 14px; padding-bottom: 24px; }
.quiz li { margin-bottom: 14px; }
.quiz .key { color: var(--signal); font-weight: 700; }
@media (max-width: 900px) { .doc { grid-template-columns: minmax(0, 1fr); } .toc { position: static; max-height: none; } }
@media print { .toc { display: none; } .doc { display: block; } .lesson { break-before: page; } }
"""


def slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-")


def page(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Sora:wght@600;700&family=Manrope:wght@500;600;700&family=JetBrains+Mono:wght@500;700&display=swap">
<style>{CSS_APP}{CSS_EXPORT}</style>
</head>
<body><div class="wrap">{body}</div></body>
</html>
"""


def quiz_html(course: Course, module_id: str) -> str:
    quiz = course.quiz(module_id)
    if not quiz:
        return ""
    items = []
    for q in quiz["questions"]:
        opts = "".join(
            f"<li>{'<span class=key>' if i == q['answer'] else ''}{html.escape(o)}"
            f"{' (correct)</span>' if i == q['answer'] else ''}</li>"
            for i, o in enumerate(q["options"])
        )
        items.append(f"<li><strong>{html.escape(q['text'])}</strong><ol type='a'>{opts}</ol>"
                     f"<p class='muted'>{html.escape(q.get('why', ''))}</p></li>")
    return (f"<section class='lesson quiz' id='quiz-{module_id}'><span class='label'>Quiz · pass mark "
            f"{quiz.get('pass_mark')} of {len(quiz['questions'])} · answer key included</span>"
            f"<h2>{html.escape(quiz.get('title', module_id + ' quiz'))}</h2><ol>{''.join(items)}</ol></section>")


def export_phase(course: Course, phase) -> Path:
    toc, parts = [], []
    for m in phase.modules:
        toc.append(f"<span class='m'>{m.code} · {html.escape(m.title)}</span>")
        parts.append(f"<div class='module-head' id='{m.id}'><span class='label'>{m.code} · {html.escape(m.weeks)}</span>"
                     f"<h2 style='font-size:1.9rem'>{html.escape(m.title)}</h2><p class='muted'>{html.escape(m.outcome)}</p></div>")
        for les in m.lessons:
            toc.append(f"<a href='#{les.id}'>{html.escape(les.num)} {html.escape(les.title)}</a>")
            kind = "Lab" if les.kind == "lab" else "Lesson"
            parts.append(
                f"<section class='lesson' id='{les.id}'><span class='label'>{kind} {html.escape(les.num)} · "
                f"{les.minutes} min</span><h1 style='margin:8px 0 20px'>{html.escape(les.title)}</h1>"
                f"<div class='prose'>{course.render(les)}</div></section>")
        if course.quiz(m.id):
            toc.append(f"<a href='#quiz-{m.id}'>{m.code} quiz</a>")
            parts.append(quiz_html(course, m.id))
    outcomes = "".join(f"<li>{html.escape(o)}</li>" for o in phase.outcomes)
    cover = (f"<header class='cover'><span class='label'>QA Shift · Phase {phase.number} · {html.escape(phase.weeks)}</span>"
             f"<h1>{html.escape(phase.title)}</h1><p style='max-width:70ch'>{html.escape(phase.summary)}</p>"
             f"<div class='card'><strong>By the end you can</strong><ul>{outcomes}</ul></div>"
             f"<p class='muted'>Exported {date.today().isoformat()}. Lessons reference the QA Shift app "
             f"(run <code>uv run qa-shift</code>) for exercises and labs.</p></header>")
    body = f"<div class='doc'><nav class='toc'>{''.join(toc)}</nav><main>{cover}{''.join(parts)}</main></div>"
    path = OUT / f"QA-Shift-Phase-{phase.number}-{slug(phase.title)}.html"
    path.write_text(page(f"QA Shift Phase {phase.number}: {phase.title}", body), encoding="utf-8")
    return path


def export_overview(course: Course) -> Path:
    rows = []
    for p in course.phases:
        mods = "".join(
            f"<li><strong>{m.code} {html.escape(m.title)}</strong>"
            + (f" · {len(m.lessons)} lessons and labs" if m.lessons else "")
            + ("<ul>" + "".join(f"<li>{html.escape(t)}</li>" for t in m.topics) + "</ul>" if m.topics else "")
            + "</li>" for m in p.modules)
        status = "Available" if p.status == "available" else "Outline"
        rows.append(f"<section class='card' style='margin-bottom:16px'><span class='label'>Phase {p.number} · "
                    f"{html.escape(p.weeks)} · {status}</span><h2>{html.escape(p.title)}</h2>"
                    f"<p>{html.escape(p.summary)}</p><ul>{mods}</ul></section>")
    path_rows = []
    for lp in course.paths:
        hours = (f"{lp.required_hours} to {lp.total_hours} hours" if lp.required_minutes != lp.total_minutes
                 else f"{lp.total_hours} hours")
        extra = ""
        if lp.is_core:
            items = "".join(
                f"<li>{html.escape(st.lesson.num)} {html.escape(st.lesson.title)} ({st.lesson.minutes} min)"
                + (f" <em>Skip if you pass the {st.skip_if} placement.</em>" if st.skip_if else "") + "</li>"
                for st in lp.steps)
            extra = f"<p class='muted'>{html.escape(lp.hours_note)}</p><ol>{items}</ol>"
        path_rows.append(f"<section class='card' style='margin-bottom:12px'><h3>{html.escape(lp.title)} "
                         f"<span class='muted'>· {len(lp.steps)} lessons · {hours}</span></h3>"
                         f"<p>{html.escape(lp.summary)}</p>{extra}</section>")
    paths_html = ("<h2 style='margin:32px 0 12px'>Learning paths</h2>" + "".join(path_rows)) if path_rows else ""
    tools = "".join(f"<tr><td><strong>{html.escape(t['name'])}</strong></td><td>{t['phase'].upper()}</td>"
                    f"<td>{html.escape(t['purpose'])}</td><td><code>{html.escape(t['install'])}</code></td></tr>"
                    for t in course.tools)
    body = (f"<main style='padding-block:32px 80px;max-width:1000px'><div class='cover'><span class='label'>QA Shift</span>"
            f"<h1>{html.escape(course.tagline)}</h1><p>{html.escape(course.description)}</p></div>"
            f"{paths_html}{''.join(rows)}<h2 style='margin:32px 0 12px'>Tools</h2><div class='tbl'><table>"
            f"<thead><tr><th>Tool</th><th>Phase</th><th>Why</th><th>Install</th></tr></thead><tbody>{tools}</tbody></table></div></main>")
    path = OUT / "QA-Shift-Course-Overview.html"
    path.write_text(page("QA Shift Course Overview", body), encoding="utf-8")
    return path


def main() -> None:
    OUT.mkdir(exist_ok=True)
    course = Course(ROOT / "content")
    print(export_overview(course))
    for phase in course.phases:
        if phase.status == "available":
            print(export_phase(course, phase))


if __name__ == "__main__":
    main()
