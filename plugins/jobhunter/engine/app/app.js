// jobhunter app: a send queue. Pick a company, check the message, send it yourself, mark it sent.
const $ = (s) => document.querySelector(s);
const TABS = [
  ['send', 'To send'], ['waiting', 'Waiting'], ['replied', 'Replied'],
  ['work', 'Needs work'], ['done', 'Skipped'], ['all', 'All'],
];
const DELIV = { verified: 0, likely: 1, unverified: 2, unchecked: 3, invalid: 4 };
const state = { data: null, tab: 'send', q: '', selected: null, contact: 0, form: null };

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const safeUrl = (u) => (/^https?:\/\//i.test(u || '') ? u : '');
const first = (name) => (name || '').split(' ')[0];
const deliv = (p) => p?.deliverability || 'unchecked';
const daysAgo = (iso) => {
  if (!iso) return '';
  const d = Math.round((Date.parse(state.data.today) - Date.parse(iso)) / 864e5);
  return d <= 0 ? 'today' : d === 1 ? 'yesterday' : `${d} days ago`;
};

function toast(msg) {
  const t = $('#toast');
  t.textContent = msg; t.hidden = false;
  clearTimeout(toast.t); toast.t = setTimeout(() => (t.hidden = true), 1800);
}
async function copy(text, label) {
  try { await navigator.clipboard.writeText(text); toast(`Copied ${label}`); }
  catch { toast('Copy failed: select the text and copy it by hand'); }
}

// Messages are written to the first contact; for another contact, swap the greeting.
const swapName = (text, c, i, sep) => (!i || !c.contacts?.[i] ? text
  : text.replace(new RegExp(`^Hi ${first(c.contacts[0].name)}${sep}`), `Hi ${first(c.contacts[i].name)}${sep}`));
const bodyFor = (c, i) => swapName(c.email?.body || '', c, i, ',');
const noteFor = (c, i) => swapName(c.linkedin_note || '', c, i, '');

const inTab = (c, tab) => ({
  send: c.status === 'ready' || !!c.followup_due,
  waiting: c.status === 'sent' && !c.followup_due,
  replied: c.status === 'replied',
  work: ['research', 'rewrite'].includes(c.status),
  done: ['skipped', 'closed'].includes(c.status),
  all: true,
}[tab]);

function matchesSearch(c) {
  if (!state.q) return true;
  const hay = [c.company, c.one_liner, c.stage, ...(c.contacts || []).map((p) => `${p.name} ${p.title} ${p.email}`)].join(' ').toLowerCase();
  return hay.includes(state.q.toLowerCase());
}

function sorted(list) {
  const rank = (c) => [
    c.followup_due ? 0 : 1,
    DELIV[deliv(c.contacts?.[0])] ?? 3,
    c.signal?.posted ? -Date.parse(c.signal.posted) : 0,
  ];
  return [...list].sort((a, b) => {
    const ra = rank(a), rb = rank(b);
    for (let i = 0; i < ra.length; i++) if (ra[i] !== rb[i]) return ra[i] - rb[i];
    return a.company.localeCompare(b.company);
  });
}
const visible = () => sorted(state.data.companies.filter((c) => inTab(c, state.tab) && matchesSearch(c)));

function renderKpis() {
  const cs = state.data.companies;
  const contacted = cs.filter((c) => ['sent', 'replied', 'closed'].includes(c.status)).length;
  const replied = cs.filter((c) => c.status === 'replied').length;
  const ready = cs.filter((c) => c.status === 'ready').length;
  const weekAgo = new Date(Date.parse(state.data.today) - 6 * 864e5).toISOString().slice(0, 10);
  const week = cs.filter((c) => c.sent_on && c.sent_on >= weekAgo).length;
  const rate = contacted ? Math.round((replied / contacted) * 100) : 0;
  const goal = state.data.goal || 100;
  $('#who').textContent = state.data.name ? `· ${state.data.name}` : '';
  $('#kpis').innerHTML = `
    <div class="goal"><div class="bar"><i style="width:${Math.min(100, (contacted / goal) * 100)}%"></i></div>
      <small>${contacted} of ${goal} contacted</small></div>
    <div class="kpi"><b>${ready}</b><span>Ready</span></div>
    <div class="kpi"><b>${week}</b><span>Sent this week</span></div>
    <div class="kpi"><b>${replied}</b><span>Replies</span></div>
    <div class="kpi"><b>${contacted ? rate + '%' : '–'}</b><span>Reply rate</span></div>`;
}

function renderTabs() {
  const cs = state.data.companies;
  $('#tabs').innerHTML = TABS.map(([k, label]) => {
    const n = cs.filter((c) => inTab(c, k)).length;
    return `<button data-tab="${k}" aria-pressed="${state.tab === k}">${label} ${n}</button>`;
  }).join('');
}

function statusBadge(c) {
  if (c.followup_due) return `<span class="badge s-due">Follow-up ${c.followup_due.n + 1} due</span>`;
  const label = { ready: 'Ready', sent: 'Sent', replied: 'Replied', research: 'Researching', rewrite: 'Rewriting', skipped: 'Skipped', closed: 'Closed' }[c.status] || c.status;
  return `<span class="badge s-${esc(c.status)}">${esc(label)}</span>`;
}
const delivBadge = (p) => {
  const d = deliv(p);
  const label = { verified: 'Verified', likely: 'Likely', unverified: 'Unverified', unchecked: 'Not checked', invalid: "Won't deliver" }[d] || d;
  return `<span class="badge b-${esc(d)}" title="${esc(p?.deliverability_note || '')}">${esc(label)}</span>`;
};

function renderCards() {
  const list = visible();
  const empty = $('#empty');
  empty.hidden = list.length > 0;
  if (!list.length) {
    empty.innerHTML = state.tab === 'send'
      ? '<b>Inbox zero.</b>Nothing to send right now. Run <code>/jobhunter:run</code> in Claude for more companies.'
      : '<b>Nothing here yet.</b>';
  }
  $('#cards').innerHTML = list.map((c) => {
    const p = c.contacts?.[0] || {};
    const hook = c.signal?.title ? `<div class="hook">↳ ${esc(c.signal.title)}${c.signal.posted ? ` · ${esc(daysAgo(c.signal.posted))}` : ''}</div>` : '';
    return `<li class="card" data-slug="${esc(c.slug)}" aria-selected="${state.selected === c.slug}" tabindex="0">
      <div class="card-top"><h3>${esc(c.company)}</h3>${statusBadge(c)}</div>
      <div class="meta">${esc(p.name || 'No contact')}${p.title ? ` · ${esc(p.title)}` : ''} · ${esc(c.stage || '')}</div>
      ${hook}
      <div>${delivBadge(p)}</div>
    </li>`;
  }).join('');
}

function renderDetail() {
  const el = $('#detail');
  const c = state.data.companies.find((x) => x.slug === state.selected);
  if (!c) { el.innerHTML = '<p class="hint">Pick a company on the left.</p>'; return; }
  const i = Math.min(state.contact, Math.max(0, (c.contacts?.length || 1) - 1));
  const p = c.contacts?.[i] || {};
  const body = bodyFor(c, i);
  const note = noteFor(c, i);
  const subject = c.email?.subject || '';
  const words = body.split(/\s+/).filter(Boolean).length;
  const mailto = `mailto:${encodeURIComponent(p.email || '')}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
  const due = c.followup_due;
  const sig = c.signal;
  const warnDeliv = deliv(p) === 'invalid'
    ? `<div class="warn bad">${esc(p.name)}'s address won't receive mail (${esc(p.deliverability_note || '')}). Pick another contact or ask for a rewrite.</div>`
    : deliv(p) === 'unverified' ? `<div class="warn">This address is a guess (${esc(p.deliverability_note || 'pattern guess')}). Sending is fine, but a bounce is possible.</div>` : '';

  el.innerHTML = `
    <div class="d-head">
      <div>
        <h1>${esc(c.company)}</h1>
        <div class="d-sub">${esc(c.one_liner || '')}</div>
        <div class="d-links">
          <span>${esc(c.stage || '')}${c.hq ? ` · ${esc(c.hq)}` : ''}</span>
          ${safeUrl(c.website) ? `<a href="${esc(c.website)}" target="_blank" rel="noreferrer">Website ↗</a>` : ''}
          ${safeUrl(c.page_url) ? `<a href="${esc(c.page_url)}" target="_blank" rel="noreferrer">Their page ↗</a>` : ''}
        </div>
      </div>
      ${statusBadge(c)}
    </div>
    ${sig?.title ? `<div class="signal"><b>Hook</b><span>${esc(sig.title)}${sig.posted ? ` · posted ${esc(daysAgo(sig.posted))}` : ''}</span>
      ${safeUrl(sig.url) ? `<a href="${esc(sig.url)}" target="_blank" rel="noreferrer">Open ↗</a>` : ''}</div>` : ''}
    ${c.fit ? `<p class="why"><b>Why you:</b> ${esc(c.fit)}</p>` : ''}
    ${c.build_idea?.title ? `<div class="idea"><div class="idea-k">What you'd build for them</div>
      <div class="idea-t">${esc(c.build_idea.title)}</div>
      ${c.build_idea.what ? `<p>${esc(c.build_idea.what)}</p>` : ''}
      ${c.build_idea.why ? `<p class="muted">${esc(c.build_idea.why)}${safeUrl(c.build_idea.source) ? ` <a href="${esc(c.build_idea.source)}" target="_blank" rel="noreferrer">source ↗</a>` : ''}</p>` : ''}
    </div>` : ''}
    ${c.blocked ? `<div class="warn">Blocked: ${esc(c.blocked)}</div>` : ''}
    ${c.status === 'rewrite' ? `<div class="warn">Rewrite requested${c.rewrite_note ? `: “${esc(c.rewrite_note)}”` : ''}. The next run will redo it.</div>` : ''}
    ${c.status === 'skipped' ? `<div class="warn">Skipped${c.skip_reason ? `: “${esc(c.skip_reason)}”` : ''}.</div>` : ''}
    ${(c.problems || []).length ? `<div class="warn bad">${esc(c.problems.join('; '))}</div>` : ''}

    <div class="block">
      <div class="block-head"><h2>Send to</h2>${c.contact_research ? `<span class="counter" title="${esc(c.contact_research)}">How we found them ⓘ</span>` : ''}</div>
      <div class="block-body people">
        ${(c.contacts || []).map((x, n) => `
          <div class="person ${n === i ? 'on' : ''}">
            <label><input type="radio" name="who" value="${n}" ${n === i ? 'checked' : ''}>
              <span><b>${esc(x.name)}</b> · ${esc(x.title || '')}</span></label>
            <span class="row">
              ${x.email ? `<button class="btn small ghost addr" data-copy="${esc(x.email)}" data-label="address">${esc(x.email)}</button>` : ''}
              ${delivBadge(x)}
              ${safeUrl(x.linkedin) ? `<a class="btn small" href="${esc(x.linkedin)}" target="_blank" rel="noreferrer">LinkedIn ↗</a>` : ''}
            </span>
            ${x.deliverability_note ? `<span class="note">${esc(x.deliverability_note)}</span>` : ''}
          </div>`).join('')}
      </div>
    </div>
    ${warnDeliv}

    ${due ? followupBlock(c, due) : ''}

    <div class="block">
      <div class="block-head"><h2>${due ? 'Original email' : 'Email'}</h2>
        <span class="row"><span class="counter ${words > 140 ? 'over' : ''}" id="wc">${words} words</span>
          <button class="btn small" data-copy-field="subject">Copy subject</button>
          <button class="btn small" data-copy-field="body">Copy email</button></span></div>
      <div class="block-body">
        <input class="field" id="f-subject" value="${esc(subject)}" aria-label="Subject" data-field="subject">
        <textarea class="field" id="f-body" aria-label="Email" data-field="body" ${i ? 'title="Edits save as the message to the first contact; the greeting adapts."' : ''}>${esc(body)}</textarea>
        ${c.edited_by_person ? '<span class="counter">Edited by you. Runs won’t overwrite it.</span>' : ''}
      </div>
    </div>

    <div class="block">
      <div class="block-head"><h2>LinkedIn note</h2>
        <span class="row"><span class="counter ${note.length > 300 ? 'over' : ''}" id="lc">${note.length}/300</span>
          <button class="btn small" data-copy-field="linkedin_note">Copy note</button></span></div>
      <div class="block-body"><textarea class="field short" id="f-linkedin_note" data-field="linkedin_note" aria-label="LinkedIn note">${esc(note)}</textarea></div>
    </div>

    ${!due && (c.followups || []).length ? followupBlock(c, null) : ''}

    ${(c.sources || []).length ? `<details class="block"><summary class="block-head"><h2>Sources</h2></summary>
      <div class="block-body sources">${c.sources.filter(safeUrl).map((s) => `<a href="${esc(s)}" target="_blank" rel="noreferrer">${esc(s)}</a>`).join('')}</div></details>` : ''}

    <div class="actionbar" id="actionbar">
      ${p.email && c.status === 'ready' ? `<a class="btn" href="${esc(mailto)}">Open in mail app</a>` : ''}
      ${c.status === 'ready' ? '<button class="btn primary" data-act="SEND">Mark sent <kbd>s</kbd></button>' : ''}
      ${due ? `<button class="btn primary" data-act="FOLLOWUP">Mark follow-up ${due.n + 1} sent</button>` : ''}
      ${['sent', 'ready'].includes(c.status) ? '<button class="btn win" data-act="REPLIED">They replied</button>' : ''}
      <span class="spacer"></span>
      ${['ready', 'research'].includes(c.status) ? '<button class="btn ghost" data-form="REWRITE">Rewrite…</button>' : ''}
      ${['ready', 'research', 'rewrite'].includes(c.status) ? '<button class="btn ghost" data-form="SKIP">Skip…</button>' : ''}
      ${c.status === 'sent' ? '<button class="btn ghost" data-act="CLOSE">Close</button>' : ''}
      ${['sent', 'replied', 'closed', 'skipped', 'rewrite'].includes(c.status) ? '<button class="btn ghost" data-act="UNDO">Undo</button>' : ''}
      ${state.form ? `<form class="inline-form" id="note-form">
        <input class="field" id="note-input" placeholder="${state.form === 'SKIP' ? 'Why skip? e.g. “no crypto”, “too big” (teaches future runs)' : 'What should change? e.g. “shorter”, “mention my Python work”'}" aria-label="Note">
        <button class="btn primary" type="submit">${state.form === 'SKIP' ? 'Skip' : 'Request rewrite'}</button>
        <button class="btn ghost" type="button" data-cancel>Cancel</button></form>` : ''}
    </div>`;
  if (state.form) $('#note-input')?.focus();
}

function followupBlock(c, due) {
  return `
    <div class="block">
      <div class="block-head"><h2>${due ? `Follow-up ${due.n + 1} is due: send this as a reply to your first email` : 'Follow-ups (sent as replies on day 4 and day 10)'}</h2></div>
      <div class="block-body">
        ${(c.followups || []).map((f, n) => (due && n !== due.n) ? '' : `
          <div class="row" style="justify-content:space-between"><span class="counter">Follow-up ${n + 1}</span>
            <button class="btn small" data-copy-field="followup${n + 1}">Copy</button></div>
          <textarea class="field short" data-field="followup${n + 1}" aria-label="Follow-up ${n + 1}">${esc(f)}</textarea>`).join('')}
      </div>
    </div>`;
}

function render() { renderKpis(); renderTabs(); renderCards(); renderDetail(); }

async function load() {
  const r = await fetch('/data.json', { cache: 'no-store' });
  state.data = await r.json();
  if (!state.selected) state.selected = visible()[0]?.slug || null;
  render();
}

async function post(path, payload) {
  const r = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
  const res = await r.json();
  if (!r.ok) { toast(res.error || 'Something went wrong'); return null; }
  if (res.companies) state.data = res;
  return res;
}

async function act(kind, note = '') {
  const before = visible().map((c) => c.slug);
  const idx = before.indexOf(state.selected);
  const res = await post('/api/action', { slug: state.selected, kind, note });
  if (!res) return;
  state.form = null;
  const msg = { SEND: 'Marked sent. Next one ↓', FOLLOWUP: 'Follow-up recorded', REPLIED: 'A reply! Book that call.', SKIP: 'Skipped. Future runs will learn from it.', REWRITE: 'The next run will rewrite it', CLOSE: 'Closed', UNDO: 'Undone' }[kind];
  toast(res.applied ? msg : 'Nothing to change');
  // Keep the flow going: after sending, jump to the next thing to send.
  if (res.applied && ['SEND', 'FOLLOWUP', 'SKIP', 'REWRITE'].includes(kind)) {
    const now = visible().map((c) => c.slug);
    state.selected = now.includes(state.selected) ? state.selected : (now[Math.min(idx, now.length - 1)] || null);
    state.contact = 0;
  }
  render();
}

async function saveField(field, value) {
  const c = state.data.companies.find((x) => x.slug === state.selected);
  if (!c) return;
  // Edits to a later contact's greeting are stored as the first contact's message.
  if (state.contact && field === 'body') value = value.replace(/^Hi [^,\n]+,/, `Hi ${first(c.contacts[0].name)},`);
  if (state.contact && field === 'linkedin_note') value = value.replace(/^Hi \S+/, `Hi ${first(c.contacts[0].name)}`);
  const current = { subject: c.email?.subject, body: c.email?.body, linkedin_note: c.linkedin_note,
    followup1: c.followups?.[0], followup2: c.followups?.[1] }[field];
  if ((current || '').trim() === value.trim()) return;
  if (await post('/api/edit', { slug: c.slug, field, value })) { toast('Saved your edit'); renderCards(); renderKpis(); }
}

function select(slug) { state.selected = slug; state.contact = 0; state.form = null; renderCards(); renderDetail(); }
function move(step) {
  const list = visible();
  if (!list.length) return;
  const i = list.findIndex((c) => c.slug === state.selected);
  select(list[Math.max(0, Math.min(list.length - 1, i + step))].slug);
  document.querySelector('.card[aria-selected="true"]')?.scrollIntoView({ block: 'nearest' });
}
const fieldValue = (f) => document.querySelector(`[data-field="${f}"]`)?.value ?? '';

document.addEventListener('click', (e) => {
  const t = e.target.closest('[data-tab],[data-copy],[data-copy-field],[data-act],[data-form],[data-cancel],.card');
  if (!t) return;
  if (t.dataset.tab) { state.tab = t.dataset.tab; state.form = null; const v = visible(); if (!v.some((c) => c.slug === state.selected)) state.selected = v[0]?.slug || null; return render(); }
  if (t.dataset.copy) return copy(t.dataset.copy, t.dataset.label || 'text');
  if (t.dataset.copyField) return copy(fieldValue(t.dataset.copyField), t.dataset.copyField.replace('_', ' '));
  if (t.dataset.act) return act(t.dataset.act);
  if (t.dataset.form) { state.form = t.dataset.form; return renderDetail(); }
  if (t.hasAttribute('data-cancel')) { state.form = null; return renderDetail(); }
  if (t.classList.contains('card')) return select(t.dataset.slug);
});
document.addEventListener('submit', (e) => {
  if (e.target.id !== 'note-form') return;
  e.preventDefault();
  act(state.form, $('#note-input').value);
});
document.addEventListener('change', (e) => {
  if (e.target.name === 'who') { state.contact = Number(e.target.value); renderDetail(); }
});
document.addEventListener('change', (e) => {
  if (e.target.dataset?.field) saveField(e.target.dataset.field, e.target.value);
});
document.addEventListener('input', (e) => {
  if (e.target.id === 'f-body') $('#wc').textContent = `${e.target.value.split(/\s+/).filter(Boolean).length} words`;
  if (e.target.id === 'f-linkedin_note') $('#lc').textContent = `${e.target.value.length}/300`;
});
document.addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey || /^(INPUT|TEXTAREA)$/.test(document.activeElement?.tagName)) {
    if (e.key === 'Enter' && document.activeElement?.classList.contains('card')) select(document.activeElement.dataset.slug);
    return;
  }
  const c = state.data?.companies.find((x) => x.slug === state.selected);
  if (e.key === 'j' || e.key === 'ArrowDown') { e.preventDefault(); move(1); }
  else if (e.key === 'k' || e.key === 'ArrowUp') { e.preventDefault(); move(-1); }
  else if (e.key === 'c' && c) copy(fieldValue('body'), 'email');
  else if (e.key === 'l' && c) copy(fieldValue('linkedin_note'), 'LinkedIn note');
  else if (e.key === 's' && c?.status === 'ready') act('SEND');
});
$('#search').addEventListener('input', (e) => { state.q = e.target.value.trim(); renderTabs(); renderCards(); });

load().catch(() => {
  $('#detail').innerHTML = '<p class="hint">Can’t load your data. Start the app from Claude with <code>/jobhunter:app</code>.</p>';
});
