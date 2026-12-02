"""Cumulative, source-grounded analytics. No model calls or inferred consensus."""
import re
import time
import uuid
from collections import Counter, defaultdict
from .core import CONCEPT_ALIASES, TOPICS

ALL = 'All'
STOP = set('a an the and or but if then than of to for from in on at by with without as is are was were be been being this that these those it its we our us they their them you your i me my should must could would can will may might need needs use using used make making create creating protect adapt transform halt stop retain keep improve across into through so also only more less very some any each every all work working national laboratory laboratories lab labs mission discussion table people says said'.split())
TOKEN = re.compile(r"[a-z]+(?:['’-][a-z]+)*")
MAX_CANDIDATES = 12000
CONCEPT_PATTERNS = {label: re.compile(r'\b(?:' + '|'.join(re.escape(a) for a in [label, *aliases]) + ')') for label, aliases in CONCEPT_ALIASES.items()}
ALIASES = tuple(a for label, aliases in CONCEPT_ALIASES.items() for a in [label, *aliases])


def load_roster(value):
    if not isinstance(value, dict) or not isinstance(value.get('session'), str) or not value['session'].strip():
        raise ValueError('Roster requires a session name')
    tables = value.get('tables')
    if not isinstance(tables, list) or not tables:
        raise ValueError('Roster requires a nonempty tables list')
    ids = set()
    for row in tables:
        if not isinstance(row, dict) or not isinstance(row.get('table'), str) or not row['table'].strip() or row.get('topic') not in TOPICS:
            raise ValueError('Each roster table needs a unique name and OPEX, Workforce, or PPP topic')
        if row['table'] in ids:
            raise ValueError('Duplicate table in roster')
        ids.add(row['table'])
    return {'session': value['session'], 'tables': [{'table': r['table'], 'topic': r['topic']} for r in tables]}


def concept_matches(text):
    text = text.lower()
    return {label for label, pattern in CONCEPT_PATTERNS.items() if pattern.search(text)}


def phrases(text):
    # Bound work per observation; phrases never cross punctuation/sentence boundaries.
    found = set()
    for sentence in re.split(r'[.!?;:\n]', text.lower()):
        words = TOKEN.findall(sentence)[:160]
        for size in (3, 2):
            for n in range(len(words) - size + 1):
                part = words[n:n + size]
                if any(w in STOP or len(w) < 3 for w in part):
                    continue
                phrase = ' '.join(part)
                if len(phrase) > 65 or any(alias in phrase for alias in ALIASES):
                    continue
                found.add(phrase)
                if len(found) >= 64:
                    return found
    return found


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
        for e in self.events.values():
            for label in concept_matches(e['text']):
                self.members[label].add(e['id']); self.kinds[label] = 'concept'
            for phrase in phrases(e['text']):
                if phrase not in candidates and len(candidates) >= MAX_CANDIDATES:
                    self.limited = True
                    continue
                candidates[phrase].add(e['id'])
        # A source-derived phrase becomes a candidate only when multiple tables use it
        # within a session. Opposing claims may share a subject; that is not agreement.
        repeated = {}
        for phrase, ids in candidates.items():
            by_session = defaultdict(set)
            for eid in ids:
                e = self.events[eid]; by_session[e['session']].add(e['table'])
            if any(len(tables) >= 2 for tables in by_session.values()):
                repeated[phrase] = ids
        # Prefer the most specific phrase when nested phrases have identical evidence.
        by_evidence = defaultdict(list)
        for phrase, ids in repeated.items():
            by_evidence[tuple(sorted(ids))].append(phrase)
        for same in by_evidence.values():
            for phrase in same:
                if any(phrase != other and phrase in other for other in same):
                    continue
                self.members[phrase] = repeated[phrase]; self.kinds[phrase] = 'phrase'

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
        configured = {r['table']: r['topic'] for r in roster}
        # Denominators include configured tables with no data, and observed rotating or
        # unconfigured assignments. Source filters do not erase expected coverage.
        assignments = {(r['table'], r['topic']) for r in roster}
        assignments |= {(e['table'], e['topic']) for e in base if rnd == ALL or e['round'] == rnd}
        scope_assignments = {(t, p) for t, p in assignments if (table == ALL or t == table) and (topic == ALL or p == topic)}
        table_ids = sorted({t for t, _ in scope_assignments})
        selected = [e for e in base if (rnd == ALL or e['round'] == rnd) and (topic == ALL or e['topic'] == topic)
                    and (table == ALL or e['table'] == table) and (source == ALL or e['source'] == source)]
        selected_ids = {e['id'] for e in selected}
        represented = {e['table'] for e in selected}
        cards = [c for c in self.cards if c['event_id'] in selected_ids]
        themes = []
        for label, ids in self.members.items():
            ids = ids & selected_ids
            if not ids:
                continue
            rows = [self.events[eid] for eid in sorted(ids)]
            tables = sorted({e['table'] for e in rows})
            topics = sorted({e['topic'] for e in rows})
            topic_coverage = {}
            for p in TOPICS:
                eligible = {t for t, assigned in scope_assignments if assigned == p}
                seen = {e['table'] for e in rows if e['topic'] == p}
                topic_coverage[p] = {'tables': sorted(seen), 'count': len(seen), 'total': len(eligible)}
            related = [c for eid in ids for c in self.event_cards[eid]]
            themes.append({'label': label, 'kind': self.kinds[label], 'table_count': len(tables),
                           'table_total': len(table_ids), 'tables': tables, 'topics': topics,
                           'observation_count': len(ids), 'event_ids': sorted(ids),
                           'topic_coverage': topic_coverage,
                           'paths': dict(Counter(c['path'] for c in related)),
                           'source_counts': dict(Counter(e['source'] for e in rows))})
        themes.sort(key=lambda t: (-t['table_count'], t['label']))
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
            reflections.append({'type': 'Cross-topic connection', 'theme': t['label'],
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
                            'tables': sorted(set(configured) | {e['table'] for e in base}), 'topics': TOPICS},
                'coverage': {'represented': len(represented), 'total': len(table_ids), 'configured': bool(roster),
                             'table_ids': table_ids, 'missing': sorted(set(table_ids) - represented),
                             'unexpected': sorted(represented - set(configured)) if roster else [],
                             'observations': len(selected), 'analyzed': len(selected_ids & self.analyzed),
                             'pending': len(selected_ids - self.analyzed), 'last_received_here': max(recent) if recent else None,
                             'fixture': bool(selected_ids & self.fixture_ids),
                             'sources': dict(Counter(e['source'] for e in selected))},
                'themes': [public_theme(t) for t in themes[:60]], 'theme_total': len(themes), 'shared_theme_total': sum(t['table_count'] >= 2 for t in themes), 'selected_theme': public_theme(chosen) if chosen else None,
                'reflections': reflections, 'cards': page_cards, 'events': page_events,
                'page': {'offset': offset, 'limit': limit, 'cards_total': len(related_cards), 'events_total': len(evidence)},
                'path': self.state['path'], 'reviews': reviews[:6],
                'alerts': {k: v for k, v in self.state['status'].items() if v.get('ok') is False},
                'method': {'sizing': 'Distinct tables, not mentions or votes', 'candidate_limit_reached': self.limited,
                           'phrase_rule': 'Source phrases of 2–3 words recurring at two tables in a session; subjects may contain opposing views.',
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
