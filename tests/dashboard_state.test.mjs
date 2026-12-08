import test from 'node:test';
import assert from 'node:assert/strict';
import {initialState, held, receive, selectTheme, changeFilter, parameters, markNew} from '../static/state.mjs';
const data = (revision = 1) => ({revision, presentation: 'p' + revision, scope: {session: 'workshop'}});
test('cumulative audio overview is the initial director view', () => {
  const s = initialState(); assert.equal(s.view, 'overview'); assert.equal(s.filters.round, 'All'); assert.equal(s.filters.source, 'audio');
});
test('theme drilldown and view switches retain shared scope', () => {
  const s = initialState(); s.filters = {session: 'S', topic: 'PPP', table: 'T08', round: 'All', source: 'audio'};
  selectTheme(s, 'continuity'); assert.equal(s.view, 'cards'); s.view = 'path';
  assert.equal(parameters(s, false).get('theme'), 'continuity'); assert.equal(s.filters.table, 'T08'); assert.equal(s.filters.topic, 'PPP');
});
test('display pause retains visible data while new contributions are staged', () => {
  const s = initialState(); receive(s, data()); s.paused = true;
  assert.equal(receive(s, data(2)), false); assert.equal(s.data.revision, 1); assert.equal(s.pending.revision, 2); assert.equal(held(s), true);
});
test('inspecting source panels prevents automatic refresh replacement', () => {
  const s = initialState(); receive(s, data()); s.inspecting = true; s.openDetails.add('detail-e1');
  receive(s, data(2)); assert.equal(s.data.revision, 1); assert.ok(s.openDetails.has('detail-e1'));
  s.inspecting = false; assert.equal(held(s), true); // explicit new-contributions action still required
});
test('held view queries reference retained presentation, not live evidence', () => {
  const s = initialState(); receive(s, data()); s.paused = true; s.view = 'cards';
  assert.equal(parameters(s, false).get('presentation'), 'p1'); assert.equal(parameters(s, false).get('live'), '0');
});
test('source and round filters persist until the operator changes them', () => {
  const s = initialState(); changeFilter(s, 'source', 'sticky'); changeFilter(s, 'round', '2'); selectTheme(s, 'training', 'path');
  assert.equal(s.filters.source, 'sticky'); assert.equal(s.filters.round, '2');
  changeFilter(s, 'session', 'other'); assert.equal(s.filters.round, 'All'); assert.equal(s.filters.topic, 'All'); assert.equal(s.theme, '');
});
test('revision notification does not mutate the presented snapshot', () => {
  const s = initialState(); receive(s, data()); markNew(s, 2); assert.equal(s.waiting, true); assert.equal(s.data.revision, 1);
  s.paused = false; s.inspecting = false; receive(s, data(2), true); assert.equal(s.waiting, false); assert.equal(s.data.revision, 2);
});
