// jobhunter app: list of every send, and the full message for the one you pick.
const $ = (s) => document.querySelector(s);
const FILTERS = [
  ['todo', 'To do'], ['ready', 'Ready'], ['due', 'Follow-ups due'], ['sent', 'Sent'],
  ['replied', 'Replied'], ['research', 'Researching'], ['closed', 'Closed'], ['all', 'All'],
];
const state = { data: null, filter: 'todo', q: '', selected: null, contact: 0 };

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const first = (name) => (name || '').split(' ')[0];

function toast(msg) {
  const t = $('#toast');
  t.textContent = msg; t.hidden = false;
  clearTimeout(toast.t); toast.t = setTimeout(() => (t.hidden = true), 1600);
}
async function copy(text, label) {
  try { await navigator.clipboard.writeText(text); toast(`Copied ${label}`); }
  catch { toast('Copy failed: select and copy by hand'); }
}

// The email is written to the first contact; for another contact, swap the greeting.
function bodyFor(c, i) {
  const body = c.email?.body || '';
  if (!i) return body;
  return body.replace(new RegExp(`^Hi ${first(c.contacts[0].name)},`), `Hi ${first(c.contacts[i].name)},`);
}
function noteFor(c, i) {
  const note = c.linkedin_note || '';
  if (!i) return note;
  return note.replace(new RegExp(`^Hi ${first(c.contacts[0].name)}`), `Hi ${first(c.contacts[i].name)}`);
}

function matches(c) {
  const f = state.filter;
  const ok = f === 'all' || (f === 'todo' ? (c.status === 'ready' || c.followup_due)
    : f === 'due' ? !!c.followup_due : c.status === f);
  if (!ok) return false;
  if (!state.q) return true;
  const hay = [c.company, c.one_liner, ...(c.contacts || []).map((p) => `${p.name} ${p.title} ${p.email}`)].join(' ').toLowerCase();
  return hay.includes(state.q.toLowerCase());
}

function renderStats() {
  const cs = state.data.companies;
  const n = (s) => cs.filter((c) => c.status === s).length;
  const contacted = n('sent') + n('replied') + n('closed');
  const due = cs.filter((c) => c.followup_due).length;
  const pct = Math.min(100, (contacted / state.data.goal) * 100);
  $('#stats').innerHTML = `
    <span><b>${contacted}</b> / ${state.data.goal} contacted</span>
    <span class="progress" aria-hidden="true"><i style="width:${pct}%"></i></span>
    <span><b>${n('ready')}</b> ready</span><span><b>${due}</b> follow-ups due</span>
    <span><b>${n('replied')}</b> replied</span><span><b>${cs.length}</b> companies</span>`;
}

function renderFilters() {
  const cs = state.data.companies;
  const count = (k) => cs.filter((c) => { const f = state.filter; state.filter = k; const m = matches(c); state.filter = f; return m; }).length;
  $('#filters').innerHTML = FILTERS.map(([k, label]) =>
    `<button data-f="${k}" aria-pressed="${state.filter === k}">${label} · ${count(k)}</button>`).join('');
}

function renderRows() {
  const rows = state.data.companies.filter(matches);
  $('#empty').hidden = rows.length > 0;
  $('#rows').innerHTML = rows.map((c) => {
    const p = c.contacts?.[0] || {};
    const due = c.followup_due ? `<br><span class="pill due">follow-up ${c.followup_due.n + 1} due</span>` : '';
    return `<tr data-slug="${esc(c.slug)}" aria-selected="${state.selected === c.slug}">
      <td><div class="co">${esc(c.company)}</div><div class="sub">${esc(c.stage)}</div></td>
      <td>${esc(p.name)}<div class="sub">${esc(p.title)}</div></td>
      <td>${p.email ? `<button class="copy" data-copy="${esc(p.email)}" data-label="email">${esc(p.email)}</button><span class="conf ${esc(p.email_confidence)}">${esc(p.email_confidence)}</span>` : '<span class="sub">none</span>'}</td>
      <td>${p.linkedin ? `<a href="${esc(p.linkedin)}" target="_blank" rel="noreferrer">LinkedIn ↗</a>` : ''}</td>
      <td>${c.page_url ? `<a href="${esc(c.page_url)}" target="_blank" rel="noreferrer">page ↗</a>` : '<span class="sub">none</span>'}</td>
      <td><span class="pill ${esc(c.status)}">${esc(c.status)}</span>${due}</td>
    </tr>`;
  }).join('');
}

function renderDetail() {
  const c = state.data.companies.find((x) => x.slug === state.selected);
  const el = $('#detail');
  if (!c) { el.innerHTML = '<p class="hint">Pick a company to see its message.</p>'; return; }
  const i = Math.min(state.contact, (c.contacts?.length || 1) - 1);
  const p = c.contacts?.[i] || {};
  const body = bodyFor(c, i);
  const subject = c.email?.subject || '';
  const mailto = `mailto:${encodeURIComponent(p.email || '')}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
  const due = c.followup_due;
  const followups = (c.followups || []).map((f, n) => `
      <h2>Follow-up ${n + 1}${due && due.n === n ? ' · due now' : ''} <button class="btn small" data-copy="${esc(f)}" data-label="follow-up">Copy</button></h2>
      <div class="msg">${esc(f)}</div>`).join('');
  const words = body.split(/\s+/).filter(Boolean).length;

  el.innerHTML = `
    <h1>${esc(c.company)}</h1>
    <p class="meta">${esc(c.stage)} · ${esc(c.hq)} · <span class="pill ${esc(c.status)}">${esc(c.status)}</span>
      ${c.sent_on ? ` · sent ${esc(c.sent_on)}` : ''}</p>
    <p style="margin-top:10px">${esc(c.one_liner)}</p>
    ${c.fit ? `<p class="meta" style="margin-top:6px">Fit: ${esc(c.fit)}</p>` : ''}
    ${c.blocked ? `<p class="warn">Blocked: ${esc(c.blocked)}</p>` : ''}
    ${(c.problems || []).length ? `<p class="warn">${esc(c.problems.join('; '))}</p>` : ''}
    <div class="links">
      ${c.page_url ? `<a href="${esc(c.page_url)}" target="_blank" rel="noreferrer">Their page ↗</a>` : ''}
      <a href="${esc(c.website)}" target="_blank" rel="noreferrer">Website ↗</a>
    </div>

    <h2>Send to</h2>
    ${(c.contacts || []).map((x, n) => `
      <div class="contact">
        <label><input type="radio" name="who" value="${n}" ${n === i ? 'checked' : ''}> <b>${esc(x.name)}</b> · ${esc(x.title)}</label>
        <div class="links">
          ${x.email ? `<button class="copy" data-copy="${esc(x.email)}" data-label="email">${esc(x.email)}</button><span class="conf ${esc(x.email_confidence)}">${esc(x.email_confidence)}</span>` : '<span class="sub">no email</span>'}
          ${x.linkedin ? `<a href="${esc(x.linkedin)}" target="_blank" rel="noreferrer">LinkedIn ↗</a>` : ''}
        </div>
      </div>`).join('')}

    <h2>Email · ${words} words
      <span><button class="btn small" data-copy="${esc(subject)}" data-label="subject">Copy subject</button>
      <button class="btn small" data-copy="${esc(body)}" data-label="email">Copy email</button></span></h2>
    <div class="msg"><div class="subject"><b>Subject:</b> ${esc(subject)}</div>${esc(body)}</div>

    <h2>LinkedIn note · ${noteFor(c, i).length}/300 <button class="btn small" data-copy="${esc(noteFor(c, i))}" data-label="LinkedIn note">Copy</button></h2>
    <div class="msg">${esc(noteFor(c, i))}</div>
    ${followups}

    <div class="actions">
      ${p.email ? `<a class="btn primary" href="${esc(mailto)}">Open in mail app</a>` : ''}
      ${c.status === 'ready' ? '<button class="btn primary" data-act="SEND">Mark sent</button>' : ''}
      ${due ? `<button class="btn primary" data-act="FOLLOWUP">Mark follow-up ${due.n + 1} sent</button>` : ''}
      ${['sent', 'ready'].includes(c.status) ? '<button class="btn" data-act="REPLIED">They replied</button>' : ''}
      ${c.status !== 'closed' ? '<button class="btn" data-act="CLOSE">Close</button>' : ''}
      ${['sent', 'replied', 'closed'].includes(c.status) ? '<button class="btn" data-act="UNDO">Undo → ready</button>' : ''}
    </div>

    <h2>Sources</h2>
    <div class="sources">${(c.sources || []).map((s) => `<a href="${esc(s)}" target="_blank" rel="noreferrer">${esc(s)}</a>`).join('')}</div>`;
}

function render() { renderStats(); renderFilters(); renderRows(); renderDetail(); }

async function load() {
  const r = await fetch('/data.json', { cache: 'no-store' });
  state.data = await r.json();
  $('#signout').hidden = !state.data.hosted;
  if (state.data.name) { $('.brand').textContent = `jobhunter · ${state.data.name}`; document.title = `jobhunter · ${state.data.name}`; }
  render();
}

async function act(kind) {
  const r = await fetch('/api/action', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ slug: state.selected, kind }),
  });
  const res = await r.json();
  if (!r.ok) return toast(res.error || 'Something went wrong');
  if (res.companies) state.data = res;
  else if (res.company) state.data.companies = state.data.companies.map((c) => (c.slug === res.company.slug ? res.company : c));
  toast(!res.applied ? 'Nothing to change' : state.data.hosted ? 'Saved to GitHub' : 'Saved');
  render();
}

document.addEventListener('click', (e) => {
  const cp = e.target.closest('[data-copy]');
  if (cp) { e.stopPropagation(); return copy(cp.dataset.copy, cp.dataset.label || 'text'); }
  const f = e.target.closest('[data-f]');
  if (f) { state.filter = f.dataset.f; return render(); }
  const a = e.target.closest('[data-act]');
  if (a) return act(a.dataset.act);
  if (e.target.closest('a')) return;
  const row = e.target.closest('tr[data-slug]');
  if (row) { state.selected = row.dataset.slug; state.contact = 0; render(); }
});
document.addEventListener('change', (e) => {
  if (e.target.name === 'who') { state.contact = Number(e.target.value); renderDetail(); }
});
$('#search').addEventListener('input', (e) => { state.q = e.target.value.trim(); renderFilters(); renderRows(); });

load().catch(() => {
  $('#detail').innerHTML = '<p class="warn">Can\'t load the data. Locally, start the app with: python3 scripts/app.py</p>';
});
