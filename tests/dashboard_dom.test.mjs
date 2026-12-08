// Browserless DOM integration of the real app module. Not a visual/browser QA substitute.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {pathToFileURL} from 'node:url';
import {JSDOM} from 'jsdom';

const PY = `
import json,sys
from oselp.analytics import Catalog,load_roster
from oselp.core import PATH
request=json.load(sys.stdin);phase=request['phase'];rows=json.load(open('examples/demo-eight-tables.json'))
events=[];cards=[]
for row in rows:
 e={**row['event']};events.append(e)
 for i,idea in enumerate(row['analysis']['ideas']):
  cards.append({**idea,**{k:e[k] for k in ('session','table','topic','round','speaker','source','start','end','attribution')},'event_id':e['id'],'id':e['id']+':'+str(i),'mode':'fixture','model':'scripted demonstration'})
if phase>=2:
 events.append({**events[0],'id':'live-new','text':'<img src=x onerror=alert(1)> Preserve safety reviews and independent judgment.','start':1000,'end':1001})
if phase==3:
 events=[e for e in events if e['table']!='T08'];ids={e['id'] for e in events};cards=[c for c in cards if c['event_id'] in ids]
roster=json.load(open('examples/demo-eight-roster.json'))
if phase==4:
 roster={'session':'DIRECTOR-DEMO','tables':[{'table':'T%02d'%i} for i in range(1,9)]}
 events=[];cards=[]
 for i,subject in enumerate(['neutron scattering','cryogenic refrigeration']):
  e={'id':'automatic-'+str(i),'session':'DIRECTOR-DEMO','table':'T01','round':'1','speaker':'unknown','source':'audio',
     'topic':subject,'subjects':[subject],'declared_topic':'Unassigned','text':subject.capitalize()+' requires careful measurements.',
     'start':i*20,'end':i*20+10,'attribution':'unknown'}
  events.append(e)
  cards.append({**e,'event_id':e['id'],'id':e['id']+':0','summary':e['text'],'quote':e['text'],
     'subject':subject,'subject_origin':'model-source-phrase','path':'Unresolved','stance':'proposal','concepts':[subject],'mode':'fixture','model':'fixture'})
state={'events':events,'cards':cards,'analyzed_event_ids':[c['event_id'] for c in cards],'fixture_event_ids':[e['id'] for e in events],'themes':[],'status':{},'path':PATH}
params={k:[v] for k,v in request['params'].items()}
r=Catalog(state,load_roster(roster),phase).query(params)
print(json.dumps({**r,'presentation':'phase-'+str(phase)}))
`;

test('actual dashboard renders, drills down, preserves filters and holds live updates', async () => {
  const dom = new JSDOM(readFileSync('static/index.html', 'utf8'), {url: 'http://localhost:8771'});
  const saved = Object.fromEntries(['window','document','sessionStorage','fetch','setInterval','prompt'].map(k => [k, globalThis[k]]));
  let phase = 1, interval;
  const cache = new Map();
  globalThis.window = dom.window; globalThis.document = dom.window.document;
  globalThis.sessionStorage = dom.window.sessionStorage;
  globalThis.prompt = () => '';
  globalThis.setInterval = callback => {interval = callback; return 1;};
  globalThis.fetch = async (path, options) => {
    const url = new URL(path, 'http://localhost:8771');
    let body = {};
    if (url.pathname === '/api/revision') body = {revision: phase, alerts: {}};
    else if (url.pathname === '/api/insights') {
      const params = Object.fromEntries(url.searchParams);
      const selected = params.live === '0' ? Number(params.presentation.split('-')[1]) : phase;
      const key = JSON.stringify([selected, params]);
      if (!cache.has(key)) {
        const result = spawnSync(process.env.PYTHON || 'python3', ['-c', PY], {input: JSON.stringify({phase: selected, params}), encoding: 'utf8'});
        assert.equal(result.status, 0, result.stderr); cache.set(key, JSON.parse(result.stdout));
      }
      body = structuredClone(cache.get(key));
    } else assert.equal(url.pathname, '/api/release');
    return {ok: true, json: async () => body};
  };
  const $ = id => document.getElementById(id);
  const settle = () => new Promise(resolve => setTimeout(resolve, 15));
  const change = async (id, value) => {$(id).value = value; $(id).dispatchEvent(new dom.window.Event('change')); await settle();};
  try {
    let code = readFileSync('static/app.js', 'utf8');
    code = code.replace("from '/state.mjs'", `from '${pathToFileURL(process.cwd() + '/static/state.mjs').href}'`);
    await import('data:text/javascript;base64,' + Buffer.from(code).toString('base64'));
    await settle();
    assert.equal($('view').value, 'overview'); assert.equal($('round').value, 'All');
    assert.match($('coverage').textContent, /8 \/ 8/);
    const phrase = [...document.querySelectorAll('.phrase')].find(n => n.firstChild.textContent === 'shared instrumentation');
    assert.ok(phrase); assert.match(phrase.textContent, /5 \/ 8/);
    phrase.click(); await settle();
    assert.equal($('view').value, 'cards'); assert.match($('selection').textContent, /shared instrumentation/);
    assert.ok(document.querySelectorAll('#content .card').length > 0);
    assert.match($('evidence').textContent, /Shared instrumentation/);
    await change('view', 'path'); assert.match($('content').textContent, /Protect/);
    const detail = document.querySelector('#content details');
    detail.open = true; detail.dispatchEvent(new dom.window.Event('toggle'));
    assert.equal($('pause').textContent, 'Resume live');
    phase = 2; await interval(); await settle();
    assert.equal($('updates').hidden, false);
    assert.match($('coverage').textContent, /26/); // live observation has not entered held view
    assert.equal(detail.open, true);
    // Explicit pause retains the old snapshot across arbitrary views and filters.
    // Resuming once applies latest evidence; pausing again retains revision 2.
    $('pause').click(); await settle(); assert.match($('coverage').textContent, /27/);
    $('pause').click(); assert.equal($('pause').textContent, 'Resume live');
    await change('view', 'raw'); assert.match($('selection').textContent, /shared instrumentation/);
    assert.equal($('round').value, 'All');
    const clear = [...$('selection').querySelectorAll('button')].find(b => b.textContent === 'Clear subject filter');
    clear.click(); await settle();
    assert.match($('content').textContent, /img src=x/); assert.equal(document.querySelector('#content img'), null);
    // Paging stays in the held revision.
    const next = [...document.querySelectorAll('.pager button')].find(b => b.textContent === 'Next');
    next.click(); await settle();
    assert.match($('content').textContent, /25–27 of 27/);
    await change('source', 'sticky'); assert.match($('coverage').textContent, /2/);
    await change('view', 'cards'); assert.equal($('source').value, 'sticky'); assert.equal($('round').value, 'All');
    await change('topic', 'PPP'); assert.equal($('source').value, 'sticky');
    await change('view', 'overview'); assert.equal($('topic').value, 'PPP');
    await change('source', 'manual'); assert.match($('content').textContent, /No subjects/);
    await change('topic', 'All'); await change('source', 'audio');
    phase = 3; await interval(); await settle();
    assert.match($('coverage').textContent, /8 \/ 8/); // missing-table update remains held
    $('pause').click(); await settle();
    assert.match($('coverage').textContent, /7 \/ 8/); assert.match($('health').textContent, /T08/);
    phase = 4; await interval(); await settle();
    const subjects = [...$('topic').options].map(o => o.value);
    assert.ok(subjects.includes('neutron scattering')); assert.ok(subjects.includes('cryogenic refrigeration'));
    assert.ok(!subjects.includes('OPEX'));
    await change('topic', 'cryogenic refrigeration'); await change('view', 'tables');
    assert.match($('content').textContent, /T01 \/ Round 1 \/ cryogenic refrigeration/);
    assert.ok(!$('content').textContent.includes('Neutron scattering requires'));

  } finally {
    dom.window.close();
    for (const [key, value] of Object.entries(saved)) {
      if (value === undefined) delete globalThis[key]; else globalThis[key] = value;
    }
  }
});
