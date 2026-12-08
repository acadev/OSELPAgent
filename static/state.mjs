// Pure presentation state; recording, inference and sync run independently.
export function initialState() {
  return {data: null, pending: null, paused: false, inspecting: false, waiting: false,
    filters: {session: '', round: 'All', topic: 'All', table: 'All', source: 'audio'},
    view: 'overview', theme: '', offset: 0, focusEvent: '', openDetails: new Set()};
}
export function held(s) { return s.paused || s.inspecting || s.waiting; }
export function receive(s, data, explicit = false) {
  if (!explicit && s.data && held(s)) {
    s.pending = data; s.waiting = s.waiting || data.revision !== s.data.revision;
    return false;
  }
  s.data = data; s.pending = null; s.waiting = false;
  if (!s.filters.session) s.filters.session = data.scope.session;
  return true;
}
export function selectTheme(s, theme, view = 'cards') {
  s.theme = theme; s.view = view; s.offset = 0; s.focusEvent = '';
}
export function changeFilter(s, key, value) {
  s.filters[key] = value; s.offset = 0; s.focusEvent = '';
  if (key === 'session') {s.filters.round = 'All'; s.filters.table = 'All'; s.filters.topic = 'All'; s.theme = '';}
}
export function parameters(s, live) {
  return new URLSearchParams({...s.filters, view: s.view, theme: s.theme,
    event: s.focusEvent, offset: String(s.offset), limit: '24', live: live ? '1' : '0',
    ...(s.data ? {presentation: s.data.presentation} : {})});
}
export function markNew(s, revision) {
  if (s.data && revision !== s.data.revision) s.waiting = true;
}
