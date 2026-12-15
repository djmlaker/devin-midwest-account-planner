"use strict";
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const money = v => v == null ? "—" : Math.abs(v) >= 1e9 ? `$${(v/1e9).toFixed(1)}B` : Math.abs(v) >= 1e6 ? `$${(v/1e6).toFixed(0)}M` : `$${v}`;
const pct = v => v == null ? "—" : `${(v*100).toFixed(1)}%`;
const fmtNum = v => v == null ? "—" : Number(v).toLocaleString();
const tierCls = t => t === "Tier 1" ? "t1" : t === "Tier 2" ? "t2" : "t3";
const DIM_LABEL = {engineering_scale:"Engineering scale", modernization:"Modernization pressure", ai_digital:"AI & digital intent", capacity:"Budget capacity", urgency:"Urgency & catalysts"};
const JOB_LABEL = {software:"Software engineering", data:"Data engineering", cloud_devops:"Cloud / DevOps", ai_ml:"AI / ML", security:"Security", qa:"QA / test automation", legacy:"Mainframe / COBOL", erp:"SAP / ERP", java_net:"Java / .NET"};

const state = {summary: null, meta: null, f: {q: "", states: new Set(), tier: "", industry: "", theme: "", uc: ""}, sort: {key: "rank", dir: 1}, cache: {}, tab: "overview", persona: 0};

async function api(path, opts) {
  const r = await fetch(path, opts);
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json();
}

async function loadSummary() {
  [state.summary, state.meta] = await Promise.all([api("/api/summary"), state.meta ? state.meta : api("/api/meta")]);
  $("#refreshBtn").hidden = !state.meta.allow_refresh;
  const g = state.summary.generated_at;
  $("#refreshed").textContent = g ? `Updated ${new Date(g).toLocaleString()}` : "No data yet";
}

function setNav(name) {
  document.querySelectorAll("[data-nav]").forEach(a => a.classList.toggle("active", a.dataset.nav === name));
}

async function route() {
  const h = location.hash.slice(1) || "/";
  if (!state.summary) await loadSummary();
  const m = h.match(/^\/account\/([\w-]+)/);
  if (m) { setNav(""); return renderAccount(m[1]); }
  if (h.startsWith("/heatmap")) { setNav("heatmap"); return renderHeatmap(); }
  if (h.startsWith("/method")) { setNav("method"); return renderMethod(); }
  setNav("accounts"); renderList();
}

/* ------------------------------------------------------------ ranked list */
function filtered() {
  const f = state.f, q = f.q.toLowerCase();
  let rows = state.summary.accounts.filter(a =>
    (!q || `${a.name} ${a.ticker} ${a.hq} ${a.industry} ${a.top_initiative} ${a.use_cases.join(" ")}`.toLowerCase().includes(q)) &&
    (!f.states.size || f.states.has(a.state)) && (!f.tier || a.tier === f.tier) && (!f.industry || a.industry === f.industry) &&
    (!f.theme || (a.themes[f.theme] || 0) >= 50) && (!f.uc || a.use_cases.includes(f.uc)));
  const {key, dir} = state.sort;
  const val = a => key === "name" ? a.name : key === "rev" ? (a.revenue || 0) : key === "jobs" ? (a.tech_jobs ?? -1) : key === "f500" ? a.f500_rank : key === "score" ? -a.score : a.rank;
  rows.sort((x, y) => { const a = val(x), b = val(y); return (a > b ? 1 : a < b ? -1 : 0) * dir; });
  return rows;
}

function renderList() {
  const S = state.summary, M = state.meta, acc = S.accounts;
  const tiers = t => acc.filter(a => a.tier === t).length;
  const industries = [...new Set(acc.map(a => a.industry))].sort();
  const ucs = [...new Set(acc.flatMap(a => a.use_cases))].sort();
  const ucCount = {}; acc.forEach(a => ucCount[a.top_use_case] = (ucCount[a.top_use_case] || 0) + 1);
  const topUc = Object.entries(ucCount).sort((a, b) => b[1] - a[1])[0];
  $("#view").innerHTML = `
    <h1>Ranked Devin opportunities</h1>
    <p class="muted">Strategic account plans for Fortune 500 companies headquartered in Minnesota, Illinois, Wisconsin and Iowa, ranked by fit for Cognition's Devin.</p>
    ${S.pending.length ? `<div class="notice">${S.pending.length} of ${M.universe} accounts have not been ingested yet (${S.pending.slice(0, 6).map(p => esc(p.name)).join(", ")}${S.pending.length > 6 ? "…" : ""}). Use “Refresh data” to fetch them.</div>` : ""}
    <section class="band">
      <div class="kpi"><b>${acc.length}</b><span>accounts analyzed</span></div>
      <div class="kpi"><b>${tiers("Tier 1")}</b><span>Tier 1 (score ≥ 65)</span></div>
      <div class="kpi"><b>${tiers("Tier 2")}</b><span>Tier 2 (45–65)</span></div>
      <div class="kpi"><b>${money(acc.reduce((s, a) => s + (a.revenue || 0), 0))}</b><span>combined revenue</span></div>
      <div class="kpi"><b>${fmtNum(acc.reduce((s, a) => s + (a.tech_jobs || 0), 0))}</b><span>open tech roles tracked</span></div>
      <div class="kpi"><b style="font-size:16px;line-height:1.3">${topUc ? esc(topUc[0]) : "—"}</b><span>most common lead use case</span></div>
    </section>
    <div class="card">
      <div class="filters">
        <input type="search" id="q" placeholder="Search company, initiative, use case…" value="${esc(state.f.q)}">
        <div class="chips" id="stateChips">${Object.entries(M.states).map(([k, v]) => `<button class="chip ${state.f.states.has(k) ? "on" : ""}" data-s="${k}" title="${v}">${k} · ${acc.filter(a => a.state === k).length}</button>`).join("")}</div>
        <select id="tier"><option value="">All tiers</option>${["Tier 1", "Tier 2", "Tier 3"].map(t => `<option ${state.f.tier === t ? "selected" : ""}>${t}</option>`).join("")}</select>
        <select id="industry"><option value="">All industries</option>${industries.map(i => `<option ${state.f.industry === i ? "selected" : ""}>${esc(i)}</option>`).join("")}</select>
        <select id="theme"><option value="">Any initiative</option>${Object.entries(M.themes).map(([k, t]) => `<option value="${k}" ${state.f.theme === k ? "selected" : ""}>${esc(t.label)}</option>`).join("")}</select>
        <select id="uc"><option value="">Any Devin use case</option>${ucs.map(u => `<option ${state.f.uc === u ? "selected" : ""}>${esc(u)}</option>`).join("")}</select>
      </div>
      <div class="tablewrap"><table>
        <thead><tr>
          <th data-k="rank">#</th><th data-k="name">Company</th><th data-k="score">Devin score</th><th>Tier</th>
          <th class="hide-sm">Top initiative</th><th class="hide-sm">Lead Devin use case</th>
          <th data-k="rev" class="r">Revenue</th><th data-k="jobs" class="r hide-sm">Tech roles</th><th data-k="f500" class="r hide-sm">F500</th><th class="hide-sm" title="SEC 10-K · earnings · 10-Q · jobs · news">Sources</th>
        </tr></thead>
        <tbody id="rows"></tbody>
      </table></div>
    </div>`;
  const draw = () => {
    const rows = filtered();
    $("#rows").innerHTML = rows.length ? rows.map(a => `
      <tr data-id="${a.id}">
        <td class="num">${a.rank}</td>
        <td class="co"><b>${esc(a.name)}</b><span>${esc(a.hq)} · ${esc(a.industry)}</span></td>
        <td><div class="scorecell"><b class="num">${a.score.toFixed(1)}</b><div class="bar"><i style="width:${a.score}%"></i></div></div></td>
        <td><span class="tier ${tierCls(a.tier)}">${a.tier}</span></td>
        <td class="hide-sm small">${esc(a.top_initiative || "—")}</td>
        <td class="hide-sm small">${esc(a.top_use_case || "—")}</td>
        <td class="r num">${money(a.revenue)}</td>
        <td class="r num hide-sm">${a.tech_jobs == null ? `<span class="muted" title="Careers site not publicly indexable">n/a</span>` : fmtNum(a.tech_jobs)}</td>
        <td class="r num hide-sm">${a.f500_rank}</td>
        <td class="hide-sm"><div class="dots">${["sec", "earnings", "tenq", "jobs", "news"].map(k => `<i class="${a.coverage[k] ? "on" : ""}" title="${k}"></i>`).join("")}</div></td>
      </tr>`).join("") : `<tr><td colspan="10" class="empty">No accounts match these filters.</td></tr>`;
  };
  draw();
  $("#q").oninput = e => { state.f.q = e.target.value; draw(); };
  ["tier", "industry", "theme", "uc"].forEach(id => $("#" + id).onchange = e => { state.f[id] = e.target.value; draw(); });
  $("#stateChips").onclick = e => { const s = e.target.dataset.s; if (!s) return; state.f.states.has(s) ? state.f.states.delete(s) : state.f.states.add(s); e.target.classList.toggle("on"); draw(); };
  document.querySelectorAll("th[data-k]").forEach(th => th.onclick = () => { const k = th.dataset.k; state.sort = {key: k, dir: state.sort.key === k ? -state.sort.dir : 1}; draw(); });
  $("#rows").onclick = e => { const tr = e.target.closest("tr[data-id]"); if (tr) location.hash = `#/account/${tr.dataset.id}`; };
}

/* ------------------------------------------------------------ account detail */
async function renderAccount(id) {
  $("#view").innerHTML = `<div class="empty">Loading account plan…</div>`;
  let a;
  try { a = state.cache[id] || (state.cache[id] = await api(`/api/accounts/${id}`)); }
  catch (e) { $("#view").innerHTML = `<a class="back" href="#/">← All accounts</a><div class="empty">This account has not been ingested yet.</div>`; return; }
  const c = a.company, s = a.score, p = a.plan;
  const tabs = [["overview", "Overview"], ["initiatives", "Initiatives"], ["usecases", "Devin use cases"], ["outreach", "Executive outreach"], ["discovery", "Discovery"], ["pilot", "Pilot plan"], ["signals", "Source signals"]];
  $("#view").innerHTML = `
    <a class="back" href="#/">← All accounts</a>
    <div class="acct-head">
      <div>
        <h1>${esc(c.name)} <span class="muted" style="font-size:18px">${esc(c.ticker || "")}</span></h1>
        <div class="meta">${esc(c.hq)} · ${esc(c.industry)} · Fortune 500 #${c.rank}</div>
      </div>
      <div class="bigscore">
        <div><div class="ring">${s.score.toFixed(1)}</div><div class="muted small">Devin score</div></div>
        <div><span class="tier ${tierCls(s.tier)}">${s.tier}</span><div class="muted small" style="margin-top:6px">Rank ${s.rank} of ${a.universe}</div></div>
        <a class="btn" href="/api/accounts/${id}/plan.md">Export plan (.md)</a>
        ${state.meta.allow_refresh ? `<button class="btn" id="reAcct">Refresh account</button>` : ""}
      </div>
    </div>
    <div class="tabs" id="tabs">${tabs.map(([k, l]) => `<button data-t="${k}" class="${state.tab === k ? "on" : ""}">${l}</button>`).join("")}</div>
    <div id="tabBody"></div>`;
  const draw = () => { $("#tabBody").innerHTML = TABS[state.tab](a); bindTab(a); };
  $("#tabs").onclick = e => { const t = e.target.dataset.t; if (!t) return; state.tab = t; document.querySelectorAll("#tabs button").forEach(b => b.classList.toggle("on", b.dataset.t === t)); draw(); };
  if ($("#reAcct")) $("#reAcct").onclick = () => startRefresh([id]);
  draw();
}

const quote = ev => ev ? `<blockquote>${esc(ev.text)}<cite>${ev.url ? `<a href="${esc(ev.url)}" target="_blank" rel="noopener">${esc(ev.source)}</a>` : esc(ev.source)}${ev.section ? ` · ${esc(ev.section)}` : ""}</cite></blockquote>` : "";

const TABS = {
  overview(a) {
    const p = a.plan, s = a.score, f = a.financials || {}, cov = a.coverage;
    return `<div class="grid2">
      <div class="card stack"><h2>Why Devin, why now</h2><ul class="clean why">${p.why_now.map(w => `<li>${esc(w)}</li>`).join("")}</ul>
        <div><h3>Lead play</h3><p>${p.use_cases[0] ? `<b>${esc(p.use_cases[0].name)}</b> — ${esc(p.use_cases[0].summary)}` : "—"}</p></div>
        <div><h3>Top initiatives</h3>${p.initiatives.slice(0, 6).map(i => `<span class="pill ${i.kind === "engineering" ? "eng" : "biz"}">${esc(i.label)}</span>`).join("")}</div>
      </div>
      <div class="stack">
        <div class="card"><h2>Score breakdown</h2><p class="muted small">Percentile vs. the other loaded accounts, weighted into the Devin score.</p>
          ${Object.entries(s.breakdown).map(([k, v]) => `<div class="brk"><span>${DIM_LABEL[k]} <span class="muted">(${Math.round(state.meta.weights[k] * 100)}%)</span></span><div class="bar"><i style="width:${v}%"></i></div><b class="num">${Math.round(v)}</b></div>`).join("")}
          ${s.eng_estimated ? `<p class="muted small">Engineering scale estimated from revenue and industry (no public job feed).</p>` : ""}</div>
        <div class="card"><h2>Financials</h2><div class="fin" style="margin-top:10px">
          <div><b>${money(f.revenue?.value)}</b><span>Revenue${f.revenue ? ` (FY ${f.revenue.period_end.slice(0, 4)})` : ""}</span></div>
          <div><b>${pct(f.revenue_growth)}</b><span>Revenue growth</span></div>
          <div><b>${money(f.net_income?.value)}</b><span>Net income</span></div>
          <div><b>${money(f.capex?.value)}</b><span>Capex</span></div>
          ${f.rnd ? `<div><b>${money(f.rnd.value)}</b><span>R&amp;D</span></div>` : ""}
          ${f.software_capex ? `<div><b>${money(f.software_capex.value)}</b><span>Software capex</span></div>` : ""}
          ${f.employees ? `<div><b>${fmtNum(f.employees.value)}</b><span>Employees</span></div>` : ""}
        </div></div>
        <div class="card"><h2>Leadership (from SEC filings)</h2>${a.executives.length ? `<ul class="clean">${a.executives.slice(0, 8).map(e => `<li><b>${esc(e.name)}</b><br><span class="muted small">${esc(e.title)}</span></li>`).join("")}</ul>` : `<p class="muted">No executive officers listed in the filings we parsed.</p>`}</div>
        <div class="card"><h2>Source coverage</h2><p class="small">${[["sec", "10-K"], ["earnings", "Earnings releases (8-K)"], ["tenq", "10-Q"], ["jobs", "Job postings"], ["news", "Technology news"]].map(([k, l]) => `<span class="pill" style="${cov[k] ? "" : "opacity:.45;text-decoration:line-through"}">${l}</span>`).join("")}</p><p class="muted small">Confidence ${Math.round(cov.confidence * 100)}% · fetched ${new Date(a.fetched_at).toLocaleString()}</p></div>
      </div></div>`;
  },
  initiatives(a) {
    const p = a.plan;
    const block = (title, list, kind) => `<div class="stack"><h2>${title}</h2>${list.length ? list.map(i => `
      <div class="ini"><header><h3>${esc(i.label)}</h3><div class="scorecell" style="min-width:140px"><div class="bar"><i style="width:${i.strength}%"></i></div><b class="num small">${Math.round(i.strength)}</b></div></header>
      ${i.evidence.length ? i.evidence.slice(0, 2).map(quote).join("") : `<p class="muted small">Signal comes from hiring and news rather than a single filing quote.</p>`}
      ${(i.news || []).slice(0, 2).map(n => `<div class="small"><span class="muted">News:</span> <a href="${esc(n.url)}" target="_blank" rel="noopener">${esc(n.title)}</a> <span class="muted">${esc(n.date || "")}</span></div>`).join("")}
      </div>`).join("") : `<p class="muted">No ${kind} signals detected.</p>`}</div>`;
    return `<div class="grid2">${block("Strategic business initiatives", p.business_initiatives, "business")}${block("Engineering & technology investments", p.engineering_investments, "engineering")}</div>
      ${a.investments.length ? `<div class="card" style="margin-top:16px"><h2>Disclosed investment statements</h2>${a.investments.slice(0, 6).map(quote).join("")}</div>` : ""}`;
  },
  usecases(a) {
    return `<div class="grid2">${a.plan.use_cases.map((u, i) => `<div class="uc stack">
      <div class="row"><h3>${i + 1}. ${esc(u.name)}</h3><span class="fit num">${u.fit}<span class="muted small"> fit</span></span></div>
      <p>${esc(u.summary)}</p>
      <div><b class="small">Driven by</b><br>${u.drivers.map(d => `<span class="pill">${esc(d)}</span>`).join("")}</div>
      <div><b class="small">First Devin tasks</b><ul>${u.tasks.map(t => `<li>${esc(t)}</li>`).join("")}</ul></div>
      <div class="small"><b>Measure:</b> ${esc(u.metric)}</div>
      ${quote(u.evidence)}
    </div>`).join("")}</div>`;
  },
  outreach(a) {
    const o = a.plan.outreach, i = Math.min(state.persona, o.length - 1), m = o[i];
    return `<div class="persona-tabs" id="personas">${o.map((x, k) => `<button class="chip ${k === i ? "on" : ""}" data-p="${k}">${esc(x.role)}</button>`).join("")}</div>
    <div class="grid2">
      <div class="card"><div class="row"><h2>Email to ${esc(m.recipient)}</h2><button class="btn copy" data-copy="email">Copy</button></div>
        <p class="small"><b>Subject:</b> ${esc(m.subject)}</p><pre class="email" id="c-email">Subject: ${esc(m.subject)}\n\n${esc(m.email)}</pre></div>
      <div class="stack">
        <div class="card"><div class="row"><h3>Follow-up</h3><button class="btn copy" data-copy="fu">Copy</button></div><pre class="email" id="c-fu">${esc(m.follow_up)}</pre></div>
        <div class="card"><div class="row"><h3>LinkedIn note</h3><button class="btn copy" data-copy="li">Copy</button></div><pre class="email" id="c-li">${esc(m.linkedin)}</pre></div>
        <div class="card"><h3>Call track</h3><ol>${m.call_track.map(t => `<li>${esc(t)}</li>`).join("")}</ol></div>
      </div></div>
    <p class="muted small">Names come from SEC filings; bracketed recipients need to be researched. Review every claim before sending.</p>`;
  },
  discovery(a) {
    const groups = {};
    a.plan.discovery_questions.forEach(q => (groups[q.theme] = groups[q.theme] || []).push(q.q));
    return `<div class="row" style="margin-bottom:12px"><p class="muted">Tailored to the initiatives detected in ${esc(a.company.name)}'s disclosures.</p><button class="btn copy" data-copy="disc">Copy all</button></div>
      <div class="grid2" id="c-disc">${Object.entries(groups).map(([t, qs]) => `<div class="card"><h3>${esc(t)}</h3><ol>${qs.map(q => `<li>${esc(q)}</li>`).join("")}</ol></div>`).join("")}</div>`;
  },
  pilot(a) {
    const pl = a.plan.pilot;
    return `<h2>${esc(pl.title)}</h2><div class="grid3" style="margin-top:14px">${pl.phases.map(ph => `<div class="card phase"><h3>${esc(ph.name)}</h3><ul>${ph.items.map(x => `<li>${esc(x)}</li>`).join("")}</ul></div>`).join("")}</div>
      <div class="card" style="margin-top:16px"><h3>Success criteria</h3><ul>${pl.success.map(x => `<li>${esc(x)}</li>`).join("")}</ul></div>`;
  },
  signals(a) {
    const j = a.jobs, max = j ? Math.max(1, ...Object.entries(j.counts).filter(([k]) => k !== "all").map(([, v]) => v || 0)) : 1;
    return `<div class="grid2">
      <div class="card stack"><h2>Job postings</h2>${j ? `<p class="muted small">${fmtNum(j.counts.all)} open roles on <a href="${esc(j.board)}" target="_blank" rel="noopener">careers site</a>; keyword matches by category:</p>
        ${Object.entries(JOB_LABEL).map(([k, l]) => `<div class="jobbar"><span>${l}</span><div class="bar"><i style="width:${(j.counts[k] || 0) / max * 100}%"></i></div><b class="num">${fmtNum(j.counts[k])}</b></div>`).join("")}
        <h3>Sample tech postings</h3><ul class="clean small">${(j.postings || []).slice(0, 12).map(x => `<li><a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a><br><span class="muted">${esc(x.location || "")} · ${esc(x.posted || "")} · ${esc(JOB_LABEL[x.category] || x.category)}</span></li>`).join("")}</ul>`
        : `<p class="muted">This company's careers site does not expose a public job API we can read, so engineering scale is estimated from revenue and industry.</p>`}</div>
      <div class="stack">
        <div class="card"><h2>Technology & business announcements</h2><ul class="clean small">${a.news.slice(0, 20).map(n => `<li><a href="${esc(n.url)}" target="_blank" rel="noopener">${esc(n.title)}</a><br><span class="muted">${esc(n.source || "")} · ${esc(n.date || "")}</span> ${n.themes.map(t => `<span class="pill">${esc(state.meta.themes[t]?.label || t)}</span>`).join("")}</li>`).join("") || `<li class="muted">No recent items.</li>`}</ul></div>
        <div class="card"><h2>Documents analyzed</h2><ul class="clean small">${a.documents.map(d => `<li><a href="${esc(d.url)}" target="_blank" rel="noopener">${esc(d.title)}</a> <span class="muted">· ${esc(d.type)} · ${fmtNum(d.chars)} chars</span></li>`).join("")}</ul></div>
      </div></div>`;
  },
};

function bindTab(a) {
  const pe = $("#personas");
  if (pe) pe.onclick = e => { const k = e.target.dataset.p; if (k == null) return; state.persona = +k; $("#tabBody").innerHTML = TABS.outreach(a); bindTab(a); };
  document.querySelectorAll("[data-copy]").forEach(b => b.onclick = async () => {
    const el = $("#c-" + b.dataset.copy);
    try { await navigator.clipboard.writeText(el.innerText); b.textContent = "Copied"; } catch { b.textContent = "Select & copy"; }
    setTimeout(() => b.textContent = b.dataset.copy === "disc" ? "Copy all" : "Copy", 1500);
  });
}

/* ------------------------------------------------------------ heatmap */
function renderHeatmap() {
  const M = state.meta, rows = [...state.summary.accounts].sort((a, b) => a.rank - b.rank), keys = Object.keys(M.themes);
  const cell = v => { const a = (v || 0) / 100; return `<td style="background:rgba(31,111,92,${(a * .85).toFixed(2)});color:${a > .55 ? "#fff" : "var(--text)"}" title="${Math.round(v || 0)}">${v ? Math.round(v) : ""}</td>`; };
  $("#view").innerHTML = `<h1>Initiative heatmap</h1><p class="muted">Strength of each strategic theme in public disclosures and news, as a percentile across accounts. Click a row for its plan.</p>
    <div class="card tablewrap"><table class="heat"><thead><tr><th style="writing-mode:initial;transform:none;height:auto">Account</th>${keys.map(k => `<th>${esc(M.themes[k].label)}</th>`).join("")}</tr></thead>
    <tbody>${rows.map(a => `<tr data-id="${a.id}"><td class="name"><b>${a.rank}.</b> ${esc(a.name)} <span class="muted">${a.state}</span></td>${keys.map(k => cell(a.themes[k])).join("")}</tr>`).join("")}</tbody></table></div>`;
  $("tbody").onclick = e => { const tr = e.target.closest("tr[data-id]"); if (tr) location.hash = `#/account/${tr.dataset.id}`; };
}

function renderMethod() {
  const W = state.meta.weights;
  $("#view").innerHTML = `<h1>Methodology</h1><div class="grid2" style="margin-top:16px">
    <div class="card stack"><h2>Ingestion</h2><ul>
      <li><b>10-K / 10-Q</b> — latest annual and quarterly reports from SEC EDGAR; Business, MD&amp;A, risk factors and cybersecurity sections are parsed.</li>
      <li><b>Earnings reports</b> — 8-K filings with Item 2.02 and their press-release exhibits.</li>
      <li><b>Financials</b> — revenue, growth, net income, capex, R&amp;D and software capex from SEC XBRL company facts.</li>
      <li><b>Job postings</b> — public Workday careers APIs, counted by technology category (software, data, cloud, AI/ML, security, QA, mainframe, SAP, Java/.NET).</li>
      <li><b>Technology announcements</b> — Google News over the last 120 days, filtered to company-specific technology headlines.</li>
    </ul><p class="muted small">Data refreshes automatically every ${state.meta.refresh_hours} hours, or on demand.</p></div>
    <div class="card stack"><h2>Ranking</h2><p>Each dimension is a percentile across the loaded accounts, then weighted:</p>
      ${Object.entries(W).map(([k, v]) => `<div class="brk"><span>${DIM_LABEL[k]}</span><div class="bar"><i style="width:${v * 400}%"></i></div><b class="num">${Math.round(v * 100)}%</b></div>`).join("")}
      <ul class="small"><li><b>Engineering scale</b>: tech job volume (or revenue × industry tech intensity when no job feed).</li>
      <li><b>Modernization pressure</b>: legacy, cloud, ERP, security, M&amp;A and compliance signals plus mainframe/SAP hiring.</li>
      <li><b>AI &amp; digital intent</b>: AI, data, digital and developer-productivity signals.</li>
      <li><b>Budget capacity</b>: revenue, capex and R&amp;D.</li><li><b>Urgency</b>: revenue growth or decline, cost programs and recent tech news.</li></ul>
      <p class="small">Tier 1 ≥ 65 · Tier 2 ≥ 45 · Tier 3 &lt; 45. Lower public-data coverage slightly discounts the score.</p></div>
    <div class="card stack"><h2>Use-case mapping</h2><p>Initiatives and hiring signals map to ${Object.keys(state.meta.use_cases).length} Devin plays:</p>${Object.values(state.meta.use_cases).map(u => `<span class="pill">${esc(u)}</span>`).join("")}</div>
    <div class="card stack"><h2>Outreach &amp; discovery</h2><p>For each account, the lead initiative, its strongest quote and the top use case drive persona-specific emails, LinkedIn notes, call tracks, discovery questions and a 30/60/90-day pilot plan. Executive names come from the 10-K's executive officer list.</p></div>
  </div>`;
}

/* ------------------------------------------------------------ refresh */
let poll;
async function startRefresh(ids) {
  const r = await api("/api/refresh", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({ids, force: !!ids})});
  if (!r.started) alert(r.reason);
  watchStatus();
}
async function watchStatus() {
  clearTimeout(poll);
  const st = await api("/api/status"), bar = $("#statusBar"), btn = $("#refreshBtn");
  if (st.running) {
    bar.hidden = false; btn.disabled = true;
    bar.textContent = `Refreshing public data: ${st.done}/${st.total} accounts · working on ${st.current.join(", ") || "…"}`;
    poll = setTimeout(watchStatus, 3000);
  } else if (!bar.hidden) {
    bar.textContent = `Refresh finished${Object.keys(st.errors).length ? ` with ${Object.keys(st.errors).length} errors` : ""}.`;
    btn.disabled = false; state.cache = {}; state.summary = null;
    setTimeout(() => bar.hidden = true, 4000); route();
  }
}
$("#refreshBtn").onclick = () => { if (confirm("Re-fetch filings, jobs and news for all accounts? This takes several minutes.")) startRefresh(null); };
window.addEventListener("hashchange", () => { if (!location.hash.startsWith("#/account")) state.tab = state.tab; route(); window.scrollTo(0, 0); });
window.addEventListener("unhandledrejection", e => { $("#view").innerHTML = `<div class="empty">Something went wrong loading data: ${esc(e.reason?.message || e.reason)}</div>`; });
route(); watchStatus();
