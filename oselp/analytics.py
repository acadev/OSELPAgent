"""Cumulative, source-grounded analytics. No model calls or inferred consensus."""
import time
import uuid
from collections import Counter, defaultdict
from .subjects import UNASSIGNED, automatic, grounded, phrases

ALL = 'All'
MAX_CANDIDATES = 12000


def load_roster(value):
    if not isinstance(value, dict) or not isinstance(value.get('session'), str) or not value['session'].strip():
        raise ValueError('Roster requires a session name')
    tables = value.get('tables')
    if not isinstance(tables, list) or not tables:
        raise ValueError('Roster requires a nonempty tables list')
    ids = set()
    for row in tables:
        if not isinstance(row, dict) or not isinstance(row.get('table'), str) or not row['table'].strip() or not isinstance(row.get('topic',UNASSIGNED),str) or len(row.get('topic',UNASSIGNED))>80:
            raise ValueError('Each roster entry needs a unique table name; topic is optional legacy metadata')
        if row['table'] in ids:
            raise ValueError('Duplicate table in roster')
        ids.add(row['table'])
    return {'session': value['session'], 'tables': [{'table': r['table'], 'topic': r.get('topic',UNASSIGNED)} for r in tables]}


class Catalog:
    def __init__(self, state, roster, revision, receipts=None):
        self.state, self.roster, self.revision = state, roster, revision
        self.receipts = receipts or {}
        self.events = {e['id']: e for e in state['events']}
        self.cards = state['cards']
        self.event_cards = defaultdict(list)
        for card in self.cards:
            self.event_cards[card['event_id']].append(card)
        self.analyzed = set(state.get('analyzed_event_ids', []))
        self.fixture_ids = set(state.get('fixture_event_ids', []))
        self.members = defaultdict(set)
        self.kinds = {}
        self.limited = False
        candidates = defaultdict(set)
        # The model selects source-backed phrases, without a preset subject vocabulary.
        for card in self.cards:
            event = self.events.get(card['event_id'])
            if not event:
                continue
            for raw in [card.get('subject',''), *card.get('concepts',[])]:
                label = grounded(raw,event['text'])
                if label and not automatic(label):
                    self.members[label].add(event['id'])
                    self.kinds[label] = 'subject' if raw==card.get('subject') else self.kinds.get(label,'keyword')
        # Lexical fallback is available inside a single table, before model inference.
        for e in self.events.values():
            for phrase in sorted(phrases(e['text'])):
                if phrase not in candidates and len(candidates) >= MAX_CANDIDATES:
                    self.limited = True
                    continue
                candidates[phrase].add(e['id'])
        # Suppress nested lexical variants with identical evidence, retaining model
        # subjects/keywords and useful single words. No semantic synonym merging.
        by_evidence = defaultdict(list)
        for phrase, ids in candidates.items():
            by_evidence[tuple(sorted(ids))].append(phrase)
        for same in by_evidence.values():
            for phrase in same:
                if phrase not in self.members and ' ' in phrase and any(phrase != other and phrase in other for other in same):
                    continue
                self.members[phrase].update(candidates[phrase])
                self.kinds.setdefault(phrase,'phrase')

    def query(self, params):
        get = lambda k, default=ALL: params.get(k, [default])[0]
        session = get('session', '')
        sessions = sorted({e['session'] for e in self.events.values()} | ({self.roster['session']} if self.roster else set()))
        if not session and sessions:
            session = sessions[-1]
        rnd, topic, table, source = (get(k, 'audio' if k == 'source' else ALL) for k in ('round', 'topic', 'table', 'source'))
        theme = get('theme', '')
        base = [e for e in self.events.values() if e['session'] == session]
        roster = self.roster['tables'] if self.roster and self.roster['session'] == session else []
        configured = {r['table']: r.get('topic',UNASSIGNED) for r in roster}
        subjects = lambda e: e.get('subjects') or [e.get('topic',UNASSIGNED)]
        topics = sorted({p for e in base for p in subjects(e)})
        provided_topics = {r['topic'] for r in roster if not automatic(r.get('topic',''))}
        topics = sorted(set(topics) | provided_topics)
        # Denominators include configured tables with no data, and observed rotating or
        # unconfigured assignments. Source filters do not erase expected coverage.
        assignments = {(r['table'], r['topic']) for r in roster}
        assignments |= {(e['table'], p) for e in base if rnd == ALL or e['round'] == rnd for p in subjects(e)}
        scope_assignments = {(t,p) for t,p in assignments if (table == ALL or t == table) and (topic not in provided_topics or p==topic)}
        table_ids = sorted({t for t, _ in scope_assignments})
        selected = [e for e in base if (rnd == ALL or e['round'] == rnd) and (topic == ALL or topic in subjects(e))
                    and (table == ALL or e['table'] == table) and (source == ALL or e['source'] == source)]
        selected_ids = {e['id'] for e in selected}
        represented = {e['table'] for e in selected}
        cards = [c for c in self.cards if c['event_id'] in selected_ids and (topic==ALL or c['topic']==topic)]
        selected_card_ids={c['id'] for c in cards}
        subject_tables=defaultdict(set)
        for e in selected:
            for subject in subjects(e):
                if not automatic(subject): subject_tables[subject].add(e['table'])
        comparison_topics=[topic] if topic!=ALL else sorted(topics,key=lambda p:(-len(subject_tables[p]),p))[:8]
        digest_counts=Counter((c['table'],c['topic']) for c in cards)
        themes = []
        for label, ids in self.members.items():
            ids = ids & selected_ids
            if not ids:
                continue
            rows = [self.events[eid] for eid in sorted(ids)]
            tables = sorted({e['table'] for e in rows})
            theme_topics = sorted({p for e in rows for p in subjects(e) if not automatic(p)})
            topic_coverage = {}
            for p in comparison_topics:
                eligible = {t for t, assigned in scope_assignments if assigned == p} if p in provided_topics else set(table_ids)
                seen = {e['table'] for e in rows if p in subjects(e)}
                topic_coverage[p] = {'tables': sorted(seen), 'count': len(seen), 'total': len(eligible)}
            related = [c for eid in ids for c in self.event_cards[eid] if c['id'] in selected_card_ids]
            themes.append({'label': label, 'kind': self.kinds[label], 'table_count': len(tables),
                           'table_total': len(table_ids), 'tables': tables, 'topics': theme_topics,
                           'observation_count': len(ids), 'event_ids': sorted(ids),
                           'topic_coverage': topic_coverage,
                           'paths': dict(Counter(c['path'] for c in related)),
                           'source_counts': dict(Counter(e['source'] for e in rows))})
        themes.sort(key=lambda t: (-t['table_count'], {'subject':0,'keyword':1,'phrase':2}[t['kind']], -t['observation_count'], -len(t['label'].split()), t['label']))
        # A theme filter carries between views, while summary measures keep the global
        # selected scope so operators can return from evidence to collective context.
        chosen = next((t for t in themes if t['label'] == theme), None)
        evidence_ids = set(chosen['event_ids']) if chosen else (set() if theme else selected_ids)
        focus_event = get('event', '')
        if focus_event:
            evidence_ids &= {focus_event}
        evidence = sorted([e for e in selected if e['id'] in evidence_ids], key=lambda e: (e['round'], e['table'], e['start'], e['id']))
        related_cards = [c for c in cards if c['event_id'] in evidence_ids]
        related_cards.sort(key=lambda c: (c['round'], c['table'], c['start'], c['id']))
        try:
            offset = max(0, int(get('offset', '0'))); limit = min(60, max(1, int(get('limit', '24'))))
        except ValueError:
            raise ValueError('Invalid page offset or limit')
        view = get('view', 'overview')
        reflections = []
        broad = [t for t in themes if t['table_count'] >= 2]
        if broad:
            t = broad[0]
            reflections.append({'type': 'Across the room', 'theme': t['label'],
                                'text': f"{t['label'].capitalize()} appears at {t['table_count']} of {t['table_total']} tables in this scope. Shared discussion does not establish agreement."})
        cross = [t for t in broad if len(t['topics']) >= 2]
        if cross:
            t = cross[0]
            reflections.append({'type': 'Cross-subject connection', 'theme': t['label'],
                                'text': f"{t['label'].capitalize()} appears in {', '.join(t['topics'])}. Compare the source conditions before drawing a collective conclusion."})
        concerns = [c for c in cards if c['stance'] in ('concern', 'disagreement')]
        if concerns:
            c = sorted(concerns, key=lambda c: c['id'])[0]
            reflections.append({'type': 'Concern to retain · AI draft', 'event_id': c['event_id'],
                                'text': c['summary'], 'table': c['table'], 'quote': c['quote']})
        local = [t for t in themes if t['table_count'] == 1]
        if local:
            t = local[0]
            reflections.append({'type': 'One-table contribution', 'theme': t['label'],
                                'text': f"{t['label'].capitalize()} is represented at {t['tables'][0]} only in this scope. Limited coverage is not a measure of importance."})
        page_events = evidence[offset:offset + limit] if view == 'raw' or theme else []
        page_cards = related_cards[offset:offset + limit] if view != 'raw' and view != 'overview' else []
        # Keep source evidence available when a theme has no analyzed cards yet.
        if theme:
            page_events = evidence[offset:offset + limit]
        recent = [self.receipts[eid] for eid in selected_ids if eid in self.receipts]
        event_card_ids = {c['id'] for c in cards}
        reviews = [t for t in self.state['themes'] if t.get('review') and t['session'] == session
                   and (rnd == ALL or t['round'] == rnd) and set(t['card_ids']).issubset(event_card_ids)
                   and (not theme or t['concept'] == theme)]
        public_theme = lambda t: {k:v for k,v in t.items() if k != 'event_ids'}
        return {'revision': self.revision, 'scope': {'session': session, 'round': rnd, 'topic': topic, 'table': table, 'source': source, 'theme': theme, 'event': focus_event},
                'options': {'sessions': sessions, 'rounds': sorted({e['round'] for e in base}),
                            'tables': sorted(set(configured) | {e['table'] for e in base}), 'topics': topics, 'comparison_topics':comparison_topics},
                'coverage': {'represented': len(represented), 'total': len(table_ids), 'configured': bool(roster),
                             'table_ids': table_ids, 'missing': sorted(set(table_ids) - represented),
                             'unexpected': sorted(represented - set(configured)) if roster else [],
                             'observations': len(selected), 'analyzed': len(selected_ids & self.analyzed),
                             'pending': len(selected_ids - self.analyzed), 'last_received_here': max(recent) if recent else None,
                             'fixture': bool(selected_ids & self.fixture_ids),
                             'sources': dict(Counter(e['source'] for e in selected))},
                'themes': [public_theme(t) for t in themes[:60]], 'theme_total': len(themes), 'shared_theme_total': sum(t['table_count'] >= 2 for t in themes), 'selected_theme': public_theme(chosen) if chosen else None,
                'reflections': reflections, 'cards': page_cards, 'events': page_events,
                'subject_summaries':[{'subject':p,'table':t,'card_count':count} for (t,p),count in sorted(digest_counts.items())],
                'page': {'offset': offset, 'limit': limit, 'cards_total': len(related_cards), 'events_total': len(evidence)},
                'path': self.state['path'], 'reviews': reviews[:6],
                'alerts': {k: v for k, v in self.state['status'].items() if v.get('ok') is False},
                'method': {'sizing': 'Distinct tables, not mentions or votes', 'candidate_limit_reached': self.limited,
                           'phrase_rule': 'Open-vocabulary source keywords and phrases, discovered inside each table; subjects may contain opposing views.',
                           'topic_basis': 'Inferred subjects use all eligible tables as denominator; optional legacy assignments use their configured groups.',
                           'scope': 'Cumulative within selected session/round filters; no temporal momentum or agreement score.'}}


class AnalyticsService:
    """One live index per revision, with bounded retained immutable presentation views.

    Display holds do not pause recording. Retained views let operators switch filters,
    views and pages against the exact held data, rather than accidentally showing newer
    evidence. Clients release replaced views; abandoned ones expire after one hour.
    """
    def __init__(self, store, roster=None):
        self.store, self.roster = store, roster
        self.live = None
        self.presentations = {}

    def current(self):
        revision = self.store.revision()
        if self.live is None or self.live.revision != revision:
            from .core import snapshot
            self.live = Catalog(snapshot(self.store), self.roster, revision, self.store.receipts())
        return self.live

    def query(self, params):
        now = time.monotonic()
        self.presentations = {k: v for k, v in self.presentations.items() if now - v[1] < 3600}
        token = params.get('presentation', [''])[0]
        live = params.get('live', ['1'])[0] == '1'
        if live:
            catalog = self.current()
            if token in self.presentations and self.presentations[token][0] is catalog:
                pass
            else:
                if len(self.presentations) >= 32:
                    raise ValueError('Too many retained views; close unused dashboards or resume/reload later')
                token = uuid.uuid4().hex
        else:
            if token not in self.presentations:
                raise LookupError('Held view expired or server restarted. Resume live to reconnect.')
            catalog = self.presentations[token][0]
        self.presentations[token] = (catalog, now)
        result=catalog.query(params)
        if live:
            result['alerts']={k:v for k,v in self.store.statuses().items() if v.get('ok') is False}
        return {**result, 'presentation': token}
