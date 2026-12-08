import {initialState, held, receive, selectTheme, changeFilter, parameters, markNew} from '/state.mjs';

const s = initialState();
let token = sessionStorage.getItem('oselp-token') || '';
let busy = false, serial = 0;
const $ = id => document.getElementById(id);
function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function button(text, action, cls) {
  const node = el('button', text, cls); node.type = 'button'; node.onclick = action; return node;
}
function fill(id, values, labels = {}) {
  const select = $(id), old = s.filters[id];
  select.replaceChildren(...values.map(value => {const o = el('option', labels[value] || value); o.value = value; return o;}));
  if (values.includes(old)) select.value = old;
}
async function api(path, options = {}) {
  const response = await fetch(path, {...options, headers: {...(token ? {Authorization: 'Bearer ' + token} : {}), ...options.headers}});
  const body = await response.json();
  if (!response.ok) throw Error(response.status === 401 ? 'Token required. Use Connect with token.' : body.error || 'Server error ' + response.status);
  return body;
}
function release(presentation) {
  if (presentation) api('/api/release', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({presentation})}).catch(() => {});
}
function holdControls() {
  $('pause').textContent = held(s) ? 'Resume live' : 'Pause display updates';
  $('pause').setAttribute('aria-pressed', String(held(s)));
  $('health').textContent = $('health').textContent.replace(/^(Live display|Display held)/, held(s) ? 'Display held' : 'Live display');
  $('updates').hidden = !s.waiting && !s.pending;
  $('updates').textContent = 'New contributions available · update view';
}
async function load(live = false, explicit = true) {
  if (!explicit && busy) return;
  const ticket = ++serial;
  busy = true;
  try {
    const result = await api('/api/insights?' + parameters(s, live || !s.data));
    if (ticket !== serial) {if (result.presentation !== s.data?.presentation) release(result.presentation); return;}
    const previous = s.data?.presentation, previousPending = s.pending?.presentation;
    if (receive(s, result, explicit)) {
      if (previous && previous !== result.presentation) release(previous);
      if (previousPending && previousPending !== result.presentation && previousPending !== previous) release(previousPending);
      render();
    } else if (previousPending && previousPending !== result.presentation && previousPending !== previous) release(previousPending);
    holdControls();
  } catch (error) {
    if (ticket === serial) $('health').textContent = error.message + ' The last view is retained; recording and workers run separately.';
  } finally {if (ticket === serial) busy = false;}
}
async function poll() {
  if (!s.data || busy) return;
  try {
    const latest = await api('/api/revision');
    if (JSON.stringify(s.data.alerts) !== JSON.stringify(latest.alerts)) {s.data.alerts = latest.alerts; scopeAndCoverage(s.data);}
    if (held(s)) {markNew(s, latest.revision); holdControls(); return;}
    if (latest.revision !== s.data.revision) await load(true, false);
  } catch (error) {$('health').textContent = error.message + ' Last view retained.';}
}
function inspectDetails(id, title, children) {
  const d = el('details'); d.id = id;
  d.open = s.openDetails.has(id);
  d.append(el('summary', title), ...children);
  d.addEventListener('toggle', () => {
    if (d.open) s.openDetails.add(id); else s.openDetails.delete(id);
    s.inspecting = Boolean(document.querySelector('#content details[open], #evidence details[open]'));
    holdControls();
  });
  return d;
}
function goTheme(label, view = 'cards') {
  selectTheme(s, label, view); $('view').value = view; load(false);
}
function clearTheme() {s.theme = ''; s.offset = 0; s.focusEvent = ''; load(false);}
function card(c) {
  const d = el('article', undefined, 'card'); d.id = 'idea-' + c.id;
  d.append(el('div', `${c.topic} / ${c.table} / Round ${c.round} / ${c.speaker}`, 'meta'));
  const badges = el('div', undefined, 'badges');
  badges.append(el('span', c.path + ' · draft', 'badge'), el('span', c.stance, 'badge ' + c.stance), el('span', c.source, 'badge'));
  if (c.subject_origin) badges.append(el('span', c.subject_origin === 'model-source-phrase' ? 'subject inferred · draft' : c.subject_origin, 'badge'));
  d.append(badges, el('p', c.summary));
  d.append(inspectDetails('detail-' + c.id, 'Inspect source and attribution', [
    el('blockquote', c.quote),
    el('p', `Observation ${c.event_id} · ${c.start.toFixed(1)}–${c.end.toFixed(1)}s in this recording`, 'meta'),
    el('p', `Attribution: ${c.attribution} · ${c.mode}: ${c.model}`, 'meta')
  ]));
  return d;
}
function raw(e) {
  const d = el('article', undefined, 'card'); d.id = 'source-' + e.id;
  d.append(el('div', `${e.table} · ${e.topic} · Round ${e.round} · ${e.speaker} · ${e.source}`, 'meta'), el('p', e.text, 'source'));
  d.append(inspectDetails('raw-detail-' + e.id, 'Observation metadata', [el('p', `ID: ${e.id}`, 'meta'),
    el('p', `${e.start.toFixed(1)}–${e.end.toFixed(1)}s relative to recorder run · Attribution: ${e.attribution}`, 'meta')]));
  return d;
}
function panel(title, subtitle) {
  const node = el('section', undefined, 'panel');
  const head = el('div', undefined, 'section-head'), text = el('div');
  text.append(el('h2', title)); if (subtitle) text.append(el('p', subtitle));
  head.append(text); node.append(head); return node;
}
function metric(value, label, note) {
  const d = el('div', undefined, 'metric'); d.append(el('strong', value), el('span', label));
  if (note) d.append(el('span', note)); return d;
}
function scopeAndCoverage(data) {
  const c = data.coverage, scope = data.scope;
  $('scope').textContent = `${scope.session || 'No workshop data'} · ${scope.round === 'All' ? 'All rounds · cumulative' : 'Round ' + scope.round} · ${scope.topic === 'All' ? 'All subject areas' : scope.topic} · ${scope.table === 'All' ? 'All tables' : scope.table} · ${scope.source === 'All' ? 'All sources' : scope.source}`;
  $('notice').textContent = (c.fixture ? 'SCRIPTED DEMONSTRATION — fixture summaries are not model output. ' : '') +
    'Themes show subjects discussed, not collective agreement. PATH and stance labels are AI drafts. Unknown voices remain unknown.';
  $('coverage').replaceChildren(
    metric(`${c.represented} / ${c.total}`, 'Tables represented', c.configured ? 'Configured roster plus observed assignments' : 'Observed tables only; expected roster not configured'),
    metric(String(c.observations), 'Source observations', 'Unique records, not distinct ideas or votes'),
    metric(String(c.pending), 'Awaiting idea analysis', 'Phrase coverage can appear before summaries'),
    metric(String(data.shared_theme_total), 'Cross-table subjects', 'Within current filters')
  );
  const alerts = Object.entries(data.alerts), last = c.last_received_here ? new Date(c.last_received_here * 1000).toLocaleTimeString() : 'unknown for older records';
  const missing = c.missing.length ? ` No selected source data: ${c.missing.join(', ')}.` : '';
  const unexpected = c.unexpected.length ? ` Unconfigured tables: ${c.unexpected.join(', ')}.` : '';
  $('health').textContent = `${held(s) ? 'Display held' : 'Live display'} · Latest source first received here: ${last} · ${alerts.length} service alerts.${missing}${unexpected} Recording status is not inferred.`;
  if (alerts.length) $('health').textContent += ' ' + alerts.slice(0, 2).map(([key, value]) => `${key}: ${value.error || value.message || 'inspect service'}`).join(' | ');
  if (data.method.candidate_limit_reached) $('notice').textContent += ' Candidate-phrase indexing reached its bound; novel-phrase coverage may be incomplete.';
}
function cloud(data) {
  const p = panel('Themes discussed across tables', 'Phrase size shows breadth across tables. Select a subject to inspect its ideas and evidence.');
  const cloud = el('div', undefined, 'cloud');
  const top = data.themes.slice(0, 20);
  for (const theme of [...top].sort((a, b) => a.label.localeCompare(b.label))) {
    const b = button(theme.label, () => goTheme(theme.label), 'phrase' + (theme.kind === 'phrase' ? ' novel' : ''));
    const ratio = theme.table_total ? theme.table_count / theme.table_total : 0;
    b.style.fontSize = (1.05 + 1.55 * Math.sqrt(ratio)).toFixed(2) + 'rem';
    b.append(el('small', `${theme.table_count} / ${theme.table_total} tables`));
    b.title = `${theme.observation_count} source observations; ${theme.kind === 'phrase' ? 'recurring source phrase' : 'model-selected source phrase'}. Coverage is not agreement.`;
    cloud.append(b);
  }
  if (!top.length) cloud.append(el('p', 'Listening for source text. No subjects are represented in the selected scope yet.', 'empty'));
  p.append(cloud, el('p', 'Green: model-selected source phrases · Blue: lexical candidates from local conversations. Layout is alphabetical; size is table coverage. A subject can include opposing views.', 'legend'));
  const list = el('ol');
  for (const theme of top) {
    const li = el('li'); li.append(button(`${theme.label} — ${theme.table_count}/${theme.table_total} tables; ${theme.observation_count} observations`, () => goTheme(theme.label), 'text-button')); list.append(li);
  }
  p.append(inspectDetails('ranked-list', 'Ranked text alternative', [list]));
  if (data.theme_total > 20) p.append(el('p', `Showing 20 of ${data.theme_total} source subjects. Broader coverage ranks first; this is not an importance ranking.`, 'legend'));
  return p;
}
function reflections(data) {
  const p = panel('Points for reflection', 'Prompts for interpretation, drawn from the selected source record.');
  for (const r of data.reflections) {
    const d = el('article', undefined, 'reflection'); d.append(el('div', r.type, 'eyebrow'), el('p', r.text));
    if (r.theme) d.append(button('Inspect contributing ideas', () => goTheme(r.theme), 'text-button'));
    else if (r.event_id) d.append(button('Inspect source contribution', () => {
      s.theme = ''; s.view = 'raw'; s.offset = 0; s.focusEvent = r.event_id; $('view').value = 'raw'; load(false);
    }, 'text-button'));
    if (r.quote) d.append(el('blockquote', r.quote));
    p.append(d);
  }
  if (!data.reflections.length) p.append(el('p', 'Reflection points will appear as source evidence accumulates.', 'empty'));
  return p;
}
function matrix(data, expanded = false) {
  const p = panel('Where subjects appear', 'A filled cell means this table discussed the subject. It does not mean participants endorsed it. Empty cells mean no matching selected evidence.');
  const scroll = el('div', undefined, 'table-scroll'), table = el('table'), head = el('thead'), hr = el('tr');
  hr.append(el('th', 'Subject'));
  for (const id of data.coverage.table_ids) {
    const th = el('th', id + (data.coverage.missing.includes(id) ? ' · no data' : '')); th.scope = 'col'; hr.append(th);
  }
  head.append(hr); table.append(head); const body = el('tbody');
  for (const theme of data.themes.slice(0, expanded ? 40 : 12)) {
    const tr = el('tr'), name = el('th'); name.scope = 'row';
    name.append(button(theme.label, () => goTheme(theme.label), 'text-button')); tr.append(name);
    for (const id of data.coverage.table_ids) {
      const cell = el('td'), yes = theme.tables.includes(id);
      const b = button(yes ? 'Discussed' : '—', () => {
        s.filters.table = id; $('table').value = id; goTheme(theme.label);
      }, 'matrix-cell' + (yes ? '' : ' empty-cell'));
      b.disabled = !yes; b.setAttribute('aria-label', `${theme.label}, ${id}: ${yes ? 'discussed; inspect evidence' : 'no matching evidence'}`);
      cell.append(b); tr.append(cell);
    }
    body.append(tr);
  }
  table.append(body); scroll.append(table); p.append(scroll);
  if (!data.themes.length) p.append(el('p', 'No source subjects in the current filters.', 'empty'));
  return p;
}
function topicComparison(data) {
  const p = panel('Discovered subject areas', 'Inferred subjects use all eligible tables as the coverage denominator. Optional legacy topic assignments retain their configured groups; counts are not agreement.');
  const columns = data.scope.topic !== 'All' ? [data.scope.topic] : (data.options.comparison_topics || data.options.topics).filter(p => p !== 'Unassigned').slice(0, 8);
  const scroll = el('div', undefined, 'table-scroll'), table = el('table'), head = el('thead'), hr = el('tr');
  hr.append(el('th', 'Source theme')); for (const topic of columns) hr.append(el('th', topic)); head.append(hr); table.append(head);
  const body = el('tbody');
  for (const theme of data.themes.slice(0, 12)) {
    const tr = el('tr'); tr.append(el('th', theme.label));
    for (const topic of columns) {
      const c = theme.topic_coverage[topic], td = el('td'), d = el('div', undefined, 'topic-cell'), bar = el('span', undefined, 'bar'), fill = el('i');
      fill.style.width = (c.total ? 100 * c.count / c.total : 0) + '%'; bar.append(fill);
      const b = button(c.total ? `${c.count}/${c.total}` : '—', () => {
        s.filters.topic = topic; $('topic').value = topic; goTheme(theme.label);
      }, 'count-button'); b.disabled = !c.count;
      b.setAttribute('aria-label', `${theme.label}: ${c.count} of ${c.total} ${topic} tables; inspect ideas`);
      d.append(bar, b); td.append(d); tr.append(td);
    }
    body.append(tr);
  }
  table.append(body); scroll.append(table); p.append(scroll);
  if (!columns.length) p.append(el('p', 'Subject areas will appear after local analysis; lexical themes and raw transcripts remain available.', 'legend'));
  if (data.options.topics.length > 8) p.append(el('p', 'Showing up to eight subject columns; use the Subject area filter for the others.', 'legend'));
  return p;
}
function themePaths(data) {
  const t = data.selected_theme;
  if (!t) return null;
  const p = panel('PATH interpretations for this subject', 'Draft labels on related idea cards, not a consensus classification. Cards can share a source observation.');
  const badges = el('div');
  for (const [path, count] of Object.entries(t.paths)) badges.append(button(`${path} · ${count} cards`, () => {s.view = 'path'; $('view').value = 'path'; load(false);}, 'badge'));
  if (!Object.keys(t.paths).length) badges.append(el('p', 'Source evidence is available; idea cards have not been analyzed yet.'));
  p.append(badges); return p;
}
function pager(data, rawView = false) {
  const total = rawView ? data.page.events_total : data.page.cards_total;
  if (!total) return el('div');
  const p = el('div', undefined, 'pager'), offset = data.page.offset, limit = data.page.limit;
  const prev = button('Previous', () => {s.offset = Math.max(0, s.offset - limit); load(false);}); prev.disabled = offset === 0;
  const next = button('Next', () => {s.offset += limit; load(false);}); next.disabled = offset + limit >= total;
  p.append(prev, el('span', `${offset + 1}–${Math.min(offset + limit, total)} of ${total}`), next); return p;
}
function renderCards(data, content) {
  if (s.view === 'path') {
    content.append(el('p', 'Related idea cards grouped by AI-proposed PATH labels. Counts below refer to this page of cards.', 'legend'));
    const board = el('div', undefined, 'board');
    for (const path of [...Object.keys(data.path), 'Unresolved']) {
      const subset = data.cards.filter(c => c.path === path);
      if (path === 'Unresolved' && !subset.length) continue;
      const col = el('section', undefined, 'column' + (path === 'Unresolved' ? ' unresolved' : ''));
      col.append(el('h2', `${path} · ${subset.length}`), el('p', data.path[path] || 'Classification needs review.', 'definition'));
      subset.forEach(c => col.append(card(c))); board.append(col);
    }
    content.append(board);
  } else if (s.view === 'cards') {
    const p = themePaths(data); if (p) content.append(p);
    const grid = el('div', undefined, 'card-grid'); data.cards.forEach(c => grid.append(card(c))); content.append(grid);
  } else if (s.view === 'flow') {
    content.append(el('p', 'Recording-relative times are approximate across tables and restart at each recorder run. This view does not establish chronological influence.', 'legend'));
    for (const c of [...data.cards].sort((a, b) => a.start - b.start || a.id.localeCompare(b.id))) {
      const row = el('div', undefined, 'flow-row'); row.append(el('div', `${c.start.toFixed(1)}s · ${c.table} · R${c.round}`, 'meta'), card(c)); content.append(row);
    }
  } else {
    const groups = new Map();
    for (const c of data.cards) {
      const key = `${c.table} / Round ${c.round}` + (s.view === 'speakers' ? ` / ${c.speaker}` : ` / ${c.subject || c.topic}`);
      if (!groups.has(key)) groups.set(key, []); groups.get(key).push(c);
    }
    for (const [label, items] of groups) {
      const g = el('section', undefined, 'group'); g.append(el('h2', label));
      if (s.view === 'speakers') g.append(el('p', 'Speaker labels are local to a table and round; unknown speech is not a single identified person.', 'legend'));
      items.forEach(c => g.append(card(c))); content.append(g);
    }
  }
  if (!data.cards.length) content.append(el('p', 'No analyzed idea cards in this selection yet. Source evidence may already be available below or in Source observations.', 'empty'));
  content.append(pager(data));
}
function render() {
  const data = s.data; if (!data) return;
  fill('session', data.options.sessions);
  fill('round', ['All', ...data.options.rounds], {All: 'All rounds'});
  fill('table', ['All', ...data.options.tables], {All: 'All tables'});
  const subjectOptions = [...data.options.topics];
  const absentSubject = s.filters.topic !== 'All' && !subjectOptions.includes(s.filters.topic);
  if (absentSubject) subjectOptions.push(s.filters.topic);
  fill('topic', ['All', ...subjectOptions], {All: 'All subject areas', ...(absentSubject ? {[s.filters.topic]: s.filters.topic + ' (no current evidence)'} : {})});
  $('topic').value = s.filters.topic; $('source').value = s.filters.source; $('view').value = s.view;
  scopeAndCoverage(data);
  const selection = $('selection'); selection.hidden = !s.theme && !s.focusEvent;
  selection.replaceChildren();
  if (s.theme || s.focusEvent) {
    const d = el('div'); d.append(el('strong', s.theme || 'Selected source contribution'), el('div', 'Source context retained across views. Cards may include other ideas from the same observation.', 'meta'));
    selection.append(d, button('Clear subject filter', clearTheme));
    if (s.theme && !data.selected_theme) selection.append(el('span', 'No evidence for this subject in current filters.', 'meta'));
  }
  const content = $('content'); content.replaceChildren();
  if (s.view === 'overview') {
    const grid = el('div', undefined, 'overview-grid'); grid.append(cloud(data), reflections(data)); content.append(grid, matrix(data), topicComparison(data));
  } else if (s.view === 'comparison') content.append(matrix(data, true), topicComparison(data));
  else if (s.view === 'raw') {
    data.events.forEach(e => content.append(raw(e))); content.append(pager(data, true));
    if (!data.events.length) content.append(el('p', 'No source observations match these filters.', 'empty'));
  } else renderCards(data, content);
  const evidence = $('evidence'); evidence.replaceChildren(); evidence.hidden = !s.theme || s.view === 'raw';
  if (!evidence.hidden) {
    evidence.append(el('h2', 'Supporting source observations'), el('p', 'These excerpts retain the original conditions and negation. Related card summaries above are AI interpretations.', 'legend'));
    data.events.forEach(e => evidence.append(raw(e)));
    evidence.append(el('p', `Showing ${data.events.length} source excerpts from the current evidence page; use Source observations to browse all ${data.page.events_total}.`, 'meta'), button('Browse source evidence', () => {s.view = 'raw'; s.offset = 0; $('view').value = 'raw'; load(false);}));
  }
  $('experimental-section').hidden = !data.reviews.length;
  $('reviews').replaceChildren();
  if ($('experimental').checked) for (const t of data.reviews) {
    const d = el('article', undefined, 'card'); d.append(el('h3', `${t.concept} · Round ${t.round} · experimental`), el('p', t.review.summary), el('p', 'Unverified tension: ' + t.review.tension), el('p', 'Hypothetical opportunity: ' + t.review.opportunity)); $('reviews').append(d);
  }
  s.inspecting = Boolean(document.querySelector('#content details[open], #evidence details[open]'));
  holdControls();
  if (s.focusEvent) document.getElementById('source-' + s.focusEvent)?.scrollIntoView({block: 'center'});
}
async function resume() {
  s.paused = false; s.inspecting = false; s.waiting = false; s.openDetails.clear();
  const pending = s.pending?.presentation; s.pending = null;
  if (pending && pending !== s.data?.presentation) release(pending);
  await load(true);
}
$('pause').onclick = () => {
  if (!s.data) return;
  if (held(s)) resume();
  else {s.paused = true; holdControls(); scopeAndCoverage(s.data);}
};
$('updates').onclick = resume;
for (const key of ['session', 'round', 'topic', 'table', 'source']) $(key).onchange = () => {
  changeFilter(s, key, $(key).value); load(false);
};
$('view').onchange = () => {s.view = $('view').value; s.offset = 0; load(false);};
$('experimental').onchange = render;
$('auth').onclick = () => {
  const entered = prompt('Workshop token (operator setup)');
  if (entered === null) return;
  token = entered; sessionStorage.setItem('oselp-token', token); load(!s.data);
};
$('download').onclick = () => {
  if (!s.data) return;
  const a = el('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify({...s.data, export_note: 'Displayed scope and bounded evidence page; use CLI export for the full record.'}, null, 2)], {type: 'application/json'}));
  a.download = 'path-collective-view.json'; a.click(); URL.revokeObjectURL(a.href);
};
window.addEventListener('pagehide', () => {
  for (const presentation of new Set([s.data?.presentation, s.pending?.presentation].filter(Boolean))) {
    fetch('/api/release', {method: 'POST', keepalive: true, headers: {'Content-Type': 'application/json', ...(token ? {Authorization: 'Bearer ' + token} : {})}, body: JSON.stringify({presentation})}).catch(() => {});
  }
});
load(true); setInterval(poll, 5000);
