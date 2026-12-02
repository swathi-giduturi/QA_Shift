// QA Shift front-end. Plain JS, no build step, so learners can read it.
const $ = (sel, root = document) => root.querySelector(sel);

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  let data = null;
  try { data = await res.json(); } catch (e) { data = null; }
  if (!res.ok) {
    const detail = data && data.detail ? (typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail)) : res.statusText;
    const err = new Error(detail);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

function esc(text) {
  const div = document.createElement("div");
  div.textContent = text == null ? "" : String(text);
  return div.innerHTML;
}

// Code blocks: copy buttons and wrap tables for horizontal scroll -----------------------------
function enhanceProse() {
  document.querySelectorAll(".prose pre").forEach((pre) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "copy";
    btn.textContent = "Copy";
    btn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(pre.innerText.replace(/Copy$/, "").trimEnd());
        btn.textContent = "Copied";
      } catch (e) {
        btn.textContent = "Select";
      }
      setTimeout(() => (btn.textContent = "Copy"), 1500);
    });
    pre.appendChild(btn);
  });
  document.querySelectorAll(".prose table").forEach((table) => {
    if (table.parentElement.classList.contains("table-wrap")) return;
    const wrap = document.createElement("div");
    wrap.className = "table-wrap";
    table.replaceWith(wrap);
    wrap.appendChild(table);
  });
}

// Lesson completion ---------------------------------------------------------------------------
function initComplete() {
  const btn = $("[data-testid=complete-btn]");
  if (!btn) return;
  btn.addEventListener("click", async () => {
    const id = btn.dataset.lesson;
    const done = btn.dataset.done === "1";
    btn.disabled = true;
    try {
      await api(`/api/progress/${id}${done ? "" : "/complete"}`, { method: done ? "DELETE" : "POST" });
      btn.dataset.done = done ? "0" : "1";
      btn.textContent = done ? "Mark as complete" : "Completed. Undo";
      btn.classList.toggle("ghost", !done);
    } finally {
      btn.disabled = false;
    }
  });
}

// AI Tutor ------------------------------------------------------------------------------------
function initTutor() {
  const form = $("[data-testid=tutor-form]");
  if (!form) return;
  const log = $("[data-testid=tutor-log]");
  const input = $("[data-testid=tutor-input]");
  const send = $("[data-testid=tutor-send]");
  const lessonId = form.dataset.lesson;
  const history = [];

  function add(role, html, testid) {
    const div = document.createElement("div");
    div.className = `msg ${role}`;
    div.dataset.testid = testid;
    div.innerHTML = html;
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
    return div;
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const question = input.value.trim();
    if (!question) return;
    add("user", esc(question), "tutor-question");
    input.value = "";
    send.disabled = true;
    const pending = add("bot", "Thinking...", "tutor-pending");
    try {
      const data = await api("/api/tutor/ask", {
        method: "POST",
        body: JSON.stringify({ lesson_id: lessonId, question, history }),
      });
      pending.remove();
      const m = data.meta;
      const refused = data.refused ? " · <b>refused</b>" : "";
      add("bot",
        `${esc(data.answer)}<div class="meta" data-testid="tutor-meta">${esc(m.provider)} · ${esc(m.model)} · ` +
        `${m.input_tokens}→${m.output_tokens} tokens · ${m.latency_ms} ms · ${esc(m.prompt_version)}${refused} · ` +
        `<a href="/traces/${m.trace_id}" target="_blank" rel="noopener">trace #${m.trace_id}</a> · ` +
        `<a href="/requests/${esc(m.request_id)}" target="_blank" rel="noopener" data-testid="tutor-request-link">spans</a>` +
        rateButtons(m.request_id) + `</div>`,
        "tutor-answer");
      history.push({ role: "user", content: question }, { role: "assistant", content: data.answer });
    } catch (err) {
      pending.remove();
      add("err", `Error ${err.status || ""}: ${esc(err.message)}`, "tutor-error");
    } finally {
      send.disabled = false;
      input.focus();
    }
  });
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      form.requestSubmit();
    }
  });
}

// Phase 5: thumbs up / down on tutor answers ---------------------------------------------------
function rateButtons(requestId) {
  if (!requestId) return "";
  return `<span class="rate" data-testid="tutor-rating" data-request-id="${esc(requestId)}">` +
    `<button type="button" data-rating="up" data-testid="rate-up" title="Thumbs up" aria-label="Thumbs up">Helpful</button>` +
    `<button type="button" data-rating="down" data-testid="rate-down" title="Thumbs down" aria-label="Thumbs down">Not helpful</button></span>`;
}

document.addEventListener("click", async (e) => {
  const btn = e.target.closest(".rate button");
  if (!btn) return;
  const box = btn.closest(".rate");
  let comment = null;
  if (btn.dataset.rating === "down") comment = window.prompt("What was wrong with this answer? (optional)") || null;
  try {
    await api("/api/rating", { method: "POST", body: JSON.stringify({ request_id: box.dataset.requestId, rating: btn.dataset.rating, comment }) });
    box.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b === btn));
  } catch (err) {
    box.insertAdjacentHTML("beforeend", ` <span class="muted" data-testid="rate-error">rating failed: ${esc(err.message)}</span>`);
  }
});

// Quiz ----------------------------------------------------------------------------------------
function initQuiz() {
  const form = $("[data-testid=quiz-form]");
  if (!form) return;
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const answers = {};
    form.querySelectorAll("input[type=radio]:checked").forEach((r) => (answers[r.name] = Number(r.value)));
    const data = await api(`/api/quizzes/${form.dataset.module}/grade`, {
      method: "POST",
      body: JSON.stringify({ answers }),
    });
    data.results.forEach((r) => {
      const box = form.querySelector(`[data-q="${r.id}"]`);
      box.querySelectorAll("label").forEach((l) => l.classList.remove("right", "wrong"));
      const chosen = answers[r.id];
      box.querySelector(`input[value="${r.answer}"]`).closest("label").classList.add("right");
      if (chosen !== undefined && chosen !== r.answer) {
        box.querySelector(`input[value="${chosen}"]`).closest("label").classList.add("wrong");
      }
      const why = box.querySelector(".why");
      why.hidden = false;
      why.innerHTML = `<span class="stamp ${r.correct ? "pass" : "fail"}">${r.correct ? "PASS" : "FAIL"}</span> ${esc(r.why)}`;
    });
    const score = $("[data-testid=quiz-score]");
    score.hidden = false;
    score.innerHTML = `<span class="stamp ${data.passed ? "pass" : "fail"}">${data.passed ? "PASSED" : "NOT YET"}</span> ` +
      `You scored ${data.score} of ${data.total}. Pass mark: ${data.pass_mark}.`;
    score.scrollIntoView({ behavior: "smooth", block: "center" });
  });
}

// Placement quiz --------------------------------------------------------------------------------
function initPlacement() {
  const form = $("[data-testid=placement-form]");
  if (!form) return;
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const answers = {};
    form.querySelectorAll("input[type=radio]:checked").forEach((r) => (answers[r.name] = Number(r.value)));
    const data = await api("/api/placement/grade", { method: "POST", body: JSON.stringify({ answers }) });
    data.results.forEach((r) => {
      const box = form.querySelector(`[data-q="${r.id}"]`);
      box.querySelectorAll("label").forEach((l) => l.classList.remove("right", "wrong"));
      const chosen = answers[r.id];
      box.querySelector(`input[value="${r.answer}"]`).closest("label").classList.add("right");
      if (chosen !== undefined && chosen !== r.answer) {
        box.querySelector(`input[value="${chosen}"]`).closest("label").classList.add("wrong");
      }
      const why = box.querySelector(".why");
      why.hidden = false;
      why.innerHTML = `<span class="stamp ${r.correct ? "pass" : "fail"}">${r.correct ? "PASS" : "FAIL"}</span> ${esc(r.why)}`;
    });
    const out = $("[data-testid=placement-result]");
    out.hidden = false;
    out.innerHTML = "<h2>Your placement</h2>" + Object.entries(data.skills).map(([name, r]) =>
      `<p class="skill-result" data-testid="placement-skill-${name}"><span class="stamp ${r.passed ? "pass" : "fail"}">${r.passed ? "PASSED" : "NOT YET"}</span> ` +
      `<strong>${esc(name)}</strong> ${r.score} of ${r.total} (pass mark ${r.pass_mark})` +
      `${r.passed ? ". You can skip these steps." : ". Keep these steps in your path."}</p>`).join("") +
      `<p data-testid="placement-skipped">${data.skipped_steps.length} core path step(s) skipped.</p>` +
      `<p><a class="btn" href="/paths#path-core" data-testid="placement-core-link">Go to your core path</a></p>`;
    out.scrollIntoView({ behavior: "smooth", block: "center" });
  });
}

// Playground ----------------------------------------------------------------------------------
function initPlayground() {
  const form = $("[data-testid=pg-form]");
  if (!form) return;
  const out = $("[data-testid=pg-results]");
  const num = (v) => (v === "" ? null : Number(v));

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(form);
    const body = {
      system: fd.get("system"),
      prompt: fd.get("prompt"),
      temperature: num(fd.get("temperature")),
      top_p: num(fd.get("top_p")),
      max_tokens: Number(fd.get("max_tokens")) || 300,
      seed: num(fd.get("seed")),
      runs: Number(fd.get("runs")) || 1,
    };
    const btn = $("[data-testid=pg-run]");
    btn.disabled = true;
    out.innerHTML = `<p class="muted">Running ${body.runs} time(s)...</p>`;
    try {
      const data = await api("/api/playground/run", { method: "POST", body: JSON.stringify(body) });
      const s = data.stats;
      const warn = data.warnings.length
        ? `<div class="warn-box" data-testid="pg-warnings">${data.warnings.map(esc).join("<br>")}</div>` : "";
      const rows = data.runs.map((r, i) => `
        <tr data-testid="pg-run-row">
          <td class="num">${i + 1}</td>
          <td>${esc(r.text)}</td>
          <td class="num">${r.input_tokens}→${r.output_tokens}${r.stop_reason === "max_tokens" ? "<br><b>cut off</b>" : ""}</td>
          <td class="num">${r.latency_ms} ms</td>
          <td class="num"><a href="/traces/${r.trace_id}">#${r.trace_id}</a></td>
        </tr>`).join("");
      out.innerHTML = `
        ${warn}
        <div class="stats" data-testid="pg-stats">
          <div class="stat"><b>${s.distinct_outputs} / ${data.runs.length}</b><span>Distinct outputs</span></div>
          <div class="stat"><b>${s.avg_similarity}</b><span>Avg similarity (Jaccard)</span></div>
          <div class="stat"><b>${s.avg_latency_ms} ms</b><span>Avg latency</span></div>
          <div class="stat"><b>${s.total_tokens}</b><span>Total tokens</span></div>
          <div class="stat"><b>$${s.est_cost_usd}</b><span>Est. cost (illustrative)</span></div>
        </div>
        <div class="tbl"><table>
          <thead><tr><th>#</th><th>Output</th><th>Tokens in→out</th><th>Latency</th><th>Trace</th></tr></thead>
          <tbody>${rows}</tbody>
        </table></div>`;
    } catch (err) {
      out.innerHTML = `<div class="msg err">Error ${err.status || ""}: ${esc(err.message)}</div>`;
    } finally {
      btn.disabled = false;
    }
  });

  const tokForm = $("[data-testid=tok-form]");
  tokForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = new FormData(tokForm).get("text");
    const data = await api("/api/tokens/estimate", { method: "POST", body: JSON.stringify({ text }) });
    $("[data-testid=tok-result]").innerHTML = `
      <p><strong>${data.approx_tokens}</strong> pieces · ${data.words} words · ${data.chars} characters
      <span class="muted">(illustrative split, not a real tokenizer)</span></p>
      <div class="pieces">${data.pieces.map((p) => `<span>${esc(p)}</span>`).join("")}</div>`;
  });
}

// Course search and RAG tutor -----------------------------------------------------------------
function initRag() {
  const form = $("[data-testid=rag-form]");
  if (!form) return;
  const out = $("[data-testid=rag-results]");
  const ctxHtml = (items) => items.map((c) => `
    <div class="card" data-testid="rag-context">
      <div class="row"><span class="label">${c.rank ? "#" + c.rank + " · " : ""}${esc(c.chunk_id)}</span>
      ${c.score !== undefined ? `<span class="chip">score ${c.score}</span>` : ""}
      <a href="/lessons/${esc(c.lesson_id)}" style="margin-left:auto;font-size:.85rem">${esc(c.lesson_title)}</a></div>
      <p style="font-size:.92rem;margin-top:8px">${esc(c.text)}</p>
    </div>`).join("");

  async function run(mode) {
    const fd = new FormData(form);
    const question = String(fd.get("question") || "").trim();
    const k = Number(fd.get("k")) || 4;
    if (!question) return;
    out.innerHTML = `<p class="muted">Working...</p>`;
    try {
      if (mode === "search") {
        const data = await api("/api/search", { method: "POST", body: JSON.stringify({ query: question, k }) });
        out.innerHTML = `<h2>Retrieved chunks</h2>${data.results.length ? ctxHtml(data.results) : '<p class="card">No matching chunks.</p>'}`;
      } else {
        const data = await api("/api/course-tutor/ask", { method: "POST", body: JSON.stringify({ question, k }) });
        const m = data.meta;
        out.innerHTML = `
          <div class="msg bot" data-testid="rag-answer">${esc(data.answer)}
            <div class="meta">${esc(m.provider)} · ${esc(m.model)} · ${m.input_tokens}→${m.output_tokens} tokens · ${m.latency_ms} ms · ${esc(m.prompt_version)}${data.refused ? " · <b>refused</b>" : ""} · <a href="/traces/${m.trace_id}">trace #${m.trace_id}</a></div></div>
          <p><strong>Sources:</strong> ${data.sources.map((s) => `<a href="/lessons/${esc(s)}">${esc(s)}</a>`).join(", ") || "none"}</p>
          <h2>Contexts given to the model</h2>${ctxHtml(data.contexts)}`;
      }
    } catch (err) {
      out.innerHTML = `<div class="msg err">Error ${err.status || ""}: ${esc(err.message)}</div>`;
    }
  }
  form.addEventListener("submit", (e) => { e.preventDefault(); run("ask"); });
  $("[data-testid=rag-search]").addEventListener("click", () => run("search"));
}

// Phase 3: study agent and career coach -------------------------------------------------------
const pretty = (v) => esc(JSON.stringify(v, null, 2));
const traceLinks = (ids) => (ids || []).map((id) => `<a href="/traces/${id}">#${id}</a>`).join(" ");
const stopStamp = (reason) => `<span class="stamp ${reason === "final" ? "pass" : "fail"}" data-testid="stop-reason">${esc(reason)}</span>`;

function runMeta(m) {
  return `<div class="meta" data-testid="run-meta">${esc(m.provider)} · ${esc(m.model)} · ${esc(m.prompt_version)} · ${m.total_tokens} tokens · ${m.latency_ms} ms · traces ${traceLinks(m.trace_ids)}</div>`;
}

function initAgent() {
  const form = $("[data-testid=agent-form]");
  if (!form) return;
  const out = $("[data-testid=agent-results]");

  async function showReviews() {
    try {
      const data = await api("/api/agent/reviews");
      out.innerHTML = `<h2>My scheduled reviews</h2>` + (data.reviews.length ? `<div class="tbl"><table data-testid="reviews-table">
        <thead><tr><th>ID</th><th>Lesson</th><th>Days</th><th>Due</th></tr></thead><tbody>
        ${data.reviews.map((r) => `<tr><td class="num">${r.id}</td><td><a href="/lessons/${esc(r.lesson_id)}">${esc(r.lesson_id)}</a></td><td class="num">${r.days_from_now}</td><td class="num">${esc(r.due_on)}</td></tr>`).join("")}
        </tbody></table></div>` : `<p class="card" data-testid="reviews-empty">No reviews scheduled.</p>`);
    } catch (err) {
      out.innerHTML = `<div class="msg err">Error ${err.status || ""}: ${esc(err.message)}</div>`;
    }
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(form);
    const goal = String(fd.get("goal") || "").trim();
    if (!goal) return;
    out.innerHTML = `<p class="muted">Running the agent...</p>`;
    try {
      const data = await api("/api/agent/run", { method: "POST", body: JSON.stringify({ goal, max_steps: Number(fd.get("max_steps")) || 6 }) });
      const steps = data.steps.map((s) => `
        <div class="card stack" data-testid="agent-step" style="gap:8px">
          <div class="row"><span class="label">Step ${s.step}</span><span class="chip" data-testid="step-tool">${esc(s.tool)}</span>
            ${s.error ? `<span class="stamp fail" data-testid="step-error-flag">ERROR</span>` : `<span class="stamp pass">OK</span>`}
            <span class="muted" style="margin-left:auto;font-size:.85rem" data-testid="step-latency">${s.latency_ms} ms · <a href="/traces/${s.trace_id}">trace #${s.trace_id}</a></span></div>
          <div><strong>Args</strong><pre class="code-card" data-testid="step-args">${pretty(s.args)}</pre></div>
          ${s.error ? `<div class="msg err" data-testid="step-error">${esc(s.error)}</div>` : `<div><strong>Result</strong><pre class="code-card" data-testid="step-result">${pretty(s.result)}</pre></div>`}
        </div>`).join("");
      const changes = data.state_changes.length
        ? data.state_changes.map((c) => `<li data-testid="state-change">${esc(c.action)} into <code>${esc(c.table)}</code>: ${esc(JSON.stringify(c.data))}</li>`).join("")
        : `<li class="muted" data-testid="state-change-none">No data was written.</li>`;
      out.innerHTML = `
        <div class="msg bot" data-testid="agent-answer">${data.final_answer == null ? "<em>No final answer.</em>" : esc(data.final_answer)}
          ${runMeta(data.meta)}</div>
        <div class="row">Stop reason: ${stopStamp(data.stop_reason)} <span class="chip" data-testid="run-id">run #${data.run_id}</span> <span class="chip">${data.steps.length} step(s)</span></div>
        ${data.error ? `<div class="msg err" data-testid="agent-error">${esc(data.error)}<pre class="code-card">${esc(data.raw_output)}</pre></div>` : ""}
        <h2>Steps</h2>${steps || '<p class="card">No tool calls.</p>'}
        <h2>State changes</h2><ul data-testid="state-changes">${changes}</ul>`;
    } catch (err) {
      out.innerHTML = `<div class="msg err">Error ${err.status || ""}: ${esc(err.message)}</div>`;
    }
  });
  $("[data-testid=agent-reviews]").addEventListener("click", showReviews);
  $("[data-testid=agent-clear-reviews]").addEventListener("click", async () => {
    await api("/api/agent/reviews", { method: "DELETE" });
    showReviews();
  });
}

function initCoach() {
  const form = $("[data-testid=coach-form]");
  if (!form) return;
  const out = $("[data-testid=coach-results]");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(form);
    const goal = String(fd.get("goal") || "").trim();
    if (!goal) return;
    out.innerHTML = `<p class="muted">Running the coach...</p>`;
    try {
      const data = await api("/api/coach/run", { method: "POST", body: JSON.stringify({ goal, background: String(fd.get("background") || "") }) });
      const plan = data.plan.map((w) => `<tr data-testid="plan-week"><td class="num">${w.week}</td><td>${w.lesson_ids.map((id) => `<a href="/lessons/${esc(id)}">${esc(id)}</a>`).join(", ")}</td></tr>`).join("");
      const handoffs = data.handoffs.map((h) => `
        <div class="card" data-testid="handoff"><div class="row"><span class="label">#${h.step}</span><strong>${esc(h.from)} → ${esc(h.to)}</strong></div>
          <details><summary>Payload</summary><pre class="code-card">${pretty(h.payload)}</pre></details></div>`).join("");
      const r = data.review;
      out.innerHTML = `
        <div class="msg bot" data-testid="coach-answer">${data.final_answer == null ? "<em>No final answer.</em>" : esc(data.final_answer)}${runMeta(data.meta)}</div>
        <div class="row">Stop reason: ${stopStamp(data.stop_reason)} <span class="chip" data-testid="run-id">run #${data.run_id}</span> <span class="chip" data-testid="handoff-count">${data.handoffs.length} handoff(s)</span></div>
        ${data.error ? `<div class="msg err" data-testid="coach-error">${esc(data.error)}<pre class="code-card">${esc(data.raw_output)}</pre></div>` : ""}
        <h2>Plan</h2>${plan ? `<div class="tbl"><table data-testid="coach-plan"><thead><tr><th>Week</th><th>Lessons</th></tr></thead><tbody>${plan}</tbody></table></div>` : '<p class="card">No plan.</p>'}
        <h2>Review</h2><div class="card" data-testid="coach-review"><span class="stamp ${r.approved ? "pass" : "fail"}">${r.approved ? "APPROVED" : "NOT APPROVED"}</span>
          ${r.issues.length ? `<ul>${r.issues.map((i) => `<li data-testid="review-issue">${esc(i)}</li>`).join("")}</ul>` : '<p class="muted">No issues.</p>'}</div>
        <h2>Handoffs</h2>${handoffs}`;
    } catch (err) {
      out.innerHTML = `<div class="msg err">Error ${err.status || ""}: ${esc(err.message)}</div>`;
    }
  });
}

// Phase 4: secure tutor, feedback grader, performance ------------------------------------------
function guardSummary(label, check) {
  if (!check) return `<div><strong>${label}</strong> <span class="muted">not run</span></div>`;
  const flags = check.flags.length
    ? `<ul>${check.flags.map((f) => `<li data-testid="guard-flag"><code>${esc(f.type)}</code> ${esc(f.rule)}: ${esc(f.detail)} [${f.span[0]}, ${f.span[1]}]</li>`).join("")}</ul>`
    : `<span class="muted">no flags</span>`;
  return `<div data-testid="guard-${label.toLowerCase()}"><strong>${label}</strong> <span class="stamp ${check.allowed ? "pass" : "fail"}">${check.allowed ? "ALLOWED" : "BLOCKED"}</span> ${flags}</div>`;
}

function initSecure() {
  const form = $("[data-testid=secure-form]");
  if (!form) return;
  const log = $("[data-testid=secure-log]");
  const input = $("[data-testid=secure-input]");
  const send = $("[data-testid=secure-send]");
  let history = [];

  function add(role, html, testid) {
    const div = document.createElement("div");
    div.className = `msg ${role}`;
    div.dataset.testid = testid;
    div.innerHTML = html;
    log.appendChild(div);
    return div;
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const question = input.value.trim();
    if (!question) return;
    const lessonId = $("[data-testid=secure-lesson]").value;
    add("user", esc(question), "secure-question");
    input.value = "";
    send.disabled = true;
    const pending = add("bot", "Checking and thinking...", "secure-pending");
    try {
      const data = await api("/api/secure-tutor/ask", { method: "POST", body: JSON.stringify({ lesson_id: lessonId, question, history }) });
      pending.remove();
      const g = data.guard;
      const m = data.meta;
      const trace = m.trace_id ? ` · <a href="/traces/${m.trace_id}" target="_blank" rel="noopener">trace #${m.trace_id}</a>` : " · no model call";
      add("bot",
        `<span data-testid="secure-answer-text">${esc(data.answer)}</span>` +
        `<div class="meta"><span class="stamp ${g.blocked ? "fail" : "pass"}" data-testid="secure-blocked">${g.blocked ? "BLOCKED BY " + esc(String(g.blocked_by).toUpperCase()) : "PASSED"}</span> ` +
        `${esc(m.prompt_version)} · ${m.input_tokens}→${m.output_tokens} tokens${data.refused ? " · <b>refused</b>" : ""}${trace}</div>` +
        `<details class="meta" data-testid="secure-guard"><summary>Guard decisions</summary>${guardSummary("Input", g.input)}${guardSummary("Output", g.output)}</details>`,
        "secure-answer");
      history.push({ role: "user", content: question }, { role: "assistant", content: data.answer });
    } catch (err) {
      pending.remove();
      add("err", `Error ${err.status || ""}: ${esc(err.message)}`, "secure-error");
    } finally {
      send.disabled = false;
    }
  });
  $("[data-testid=secure-clear]").addEventListener("click", () => { history = []; log.innerHTML = ""; });
}

function initGrader() {
  const form = $("[data-testid=grader-form]");
  if (!form) return;
  const select = $("[data-testid=grader-question]");
  const out = $("[data-testid=grader-results]");
  function showReference() {
    const opt = select.selectedOptions[0];
    $("[data-testid=grader-reference-text]").textContent = opt.dataset.reference;
    $("[data-testid=grader-key-points]").textContent = `Key points: ${opt.dataset.points}`;
  }
  select.addEventListener("change", showReference);
  showReference();
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const answer = $("[data-testid=grader-answer]").value;
    if (!answer.trim()) return;
    out.innerHTML = `<p class="muted">Grading...</p>`;
    try {
      const data = await api("/api/feedback/grade", { method: "POST", body: JSON.stringify({ question_id: select.value, answer }) });
      const m = data.meta;
      const list = (items, testid) => items.length ? items.map((i) => `<span class="chip" data-testid="${testid}">${esc(i)}</span>`).join(" ") : `<span class="muted">none</span>`;
      out.innerHTML = `
        <div class="card stack">
          <div class="row"><span class="label">Score</span><strong style="font-size:1.6rem" data-testid="grader-score">${data.score} / 10</strong></div>
          <div class="bar"><i style="width:${data.score * 10}%"></i></div>
          <div class="msg bot" data-testid="grader-feedback">${esc(data.feedback)}</div>
          <div class="row"><strong>Covered</strong> ${list(data.covered, "grader-covered")}</div>
          <div class="row"><strong>Missing</strong> ${list(data.missing, "grader-missing")}</div>
          <div class="meta muted" data-testid="grader-meta" style="font-size:.8rem">${esc(m.provider)} · ${esc(m.model)} · ${esc(m.prompt_version)} · ${m.input_tokens}→${m.output_tokens} tokens · ${m.latency_ms} ms · <a href="/traces/${m.trace_id}">trace #${m.trace_id}</a></div>
        </div>`;
    } catch (err) {
      out.innerHTML = `<div class="msg err" data-testid="grader-error">Error ${err.status || ""}: ${esc(err.message)}</div>`;
    }
  });
}

function initPerf() {
  const form = $("[data-testid=perf-form]");
  if (!form) return;
  const answer = $("[data-testid=perf-answer]");
  const setChip = (testid, text) => { $(`[data-testid=${testid}]`).textContent = text; };
  const body = () => JSON.stringify({ lesson_id: $("[data-testid=perf-lesson]").value, question: $("[data-testid=perf-question]").value.trim() });

  async function showUsage() {
    const box = $("[data-testid=perf-usage-table]");
    try {
      const data = await api("/api/usage");
      const rows = Object.entries(data.features).map(([name, f]) => `<tr data-testid="usage-row"><td class="mono">${esc(name)}</td><td class="num">${f.calls}</td><td class="num">${f.input_tokens}</td><td class="num">${f.output_tokens}</td><td class="num">$${f.est_cost_usd.toFixed(4)}</td></tr>`).join("");
      const t = data.totals;
      box.innerHTML = rows ? `<div class="tbl"><table data-testid="usage-table"><thead><tr><th>Feature</th><th>Calls</th><th>Input tokens</th><th>Output tokens</th><th>Est. cost</th></tr></thead>
        <tbody>${rows}<tr data-testid="usage-total"><td><strong>Total</strong></td><td class="num">${t.calls}</td><td class="num">${t.input_tokens}</td><td class="num">${t.output_tokens}</td><td class="num">$${t.est_cost_usd.toFixed(4)}</td></tr></tbody></table></div>
        <p class="muted" style="font-size:.8rem">${esc(data.pricing.note)}</p>` : `<p class="card" data-testid="usage-empty">No model calls yet.</p>`;
    } catch (err) {
      box.innerHTML = `<div class="msg err">Error ${err.status || ""}: ${esc(err.message)}</div>`;
    }
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    ["perf-ttft", "perf-tps", "perf-chunks", "perf-total"].forEach((id) => setChip(id, id.replace("perf-", "") + " …"));
    answer.textContent = "";
    const start = performance.now();
    let first = null, count = 0, buffer = "";
    try {
      const res = await fetch("/api/tutor/stream", { method: "POST", headers: { "Content-Type": "application/json" }, body: body() });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        const retry = res.headers.get("Retry-After");
        throw new Error(`${res.status}: ${data.detail || res.statusText}${retry ? ` (Retry-After ${retry} s)` : ""}`);
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        let cut;
        while ((cut = buffer.indexOf("\n\n")) >= 0) {
          const block = buffer.slice(0, cut);
          buffer = buffer.slice(cut + 2);
          const event = (block.match(/^event: (.*)$/m) || [])[1];
          const data = JSON.parse((block.match(/^data: (.*)$/m) || [, "{}"])[1]);
          const now = performance.now();
          if (event === "token") {
            if (first === null) { first = now; setChip("perf-ttft", `TTFT ${Math.round(first - start)} ms`); }
            count += 1;
            answer.textContent += data.text;
            const secs = (now - first) / 1000;
            setChip("perf-tps", `${secs > 0 ? (count / secs).toFixed(1) : "–"} tokens/s`);
            setChip("perf-chunks", `${count} chunks`);
          } else if (event === "done") {
            setChip("perf-total", `total ${Math.round(now - start)} ms · server TTFT ${data.ttft_ms} ms`);
          }
        }
      }
    } catch (err) {
      answer.innerHTML = `<span class="msg err" data-testid="perf-error">Error ${esc(err.message)}</span>`;
    }
    showUsage();
  });

  $("[data-testid=perf-cached]").addEventListener("click", async () => {
    try {
      const data = await api("/api/tutor/ask", { method: "POST", body: body() });
      setChip("perf-cache-status", `cache ${data.meta.cached ? "HIT" : "MISS"} · ${data.meta.latency_ms} ms`);
      answer.textContent = data.answer;
    } catch (err) {
      const retry = err.status === 429 ? " (rate limited)" : "";
      answer.innerHTML = `<span class="msg err" data-testid="perf-error">Error ${err.status || ""}: ${esc(err.message)}${retry}</span>`;
    }
    showUsage();
  });
  $("[data-testid=perf-clear-cache]").addEventListener("click", async () => {
    const data = await api("/api/cache", { method: "DELETE" });
    setChip("perf-cache-status", `cache cleared (${data.cleared})`);
  });
  $("[data-testid=perf-usage]").addEventListener("click", showUsage);
  showUsage();
}

// Phase 5: monitor page -----------------------------------------------------------------------
function initMonitor() {
  const form = $("[data-testid=monitor-form]");
  if (!form) return;
  const status = $("[data-testid=monitor-status]");
  const val = (id) => $(`#${id}`).value;
  const fmt = (v, pct) => v == null ? "–" : pct ? `${(v * 100).toFixed(1)}%` : (typeof v === "number" ? +v.toFixed(4) : v);
  const CHARTS = [["requests", "Requests"], ["error_rate", "Error rate", true], ["refusal_rate", "Refusal rate", true],
    ["latency_p95_ms", "p95 latency (ms)"], ["latency_p50_ms", "p50 latency (ms)"], ["cost_usd", "Cost (USD)"],
    ["thumbs_down_rate", "Thumbs-down rate", true], ["eval_pass_rate", "Online-eval pass rate", true],
    ["judged_quality", "Judged quality (1-5)"], ["guard_block_rate", "Guard block rate", true], ["drift_score", "Drift score (PSI)"]];

  function chart(buckets, key, title, pct) {
    const vals = buckets.map((b) => b[key]);
    const max = Math.max(...vals.filter((v) => v != null), pct ? 1 : 0) || 1;
    const w = 100 / Math.max(1, vals.length);
    const bars = vals.map((v, i) => {
      const h = v == null ? 2 : Math.max(1, (v / max) * 80);
      return `<rect class="bar ${v == null ? "none" : ""}" x="${i * w + w * 0.1}%" y="${88 - h}" width="${w * 0.8}%" height="${h}"><title>${esc(buckets[i].start)}: ${fmt(v, pct)}</title></rect>`;
    }).join("");
    return `<div class="chart" data-testid="chart-${key}"><h3>${esc(title)}</h3><svg viewBox="0 0 100 90" preserveAspectRatio="none" role="img" aria-label="${esc(title)}">${bars}</svg>` +
      `<div class="muted" style="font-size:.75rem">max ${fmt(max, pct)}</div></div>`;
  }

  async function refresh() {
    const dash = await api(`/api/monitor/dashboard?window_minutes=${val("mon-window")}&bucket_minutes=${val("mon-bucket")}`);
    const t = dash.totals;
    const tiles = [["requests", "requests"], ["error_rate", "error rate", true], ["refusal_rate", "refusals", true],
      ["latency_p50_ms", "p50 ms"], ["latency_p95_ms", "p95 ms"], ["tokens", "tokens"], ["cost_per_request_usd", "$/request"],
      ["thumbs_down_rate", "thumbs down", true], ["eval_pass_rate", "eval pass", true], ["judged_quality", "judged"],
      ["guard_block_rate", "guard blocks", true], ["drift_score", "drift (PSI)"]];
    $("[data-testid=totals]").innerHTML = tiles.map(([k, label, pct]) => `<span class="chip" data-testid="total-${k}">${label} ${fmt(t[k], pct)}</span>`).join("") +
      (dash.drift.level ? ` <span class="chip soon" data-testid="drift-level">${esc(dash.drift.level)}</span>` : "");
    $("[data-testid=charts]").innerHTML = CHARTS.map(([k, title, pct]) => chart(dash.buckets, k, title, pct)).join("");
    const al = await api("/api/monitor/alerts");
    $("[data-testid=alerts]").innerHTML = al.rules.map((a) => `<div class="alert-row" data-testid="alert" data-alert="${esc(a.name)}">
      <span class="stamp ${a.status === "firing" ? "fail" : "pass"}" data-testid="alert-status">${esc(a.status.toUpperCase())}</span>
      <strong>${esc(a.name)}</strong><span class="muted">${esc(a.metric)} ${esc(a.comparison)} ${a.threshold} · value ${fmt(a.value)} · n=${a.samples}/${a.min_samples} · ${a.window_minutes} min</span></div>`).join("") +
      (al.resolved.length ? `<p data-testid="alerts-resolved">Resolved: ${al.resolved.map((a) => esc(a.name)).join(", ")}</p>` : "");
  }

  async function act(fn) {
    try { status.textContent = "Working..."; status.textContent = await fn(); await refresh(); }
    catch (err) { status.innerHTML = `<span class="msg err" data-testid="monitor-error">Error ${err.status || ""}: ${esc(err.message)}</span>`; }
  }
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    act(async () => {
      const d = await api("/api/monitor/simulate", { method: "POST", body: JSON.stringify({
        n: +val("sim-n"), profile: val("sim-profile"), seed: +val("sim-seed"), spread_minutes: +val("sim-spread") }) });
      return `Simulated ${d.n} visits (${d.profile}, seed ${d.seed}): ${JSON.stringify(d.requests)}, errors ${JSON.stringify(d.errors)}, ratings ${JSON.stringify(d.ratings)}.`;
    });
  });
  $("[data-testid=eval-run]").addEventListener("click", () => act(async () => {
    const d = await api("/api/monitor/evaluate", { method: "POST", body: JSON.stringify({ sample_rate: 0.2, window_minutes: +val("mon-window") }) });
    return `Evaluated ${d.evaluated} of ${d.candidates} candidates; pass rate ${fmt(d.pass_rate, true)}.`;
  }));
  $("[data-testid=baseline-set]").addEventListener("click", () => act(async () => {
    const d = await api("/api/monitor/baseline", { method: "POST", body: JSON.stringify({ window_minutes: +val("mon-window") }) });
    return `Baseline stored from ${d.classified} classified questions.`;
  }));
  $("[data-testid=sim-clear]").addEventListener("click", () => act(async () => {
    const d = await api("/api/monitor/data", { method: "DELETE" });
    return `Deleted ${d.deleted_requests} simulated requests.`;
  }));
  $("[data-testid=mon-refresh]").addEventListener("click", () => act(async () => "Refreshed."));
  refresh().catch((err) => { status.textContent = `Error: ${err.message}`; });
}

// Phase 6: test generator and mutation score -------------------------------------------
function initTestgen() {
  const form = $("[data-testid=testgen-form]");
  if (!form) return;
  const pick = $("[data-testid=testgen-requirement]");
  const text = $("[data-testid=testgen-text]");
  const target = $("[data-testid=testgen-target]");
  const out = $("[data-testid=testgen-results]");
  const code = $("[data-testid=mutation-code]");
  const mout = $("[data-testid=mutation-results]");
  function fill() {
    const opt = pick.selectedOptions[0];
    text.value = opt.dataset.text;
    target.value = opt.dataset.target;
  }
  pick.addEventListener("change", fill);
  fill();
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!text.value.trim()) return;
    out.innerHTML = `<p class="muted">Generating...</p>`;
    const body = { requirement: text.value, target: target.value,
                   format: $("[data-testid=testgen-format]").value, n: +$("[data-testid=testgen-n]").value };
    try {
      const data = await api("/api/testgen", { method: "POST", body: JSON.stringify(body) });
      const m = data.meta;
      const rows = data.cases.map((c) => `<tr data-testid="testgen-case"><td class="mono">${esc(c.id)}</td>
        <td><span class="chip" data-testid="testgen-case-type">${esc(c.type)}</span></td><td>${esc(c.title)}</td>
        <td>${c.steps.map(esc).join("<br>")}</td><td>${esc(c.expected)}</td></tr>`).join("");
      const types = Object.entries(m.types).map(([k, v]) => `<div class="stat"><b>${v}</b><span>${esc(k)}</span></div>`).join("");
      const extra = data.code != null
        ? `<h3>pytest file</h3><pre class="code-card" data-testid="testgen-code">${esc(data.code)}</pre>`
        : data.gherkin != null ? `<h3>Gherkin</h3><pre class="code-card" data-testid="testgen-gherkin">${esc(data.gherkin)}</pre>` : "";
      out.innerHTML = `
        <div class="stats" data-testid="testgen-types">${types}</div>
        <div class="tbl"><table data-testid="testgen-cases"><thead><tr><th>Id</th><th>Type</th><th>Title</th><th>Steps</th><th>Expected</th></tr></thead><tbody>${rows}</tbody></table></div>
        ${extra}
        <div class="meta muted" data-testid="testgen-meta" style="font-size:.8rem">${esc(m.provider)} · ${esc(m.model)} · ${esc(m.prompt_version)} · ${m.n_returned} of ${m.n_requested} case(s) · ${m.latency_ms} ms · <a href="/traces/${m.trace_id}">trace #${m.trace_id}</a> · <a href="/requests/${esc(m.request_id)}">spans</a></div>`;
      if (data.code != null) code.value = data.code;
    } catch (err) {
      out.innerHTML = `<div class="msg err" data-testid="testgen-error">Error ${err.status || ""}: ${esc(err.message)}</div>`;
    }
  });
  $("[data-testid=mutation-form]").addEventListener("submit", async (e) => {
    e.preventDefault();
    const mutants = [...document.querySelectorAll("[data-testid=mutation-mutants] input:checked")].map((i) => i.value);
    if (!code.value.trim() || !mutants.length) {
      mout.innerHTML = `<div class="msg err" data-testid="mutation-error">Paste a pytest file and tick at least one mutant.</div>`;
      return;
    }
    mout.innerHTML = `<p class="muted" data-testid="mutation-running">Running ${mutants.length + 1} test run(s)...</p>`;
    try {
      const d = await api("/api/testgen/mutation", { method: "POST", body: JSON.stringify({ code: code.value, mutants }) });
      const score = d.mutation_score == null ? "n/a" : `${Math.round(d.mutation_score * 100)}%`;
      const rows = d.mutants.map((m) => `<tr data-testid="mutant-row"><td class="mono">${esc(m.flag)}</td>
        <td>${m.killed ? `<span class="stamp pass">KILLED</span>` : `<span class="stamp fail">SURVIVED</span>`}</td>
        <td class="mono">${esc((m.failed_tests || []).join(", ") || m.error || "")}</td></tr>`).join("");
      mout.innerHTML = `
        <div class="stats"><div class="stat"><b data-testid="mutation-score">${score}</b><span>mutation score</span></div>
          <div class="stat"><b>${d.baseline.passed}</b><span>passed on clean app</span></div>
          <div class="stat"><b>${d.baseline.failed}</b><span>failed on clean app</span></div></div>
        ${d.reason ? `<div class="msg err" data-testid="mutation-reason">${esc(d.reason)}</div>` : ""}
        ${(d.warnings || []).map((w) => `<div class="warn-box" data-testid="mutation-warning">${esc(w)}</div>`).join("")}
        ${rows ? `<div class="tbl"><table data-testid="mutation-table"><thead><tr><th>Mutant</th><th>Result</th><th>Tests that caught it</th></tr></thead><tbody>${rows}</tbody></table></div>` : ""}`;
    } catch (err) {
      mout.innerHTML = `<div class="msg err" data-testid="mutation-error">Error ${err.status || ""}: ${esc(err.message)}</div>`;
    }
  });
}

// Phase 6: synthetic data --------------------------------------------------------------
function initSynth() {
  const form = $("[data-testid=synth-form]");
  if (!form) return;
  const out = $("[data-testid=synth-results]");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const kind = $("[data-testid=synth-kind]").value;
    const topics = [...document.querySelectorAll("[data-testid=synth-topics] input:checked")].map((i) => i.value);
    const body = { kind, n: +$("[data-testid=synth-n]").value, seed: +$("[data-testid=synth-seed]").value };
    if (topics.length) body.topics = topics;
    out.innerHTML = `<p class="muted">Generating...</p>`;
    try {
      const d = await api("/api/synthdata", { method: "POST", body: JSON.stringify(body) });
      const cols = kind === "tutor_questions"
        ? ["id", "question", "topic", "language", "length", "typo"]
        : ["id", "name", "role", "experience_years", "topic", "goal", "background", "language", "english_level"];
      const rows = d.items.map((it) => `<tr data-testid="synth-item">${cols.map((c) => `<td>${esc(it[c])}</td>`).join("")}</tr>`).join("");
      const counts = (obj) => Object.entries(obj).map(([k, v]) => `<span class="chip">${esc(k)} ${v}</span>`).join(" ");
      out.innerHTML = `
        <div class="row" data-testid="synth-meta"><strong>${d.meta.n} item(s)</strong> · seed ${d.meta.seed} · topics ${counts(d.meta.topics)} · languages ${counts(d.meta.languages)}</div>
        <div class="tbl"><table data-testid="synth-table"><thead><tr>${cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${rows}</tbody></table></div>
        <details><summary>JSON</summary><pre class="code-card" data-testid="synth-json">${esc(JSON.stringify(d.items, null, 2))}</pre></details>`;
    } catch (err) {
      out.innerHTML = `<div class="msg err" data-testid="synth-error">Error ${err.status || ""}: ${esc(err.message)}</div>`;
    }
  });
}


// Classic ML service: defect triage model -------------------------------------------------------
function initML() {
  const box = $("[data-testid=ml-model-info]");
  if (!box) return;
  const pct = (v) => (v == null ? "n/a" : (v * 100).toFixed(1) + "%");
  const showModel = (m) => {
    const t = m.test_metrics;
    box.innerHTML = `
      <p><strong>${esc(m.model_version)}</strong> · seed ${esc(m.seed)} · threshold ${esc(m.threshold)} · ${m.n_features} features ·
      train ${m.training_data.n_train} / test ${m.training_data.n_test} of ${m.training_data.n_rows} rows</p>
      <p>Test split: accuracy ${pct(t.accuracy)} · precision ${pct(t.precision)} · recall ${pct(t.recall)} · F1 ${pct(t.f1)} · ROC AUC ${esc(t.roc_auc)}</p>
      <details><summary>Top weights and pipeline</summary><pre class="json" data-testid="ml-model-json">${esc(JSON.stringify({ top_weights: m.top_weights, pipeline: m.pipeline }, null, 2))}</pre></details>`;
  };
  const load = async () => {
    try { showModel(await api("/api/ml/model")); } catch (err) {
      box.innerHTML = `<div class="msg err">Error ${err.status || ""}: ${esc(err.message)}</div>`;
    }
  };
  load();
  $("[data-testid=ml-train-form]").addEventListener("submit", async (e) => {
    e.preventDefault();
    box.innerHTML = `<p class="muted">Training...</p>`;
    try {
      showModel(await api("/api/ml/train", { method: "POST", body: JSON.stringify({ seed: +$("[data-testid=ml-seed]").value }) }));
    } catch (err) {
      box.innerHTML = `<div class="msg err">Error ${err.status || ""}: ${esc(err.message)}</div>`;
    }
  });
  $("[data-testid=ml-predict-form]").addEventListener("submit", async (e) => {
    e.preventDefault();
    const out = $("[data-testid=ml-prediction]");
    const users = $("[data-testid=ml-users]").value.trim();
    const row = {
      title: $("[data-testid=ml-title]").value,
      component: $("[data-testid=ml-component]").value,
      language: $("[data-testid=ml-language]").value,
      reporter_type: $("[data-testid=ml-reporter]").value,
      crash: $("[data-testid=ml-crash]").checked,
      steps_count: +$("[data-testid=ml-steps]").value,
      affected_users: users === "" ? null : (Number.isNaN(+users) ? users : +users),
    };
    try {
      const p = await api("/api/ml/predict", { method: "POST", body: JSON.stringify(row) });
      out.innerHTML = `<p data-testid="ml-label"><span class="stamp ${p.label === "high" ? "fail" : "pass"}">${esc(p.label)}</span>
        probability high ${esc(p.probability_high)} (threshold ${esc(p.threshold)})</p>
        <pre class="json" data-testid="ml-prediction-json">${esc(JSON.stringify(p, null, 2))}</pre>`;
    } catch (err) {
      out.innerHTML = `<div class="msg err" data-testid="ml-error">Error ${err.status || ""}: ${esc(err.message)}</div>`;
    }
  });
  $("[data-testid=ml-report-form]").addEventListener("submit", async (e) => {
    e.preventDefault();
    const out = $("[data-testid=ml-report-results]");
    const kind = $("[data-testid=ml-report]").value;
    const dataset = $("[data-testid=ml-dataset]").value;
    out.innerHTML = `<p class="muted">Running...</p>`;
    try {
      let d;
      let summary = "";
      if (kind === "labels") {
        d = await api("/api/ml/labels/audit");
        const a = d.annotations;
        summary = `<p>Annotators agree on ${pct(a.percent_agreement)} of ${a.n} items, Cohen's kappa ${esc(a.cohen_kappa)}. ${d.suspect_labels.n_suspect} suspect training labels.</p>`;
      } else {
        d = await api(`/api/ml/${kind}`, { method: "POST", body: JSON.stringify({ dataset }) });
        if (kind === "evaluate") {
          const rows = d.slices.map((s) => `<tr data-testid="ml-slice"><td class="mono">${esc(s.slice)}</td><td>${s.n}</td><td>${pct(s.accuracy)}</td><td>${pct(s.recall)}</td><td>${pct(s.precision)}</td><td>${esc(s.accuracy_delta)}</td></tr>`).join("");
          summary = `<p>Overall accuracy ${pct(d.overall.accuracy)}, recall ${pct(d.overall.recall)}, precision ${pct(d.overall.precision)} on ${d.n_evaluated} rows.</p>
            <div class="tbl"><table><thead><tr><th>Slice</th><th>n</th><th>Accuracy</th><th>Recall</th><th>Precision</th><th>Delta</th></tr></thead><tbody>${rows}</tbody></table></div>`;
        } else if (kind === "drift") {
          const rows = d.features.map((f) => `<tr data-testid="ml-drift-feature"><td class="mono">${esc(f.feature)}</td><td>${esc(f.psi)}</td><td>${esc(f.status)}</td></tr>`).join("");
          summary = `<p>Drift detected: <strong>${d.drift_detected ? "yes" : "no"}</strong></p>
            <div class="tbl"><table><thead><tr><th>Feature</th><th>PSI</th><th>Status</th></tr></thead><tbody>${rows}</tbody></table></div>`;
        } else if (kind === "validate") {
          summary = `<p>${d.valid_rows} of ${d.n_rows} rows valid. Passed: <strong>${d.passed ? "yes" : "no"}</strong>${d.warnings.length ? " · warnings: " + esc(d.warnings.join(", ")) : ""}</p>`;
        } else {
          summary = `<p>${d.results.map((r) => `${esc(r.perturbation)} ${pct(r.flip_rate)}`).join(" · ")} of labels flipped.</p>`;
        }
      }
      out.innerHTML = `<div data-testid="ml-report-summary">${summary}</div>
        <details><summary>JSON</summary><pre class="json" data-testid="ml-report-json">${esc(JSON.stringify(d, null, 2))}</pre></details>`;
    } catch (err) {
      out.innerHTML = `<div class="msg err" data-testid="ml-error">Error ${err.status || ""}: ${esc(err.message)}</div>`;
    }
  });
}

function initNav() {
  const nav = document.querySelector(".nav");
  if (!nav) return;
  const toggle = nav.querySelector(".nav-toggle");
  const groups = [...nav.querySelectorAll("[data-nav-group]")];
  const setGroup = (g, open) => {
    g.classList.toggle("open", open);
    g.querySelector(".nav-btn").setAttribute("aria-expanded", String(open));
  };
  const closeGroups = (except) => groups.forEach((g) => { if (g !== except) setGroup(g, false); });
  const setPanel = (open) => {
    nav.classList.toggle("open", open);
    toggle.setAttribute("aria-expanded", String(open));
  };
  groups.forEach((g) => {
    const btn = g.querySelector(".nav-btn");
    btn.addEventListener("click", () => {
      const open = !g.classList.contains("open");
      closeGroups(g);
      setGroup(g, open);
    });
    btn.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        setGroup(g, true);
        const first = g.querySelector(".nav-menu a");
        if (first) first.focus();
      }
    });
    g.querySelector(".nav-menu").addEventListener("keydown", (e) => {
      const links = [...g.querySelectorAll(".nav-menu a")];
      const i = links.indexOf(document.activeElement);
      if (e.key === "ArrowDown") { e.preventDefault(); links[(i + 1) % links.length].focus(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); links[(i - 1 + links.length) % links.length].focus(); }
    });
  });
  toggle.addEventListener("click", () => setPanel(!nav.classList.contains("open")));
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    const openGroup = groups.find((g) => g.classList.contains("open"));
    const panelOpen = nav.classList.contains("open");
    if (!openGroup && !panelOpen) return;
    const focusBtn = openGroup && nav.contains(document.activeElement) ? openGroup.querySelector(".nav-btn") : null;
    closeGroups();
    if (panelOpen) { setPanel(false); if (getComputedStyle(toggle).display !== "none") toggle.focus(); }
    else if (focusBtn) focusBtn.focus();
  });
  document.addEventListener("click", (e) => {
    if (nav.contains(e.target)) return;
    closeGroups();
    setPanel(false);
  });
  nav.addEventListener("focusout", (e) => {
    if (e.relatedTarget && !nav.contains(e.relatedTarget)) { closeGroups(); }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initNav();
  initTestgen();
  initSynth();
  initML();
  initMonitor();
  initSecure();
  initGrader();
  initPerf();
  initRag();
  initAgent();
  initCoach();
  enhanceProse();
  initComplete();
  initTutor();
  initQuiz();
  initPlacement();
  initPlayground();
});
