# Collective overview and idea-card operating guide

The dashboard now opens with a cumulative director-facing overview. The existing idea cards, PATH board, table/voice digests, timeline and source records remain available through the View selector. Recording, transcription, model workers and peer synchronization use the same commands as before; only the coordinator's optional roster flag is new.

## Try the eight-table demonstration

Use a new demonstration database rather than a live workshop file. The demo contains 28 scripted observations across eight tables, three topics, two rounds, two sticky notes, conditions, concerns and disagreement. Summaries are fixture text, not fresh model output. It does not record your microphone or run a model.

Windows PowerShell, from the repository root:

```powershell
.\.venv\Scripts\python.exe -m oselp --db data\director-demo.sqlite3 demo --eight-tables
.\.venv\Scripts\python.exe -m oselp --db data\director-demo.sqlite3 serve --port 8767 --roster examples\demo-eight-roster.json
```

Mac, from the repository root:

```bash
.venv/bin/python -m oselp --db data/director-demo.sqlite3 demo --eight-tables
.venv/bin/python -m oselp --db data/director-demo.sqlite3 serve --port 8767 --roster examples/demo-eight-roster.json
```

Use `python3` instead of `.venv/bin/python` on a development Mac without a virtual environment. The core dashboard server has no third-party Python dependencies. Open **http://localhost:8767**. If the server terminal has `OSELP_TOKEN` set, use Connect with token. A previously open server needs to be restarted to load the new backend; refresh the page to load the new assets.

Start with All rounds, All topics, All tables, Audio transcripts. In this fixture, “shared instrumentation” demonstrates a recurring phrase outside the fixed vocabulary. Select it, inspect the cards and sources, switch to PATH board, and return to the overview. Choose All sources to include the two scripted stickies.

## Configure the real eight-table roster

Copy and edit [the example roster](../examples/workshop-eight-tables.json). Its session, table IDs and topic assignments must match your recorder commands. Use the same roster file on any server where you want expected-table coverage displayed. It is an explicit server configuration; synchronization does not distribute it automatically.

Example structure:

```json
{
  "session": "OSELP-LIVE",
  "tables": [
    {"table": "T01", "topic": "OPEX"},
    {"table": "T02", "topic": "OPEX"},
    {"table": "T03", "topic": "OPEX"},
    {"table": "T04", "topic": "Workforce"},
    {"table": "T05", "topic": "Workforce"},
    {"table": "T06", "topic": "Workforce"},
    {"table": "T07", "topic": "PPP"},
    {"table": "T08", "topic": "PPP"}
  ]
}
```

On a separate Windows coordinator:

```powershell
$env:OSELP_TOKEN = "replace-with-your-workshop-token"
.\.venv\Scripts\python.exe -m oselp --db data\coordinator.sqlite3 serve --host 0.0.0.0 --port 8765 --roster examples\workshop-eight-tables.json
```

If T01 is also the coordinator, use its `data\table.sqlite3` database instead. Do not run an extra model worker just to produce the overview. The analytics use local text processing and do not add LLM calls or require a cloud service, CDN, Node.js or npm on the table laptops.

Without a matching session roster, the dashboard explicitly uses observed tables as its denominator. It cannot infer that an absent eighth table exists. With a roster, missing tables remain visible. Unexpected table IDs are flagged and added to the comparison universe rather than silently discarded. If tables change topics over rounds, observed assignments supplement configured assignments; coverage does not identify unique people or independent opinions.

## Views and workshop interaction

| View | Purpose |
|---|---|
| Collective overview | Phrase cloud, accessible ranked list, reflection panel, subject-by-table matrix and topic comparison |
| Idea cards | Browse bounded pages of individual summaries with draft PATH/stance labels and expandable source context |
| PATH board | Arrange the current page of cards by Protect, Adapt, Transform, Halt and Unresolved |
| Table comparison | Larger subject-by-table matrix plus normalized topic coverage |
| Table digests / Individual voices | Group idea cards within a table and round; voice labels retain their original uncertainty |
| Idea flow | Recording-relative source times, with an explicit warning about unsynchronized table starts/restarts |
| Source observations | Original transcript, OCR or manual text, with metadata and paging |

The session, round, topic, table and source filters carry between views. All rounds is the cumulative default; Audio transcripts is the initial source. Select All sources to combine modalities without pretending they are independent votes.

Selecting a phrase or matrix cell opens supporting idea cards. A matrix cell also selects its table; a topic-coverage count selects its topic. A subject filter remains active across views until Clear subject filter is selected. Original source excerpts remain accessible even when a worker has not produced cards yet. Cards are selected by their source observation, so another idea in that same observation may also appear; the interface labels this as source context.

The subject's PATH panel counts related draft cards across the selected scope. The PATH board's column counts apply to the displayed page, not all underlying cards. Cards and source records are paginated in groups of 24; large sessions are not all rendered at once.

## Pause and resume

**Pause display updates** retains the exact data underlying the displayed view. Recording, transcription, inference and synchronization continue in their separate processes. The operator can switch views, filters and pages while using that retained record.

Opening an idea card's source details also holds automatic display replacement. When newer observations or interpretations exist, **New contributions available** appears. Resume live or the new-contributions button loads the latest record and closes expanded panels. Closing inspection panels with no intervening new data allows the ordinary polling cycle to resume. Shared filters and subject selection remain in place.

The server retains immutable presentation records to support this behavior. Replaced records are released by the client; abandoned records expire after one hour, and retention is capped at 32 records per server. If the server restarts or a hold expires, the last visible content remains and the interface explicitly requests Resume live. It does not silently swap held evidence for new evidence. Closing unused dashboards helps avoid the retention cap. A hold is not a durable saved report; use export for that purpose.

Service alerts can update while the visual evidence is held. They do not count as new discussion contributions. A stale or missing table is reported as lacking selected source data, not automatically as disconnected or silent.

## How themes and sizes are computed

1. The source is unique original observation IDs, not generated summaries, question text or system prompts. Multiple cards from one source do not multiply cloud coverage.
2. Known concepts match the label or inspectable aliases in `CONCEPT_ALIASES`. For example, apprenticeships and supervised practice can connect under training. This is rule-based subject matching, not a proof of semantic equivalence.
3. Candidate phrases contain two or three source words after common-word filtering. They cannot cross sentence punctuation. They must recur at at least two tables within a session before becoming candidates; the selected filters may subsequently narrow their visible coverage. The extractor examines at most 160 tokens per sentence and 64 candidate phrases per observation. Candidate indexing is capped at 12,000 distinct phrases and exposes a warning if that bound is reached.
4. Cloud size is distinct table coverage in the selected scope. Repetition at a table, duplicate relay delivery, multiple rounds at that table, or a sticky duplicating spoken text does not add another table vote.
5. The cloud shows the top 20 subjects by coverage, arranged alphabetically for a stable layout. An accessible ranked list provides exact counts. Green phrases are mapped concepts; blue phrases are recurring candidates outside that vocabulary.
6. Topic counts use table coverage within each topic, preserving unequal denominators such as 2/2 PPP versus 2/3 OPEX. No agreement percentage, sentiment meter or causal trend is calculated.
7. Phrase matching does not discard negation from source evidence. Statements about protecting safety reviews and halting safety reviews can occupy the same umbrella subject while retaining opposing source text.

Up to 60 subject aggregates are returned per query, with a maximum of 60 cards/excerpts per requested page (the interface requests 24). The shared-subject metric counts all matched subjects, even when the returned list is bounded. The matrix shows up to 12 subjects in Overview or 40 in Table comparison; topic comparison shows up to 12. Counts of observations are source records, not semantically deduplicated ideas or participant counts.

## Reflection panel

Reflection points use transparent templates plus existing evidence-linked cards:

- Across the room: a broadly represented subject, with a reminder that discussion is not agreement.
- Cross-topic connection: a subject appearing under multiple topic areas, with a prompt to inspect conditions.
- Concern to retain: an existing AI-labeled concern/disagreement, explicitly marked as a draft, with the original excerpt.
- One-table contribution: a subject currently represented at one table; limited coverage does not establish low importance.

The panel is a selected set of examples, not an exhaustive account of all objections or an independent factual review. Existing experimental peer-review narratives remain opt-in and are only shown when their source cards fit the selected scope. They are not used to compute cloud themes or coverage.

## Data freshness and export

The coverage strip shows represented tables, original observation count, sources awaiting idea analysis, and shared subjects. Phrase analytics can appear before the text model finishes. The pending count does not see audio that has not yet been transcribed.

Latest source first received here is the first local ingestion time on the serving computer. It is not microphone time, a recording heartbeat, or a measure of sustained processing speed. Replayed unchanged observations do not advance it. Older databases have unknown receipt times until new sources arrive; historical times are not invented.

**Export current view** downloads the current scope, aggregate metrics and bounded evidence page, including its data revision. It does not export the complete workshop database. To save the complete record, use the existing CLI:

```powershell
.\.venv\Scripts\python.exe -m oselp --db data\coordinator.sqlite3 export --out exports\workshop-snapshot.json
```

The server caches source analytics by a durable revision counter. It checks for changes rather than shipping the complete transcript history on every browser poll. Existing `/api/events`, `/api/analyses` and `/api/snapshot` remain available for relay and full export use. The table synchronizer still exchanges full accumulated history; incremental peer sync remains a separate development need.

## Verification and limits

The implementation includes Python analytics regression tests, browserless JavaScript state/DOM tests, and authenticated HTTP integration checks for retained views and releases. It tests repetitive tables, missing roster entries, unequal topic denominators, opposing source statements, source separation, previously unseen phrases, duplicate replay, filtering, view switches, pagination and safe text insertion.

The browser inspection host was unavailable during implementation. Browserless DOM tests exercise the application code but do not verify font rendering, visual layout, native browser accessibility, or Windows projection. A native visual pass and sustained eight-laptop rehearsal are still required. No model-accuracy improvement, validated live speaker attribution, temporal momentum detection, or institutional security approval is implied by this UI change.

Developer-only JavaScript tests require Node.js and the locked dev dependency; those tools are not required on workshop laptops:

```bash
python3 -m unittest discover -s tests -v
npm ci --ignore-scripts
npm test
python3 scripts/integration_test.py
```
