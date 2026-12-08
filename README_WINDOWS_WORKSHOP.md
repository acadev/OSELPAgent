# Windows setup and operations for the eight-table OSELP workshop

Use this guide to rehearse and operate continuous local audio capture, transcription, PATH summarization, and a shared dashboard across eight tables. It consolidates the single-laptop test, Windows deployment, Wi-Fi connectivity checks, and recovery procedures.

The target table laptop is the Dell Pro 14 PC14250 with an Intel Core 5 120U, Windows 11 Pro, 8 GB RAM, integrated graphics, and a 256 GB SSD. The software is an initial prototype. A successful Mac voice test does not establish sustained performance on these Dells or across eight tables.

**Priorities during a failure: preserve the discussion record, preserve attribution and dissent, and then restore summaries and projection.** The agents remain silent. Organizers handle setup and troubleshooting; agents do not ask participants questions.

https://chatgpt.com/s/cx_6b180fb7f4748191b6bda6787c92f6ac

For the preferred startup with **no predefined themes/topics or questions**, use [Automatic subjects and one-command Windows setup](README_AUTOMATIC_TABLES.md). It starts capture, inference and sharing together. The individual process commands below remain available for advanced operation and recovery.

## Contents

1. [What the current system does](#what-the-current-system-does)
2. [Choose the layout and table assignments](#choose-the-layout-and-table-assignments)
3. [Prepare each Windows laptop](#prepare-each-windows-laptop)
4. [Test Wi-Fi communication](#test-wi-fi-communication)
5. [Run the eight tables and coordinator](#run-the-eight-tables-and-coordinator)
6. [Operate and monitor the workshop](#operate-and-monitor-the-workshop)
7. [Stop, recover, and change rounds](#stop-recover-and-change-rounds)
8. [Pitfalls and fallbacks](#pitfalls-and-fallbacks)
9. [Collect results without a working network](#collect-results-without-a-working-network)
10. [Rehearse and decide what to demonstrate](#rehearse-and-decide-what-to-demonstrate)
11. [Mac single-laptop equivalent](#mac-single-laptop-equivalent)
12. [Related documentation](#related-documentation)

## What the current system does

The updated [visual analytics guide](docs/VISUAL_ANALYTICS.md) covers the cumulative overview, phrase cloud, connected idea cards, and pause/resume controls. For expected eight-table coverage, add `--roster examples\workshop-eight-tables.json` to the coordinator serve command after editing that file to match the actual session and assignments.

The existing webpages are a dashboard populated by new observations and summaries. The system does not generate and publish a new website for every discussion.

| Capability | Current behavior and limit |
|---|---|
| Continuous listening | Saves fixed-length local WAV chunks while a separate thread transcribes completed chunks. This is batch processing during continuous capture, not word-by-word streaming. |
| Local transcription | whisper.cpp with an explicit local Whisper model. The current adapter requests English. |
| Text summarization | Local IBM Granite 3.3 2B through Ollama. Produces idea cards with source text, proposed PATH labels, and stances. |
| Individual and table views | Collections of attributed idea summaries. Live group audio currently has unknown speakers; there is no validated persistent live voice tracker. |
| Table collaboration | Synchronizes original observations and permitted-model idea digests through a coordinator. Each table can receive the collective record. Audio and photos are not transferred by sync. |
| Cross-table visualization | Links shared concepts to their supporting observations. A link is not evidence of agreement, majority, causal influence, or a decision. |
| Narrative synthesis | Optional experimental reviewer. Previous tests invented tensions between compatible proposals. Keep it off for the initial live rehearsal. |
| Sticky notes | Local Tesseract OCR of one photographed note per file. Handwriting, whole-board segmentation, and automatic photography are not qualified. |
| Offline operation | Capture and inference can run without Internet after installation. Collective updates still need communication or manual transfer. |

PATH means **Protect, Adapt, Transform, Halt**. Topics are **OPEX, Workforce, PPP**. Use the actual themes and questions when available; sample assignments below do not define the workshop agenda.

The permitted text-model tags are `granite3.3:2b` and `smollm2:1.7b`. Granite is the tested default; SmolLM2 is an untested comparison candidate. Qwen and cloud-routed tags are rejected for new text inference and incoming peer digests. Model publisher origin is a selection policy, not security certification. Optional speaker-model provenance remains unresolved; leave diarization out of this initial deployment. See [model policy](docs/MODEL_POLICY.md).

## Choose the layout and table assignments

**Preferred:** eight table laptops plus a separate coordinator/projection laptop. Every table runs its own recording, transcription, Granite worker, and synchronizer. The coordinator runs the relay/dashboard, without a text-model worker for the baseline deployment.

```mermaid
flowchart LR
    T1[Table T01] <--> C[Coordinator and shared dashboard]
    T2[Table T02] <--> C
    T3[Table T03] <--> C
    T4[Table T04] <--> C
    T5[Table T05] <--> C
    T6[Table T06] <--> C
    T7[Table T07] <--> C
    T8[Table T08] <--> C
```

**Eight laptops total:** Table T01 can also host the coordinator. Its recorder, worker, and server must use the same local database. T01 does not synchronize with itself. The other seven laptops connect to T01. This gives T01 additional dashboard/network load; rehearse that exact configuration.

Example assignment:

| Laptop | Table ID | Topic | Local role |
|---|---|---|---|
| 1 | T01 | Discovered locally | Capture, summarize, sync; optionally also coordinator |
| 2 | T02 | Discovered locally | Capture, summarize, sync |
| 3 | T03 | Discovered locally | Capture, summarize, sync |
| 4 | T04 | Discovered locally | Capture, summarize, sync |
| 5 | T05 | Discovered locally | Capture, summarize, sync |
| 6 | T06 | Discovered locally | Capture, summarize, sync |
| 7 | T07 | Discovered locally | Capture, summarize, sync |
| 8 | T08 | Discovered locally | Capture, summarize, sync |

Use a common session identifier, e.g. `OSELP-LIVE`, and unique table IDs. Topic assignments and question text are not required. Explicit round IDs are optional bookkeeping. Set the clocks correctly and coordinate starts, but note that current audio times are relative to each recorder run. The combined timeline is approximate across independent starts/restarts.

## Prepare each Windows laptop

### Install and organize the files

Install Python 3.11 or newer and [Ollama for Windows](https://docs.ollama.com/windows). Keep Ollama running in the background. Copy or clone the same reviewed commit of [OSELPAgent](https://github.com/acadev/OSELPAgent) onto every laptop.

Examples assume `C:\OSELPAgent`. If that directory is not writable, use a writable user directory and change each `cd` command accordingly. Do not copy another operator's `.local` folder: it may contain GitHub CLI configuration. Distribute source through a repository clone or source archive, then install the tools/models separately. Do not copy a Mac virtual environment to Windows.

In PowerShell:

```powershell
cd C:\OSELPAgent
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install "sounddevice>=0.5,<0.6"
ollama pull granite3.3:2b
```

These commands call the virtual environment directly; no `Activate.ps1` or execution-policy change is needed. Use Python 3.11+ if `py -3` selects an older installation.

Obtain a Windows x64 CPU build from the official [whisper.cpp releases](https://github.com/ggml-org/whisper.cpp/releases). Extract the executable and all accompanying DLLs together. If the release layout differs, adjust `--cli` to its actual location. Do not copy only the EXE out of a package containing required DLLs.

Expected layout:

```text
C:\OSELPAgent\
  .venv\Scripts\python.exe
  tools\whisper\whisper-cli.exe
  tools\whisper\...accompanying DLLs...
  models\ggml-base.en.bin
  oselp\
  static\
  data\                         created locally; excluded from Git
  exports\                      local output; excluded from Git
```

Download the converted Whisper English model from the source used by the project's [model-download script](https://github.com/ggml-org/whisper.cpp/blob/master/models/download-ggml-model.sh):

```powershell
New-Item -ItemType Directory -Force models | Out-Null
Invoke-WebRequest `
  -Uri "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.en.bin" `
  -OutFile models\ggml-base.en.bin
```

Use the same reviewed runtime/model versions on all laptops. Record source URLs, release identifiers, `ollama list` output, and hashes such as:

```powershell
Get-FileHash tools\whisper\whisper-cli.exe -Algorithm SHA256
Get-FileHash models\ggml-base.en.bin -Algorithm SHA256
```

Matching hashes establish that laptops have the same files; they do not independently prove that the original files are trustworthy. Finish downloads before the event. There is no automatic cloud-model fallback.

### Check the microphone and laptop settings

- Connect AC power and prevent sleep/hibernation during the event. Keep ventilation clear.
- Enable microphone access for desktop applications in Windows privacy settings.
- Select the intended input device. Prefer a tested table microphone; compare it against the built-in microphone before deciding. Do not assume a laptop mic captures every seat equally well.
- Close unnecessary applications. Do not run multiple Granite workers on an 8 GB laptop.
- Check free disk. Mono PCM16 at 16 kHz uses approximately 115 MB/hour/table before photos and model files.
- Arrange the event's recording notice and access/retention policy before discussion starts. No agent requests consent or clarification during the discussion.

List input devices if necessary:

```powershell
.\.venv\Scripts\python.exe -m sounddevice
```

The recorder accepts `--device` as a device-name selector. Use a distinctive name from the list, e.g. `--device "USB Microphone"`; verify the selected device with a short recording. Do not assume a numeric string passed through this CLI is interpreted as a device index.

### Run a local smoke test

Run the unit tests:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

For a UI-only demonstration, use a separate database:

```powershell
.\.venv\Scripts\python.exe -m oselp --db data\demo.sqlite3 demo
.\.venv\Scripts\python.exe -m oselp --db data\demo.sqlite3 serve --port 8767
```

Open `http://localhost:8767`. The demonstration is scripted. Stop it with Ctrl+C. Never load the demo into a real workshop database.

Then rehearse one real microphone using the live commands below before expanding to eight laptops.

## Test Wi-Fi communication

Wi-Fi can already provide a local network. Internet access alone does not establish that laptops can communicate with each other. Guest/institutional networks may enable client isolation, and the Windows firewall may reject inbound connections.

### Start the coordinator service

Choose one long random workshop token and share it with authorized operators. All examples below use a placeholder, not a usable credential. Set the same real value in the server terminal and each sync terminal. PowerShell environment variables set in one window do not automatically appear in already-open windows.

On a separate coordinator:

```powershell
cd C:\OSELPAgent
$env:OSELP_TOKEN = "replace-with-a-long-random-workshop-token"
.\.venv\Scripts\python.exe -m oselp `
  --db data\coordinator.sqlite3 serve --host 0.0.0.0 --port 8765
```

If T01 is the coordinator, substitute `--db data\table.sqlite3` here and in subsequent coordinator operations. Its recorder and worker will use that same file.

Use `ipconfig` on the coordinator to find its Wi-Fi IPv4 address. Suppose it is `192.168.50.10`. That is an example address, not a default. `0.0.0.0` is a server binding, not a browser destination. Open `http://localhost:8765` on the coordinator first.

### Test from another laptop

```powershell
Test-NetConnection 192.168.50.10 -Port 8765
```

`TcpTestSucceeded: True` confirms a TCP connection, not token authentication or complete synchronization. A failed ping alone is inconclusive. Test the authenticated API as well:

```powershell
$headers = @{
  Authorization = "Bearer replace-with-a-long-random-workshop-token"
}
Invoke-RestMethod `
  -Uri "http://192.168.50.10:8765/api/snapshot" `
  -Headers $headers
```

Repeat from all tables. Have IT permit inbound TCP 8765 on the coordinator, limited to the intended workshop network. Do not disable the firewall broadly and do not expose Ollama's port 11434. Recheck the coordinator address after a network change; a DHCP reservation is useful if IT can provide one.

The built-in relay is HTTP with a shared token, not HTTPS, and transmits original transcript text and summaries. Use a trusted isolated workshop network, or an approved encrypted tunnel/TLS deployment. This guide does not configure either encryption option.

### If the connectivity test fails

1. Check the address, running server, and firewall rule.
2. Ask whether the Wi-Fi isolates clients. A shared SSID does not guarantee connectivity.
3. If permitted, use a dedicated approved Wi-Fi router/access point with client communication enabled. It needs no Internet after installation. Test coverage and all eight connections at the venue.
4. A Windows/mobile hotspot can be a small rehearsal option, but do not assume it supports eight stable clients or the intended peer traffic; qualify it before relying on it.
5. If local peer traffic is prohibited, continue local recording and summaries. Use [manual collection](#collect-results-without-a-working-network) after the session.

An Internet-hosted HTTPS relay or approved VPN is a possible future arrangement, not a configured feature of this prototype. Do not forward the current HTTP server directly onto the Internet. A hosted relay changes where workshop transcripts are sent and needs an explicit hosting/data decision.

## Run the eight tables and coordinator

The coordinator service from the network test remains running. A separate coordinator needs no Ollama or Whisper for the baseline relay/dashboard role. It does need Python and the repository.

On each table, open three PowerShell windows and run `cd C:\OSELPAgent` in each. Use one local database per laptop. Do not share SQLite files through a network drive, OneDrive, or Box while running.

### Window A continuous capture and local transcription

Example for T01, OPEX, round 1:

```powershell
.\.venv\Scripts\python.exe -m oselp `
  --db data\table.sqlite3 record `
  --session OSELP-LIVE `
  --table T01 `
  --round 1 `
  --seconds 30 `
  --directory data\audio\round1 `
  --cli tools\whisper\whisper-cli.exe `
  --model models\ggml-base.en.bin
```

Use the actual table ID on each laptop; subject areas follow the conversation automatically. Start with 30-second chunks on the Dells. Shorter chunks can reduce waiting for a chunk to close but create more boundaries and may change transcription/model overhead. Longer chunks do not necessarily reduce the number of Whisper segments or model calls; measure rather than assume.

**Do not pass `--speaker Me` for a group.** That would label every observation as the same provided speaker. Keep unknown-speaker group capture until a voice-tracking solution is qualified.

### Window B continuous local summaries

```powershell
.\.venv\Scripts\python.exe -m oselp `
  --db data\table.sqlite3 worker --table T01 --interval 5
```

Change `T01` on each laptop. The restriction is essential: synchronization brings other tables' observations into this database. Without the restriction every table could redundantly summarize everyone else's discussion.

The worker processes up to eight pending observations per cycle, sequentially. An observation is generally a Whisper transcript segment, not a whole chunk. The printed `pending` count includes all tables in the database, even with `--table T01`; it is not a table-specific load measurement. Inspect your own table's newest observations/cards as well.

Leave `--review` off in the baseline deployment. The standard combined dashboard does not require an extra coordinator worker.

### Window C synchronization

```powershell
$env:OSELP_TOKEN = "replace-with-a-long-random-workshop-token"
.\.venv\Scripts\python.exe -m oselp `
  --db data\table.sqlite3 sync `
  --peer http://192.168.50.10:8765 `
  --interval 20
```

Use the coordinator's actual address. T01 omits this process if it is itself the coordinator. The other seven tables still run it. Each connected table exchanges observations and idea digests; the coordinator does not receive audio/photo files automatically.

The sync process can stay running through an outage and retry. A quiet terminal does not prove sync is healthy: errors are recorded in database service status and exposed by the snapshot/dashboard.

### Open the shared dashboard

On the coordinator, open `http://localhost:8765`. Use **Connect with token**, enter the workshop token, then select session **OSELP-LIVE**, round **1**, and topic **All**. Do this before the discussion begins.

PATH board, source observations, individual/table views, and idea flow populate as data arrives. Cross-table concept connections require evidence from at least two table IDs in the same session and round. A topic filter can hide some contributions. Keep Experimental model hypotheses unchecked.

A table can optionally run its own dashboard in a fourth window:

```powershell
.\.venv\Scripts\python.exe -m oselp `
  --db data\table.sqlite3 serve --port 8767
```

Open `http://localhost:8767` there. Set `OSELP_TOKEN` in this terminal if local access should require it. Avoid opening a browser on every 8 GB laptop unless needed; an operator can inspect the shared coordinator view instead.

### Add sticky notes only after audio works

With local Tesseract installed and on PATH, photograph one legible numbered note per image into a round-specific folder:

```powershell
.\.venv\Scripts\python.exe -m oselp `
  --db data\table.sqlite3 sticky-watch data\photos\round1 `
  --session OSELP-LIVE --table T01 --round 1
```

Name files with stable unique note IDs, e.g. `T01-R1-001.png`. Do not reuse an ingested name to submit a corrected note: the watcher skips known note IDs. Keep the original and use a new ID if capturing a corrected version; reconcile duplicates during review. Sticky authors remain unattributed. Spoken and written versions are separate source records, not independent votes.

## Operate and monitor the workshop

The delay is:

```text
chunk closes -> local transcription -> worker pickup -> Granite inference
             -> table sync -> coordinator snapshot -> browser refresh
```

The browser refreshes every five seconds. Sync pauses 20 seconds between completed exchanges; exchange time is additional. Neither setting is a speech-to-display guarantee. Sharing onward to another table can take another sync cycle.

Check these on the actual Dells during a 45–60 minute run:

| Observation | Meaning / response |
|---|---|
| New complete WAVs and `.meta.json` sidecars appear | The capture loop is progressing; this does not prove the words are audible. Listen to samples. |
| WAVs advance but transcript timestamps do not | Transcription may be behind or failing. Preserve audio and inspect errors. The worker count cannot see untranscribed audio. |
| Transcript observations advance but idea cards do not | Inspect Ollama, worker errors, and the exact worker table ID. |
| Your table's summary delay keeps increasing | Inference is not keeping up. Do not hide the backlog by adding workers on the same 8 GB laptop. |
| Local cards advance but coordinator stays stale | Test sync status, token, coordinator address, firewall, and Wi-Fi. |
| High memory/paging or missing audio | Stop optional work first. Capture reliability takes priority over live summaries. |
| Service-alert count remains nonzero | Some status entries persist after the original incident; check their timestamp and event ID rather than treating every alert as a new failure. |

Current status display is basic. It is not a complete heartbeat, audio-level meter, per-table lag monitor, or authoritative session clock. A page being open does not prove a table is still recording. Display pause/inspection can also intentionally hold an older record; use Resume live before interpreting freshness. Source-relative audio times cannot alone measure cross-table end-to-end latency; use a human timing log in the rehearsal.

## Stop recover and change rounds

The current code does not automatically read a round schedule, change questions, or safely relabel an active run. `examples/workshop.json` is a planning template only.

At the end of a round, let a complete chunk close if practical, then stop Window A with Ctrl+C. Keep the worker/sync/server running. Normal interruption now finalizes a nonempty partial WAV with a sidecar; crashes and power loss can still leave an incomplete current artifact.

After the recorder exits, recover complete chunks on the **original laptop and original folder path**:

```powershell
.\.venv\Scripts\python.exe -m oselp `
  --db data\table.sqlite3 watch data\audio\round1 `
  --cli tools\whisper\whisper-cli.exe `
  --model models\ggml-base.en.bin
```

`watch` is one pass, not a continuous watcher. Do not run it alongside the recorder's transcription thread. It replays complete sidecar-backed chunks, not just failed chunks. Identical results from the same paths/metadata are idempotent. A changed transcript can become a new observation, while moving an artifact can cause an immutable-ID conflict because its stored path changes. Do not use a different model or relocate audio casually during recovery; preserve originals and reconcile changed results in a separate test database.

For round 2, restart Window A with `--round 2`, `--directory data\audio\round2`. Keep the session/table IDs and database unchanged. Subject changes require no configuration; question/topic metadata remains optional. Select round 2 on the dashboard. The worker restriction remains the table ID, so it can process both rounds. Record start/stop times externally; a restarted recorder resets its relative audio offset.

After the final round: stop capture, run recovery, allow the worker to finish, allow a final successful sync, export the records, then stop worker/sync/server with Ctrl+C. Do not assume closing a terminal waits for its background transcription thread to finish. For a backup of SQLite itself, stop every process writing to that database before copying it; do not copy only an active `.sqlite3` file and omit its WAL contents.

## Pitfalls and fallbacks

| Problem | Likely cause / check | Fallback and what it preserves |
|---|---|---|
| `py`/Python not found or wrong version | Python installation/launcher/PATH; version below 3.11 | Use the installed Python 3.11+ full path to create the venv. Do not weaken execution policies just to activate it. |
| Whisper EXE fails or reports DLL/load errors | Wrong CPU architecture, missing accompanying DLLs/runtime, incorrect path | Re-extract the reviewed CPU package with its dependencies; retain recordings or use a separate local recorder until Whisper works. |
| Recorder cannot open microphone | Windows privacy, wrong/busy device, unsupported 16 kHz input, disconnected USB | Select a tested device. If necessary use an independent recorder and later convert/import 16 kHz mono PCM16 WAVs. Conversion is not built into this adapter. |
| Loud/silent/poor transcript or neighboring-table speech | Placement, noise, clipping, automatic audio processing, overlap | Adjust placement/gain in rehearsal; use tested equipment and physical spacing. If it fails during the event, preserve audio plus human notes rather than claiming faithful AI summaries. |
| Windows sleep, power loss, or audio overflow | Power settings, low battery, resource pressure, driver failure | AC power and tested sleep settings; restart capture when safe. Previously closed chunks remain, but a current chunk or overflowed audio can contain a real gap. Note the gap. |
| Ollama connection refused / model absent | Ollama stopped or Granite not installed | Start Ollama and verify `ollama list`. Keep capture running if resources allow; summarize the backlog later. Do not substitute a cloud model. |
| Memory pressure or sustained backlog | Concurrent Whisper/Granite/browser/background apps exceed the 8 GB envelope | Stop optional OCR/reviewer/browser work first. If still inadequate, stop the text worker and keep capture/transcription. If transcription also falls behind, preserve WAVs for later recovery; qualify an independent recorder if this recorder itself is unreliable. |
| Repeated short or malformed model outputs | Model/prompt/validation failure | Inspect source observations and error statuses. Retain transcripts and human notes. A validated JSON object is not proof of a correct summary. |
| A claim loses a condition, disagreement, or meaning | Model semantic error | Show source text and correct interpretation in human-reviewed outputs. Do not project invented findings. Current UI has no full correction/versioning workflow. |
| All voices labeled as one person | Group capture accidentally used `--speaker Me` | Stop and restart with no provided speaker label. Earlier labels are not automatically repaired. Do not infer identities from them. |
| All voices remain unknown | Expected current live behavior | Demonstrate table-level capture/synthesis. Use a separately qualified post-round attribution process; do not claim live individual-voice tracking is complete. |
| TCP test fails | Wrong IP, server only bound to localhost, firewall, client isolation | Fix approved network settings, use a dedicated approved access point, or continue locally and collect after the event. |
| HTTP 401 / empty authenticated display | Token missing or different; new terminal did not inherit it | Set the same token in the relevant server/sync terminals and connect the browser. Re-enter it if the token changes. |
| Sync process runs but data is stale | Errors are stored, IP changed, denied peer model, differing versions | Inspect status and authenticated API; check exact commit/model policy on every laptop. Retry without deleting sources. |
| Sync reports conflicting event IDs | Same ID has different content, path changed, files edited or independently reprocessed | Preserve both versions and stop the offending exchange for inspection. Do not clear the original database to make the error disappear. |
| Dashboard local port already in use | Another demo/server is still running | Stop the known old server, or select a new port and update all peer URLs if the coordinator port changes. |
| Table has no visible cards | Wrong session/round/topic filter, wrong worker table ID, worker pending/failing, different DB path | Check filters and command paths. Inspect Source observations before assuming capture failed. |
| No cross-table connections | Only one table arrived, different round/session IDs, no grounded shared concept | Verify contributions and identifiers. Do not fabricate links to make the visualization look collaborative. |
| Duplicate spoken/sticky ideas or historical demo content | Two source modalities or reused database | Keep provenance, start a fresh database for the real event, and reconcile distinct ideas manually. Cards are not participant votes. |
| Slow sync/dashboard after a long run | Full history exchanged repeatedly; full-history relay traffic or large requested source views | Test full-event volume. The overview now uses cached aggregates and bounded card pages, but incremental peer sync is not implemented. If they fail, retain local records and produce the collective view after the session. |
| OCR wrong or handwriting unreadable | Tesseract limits, poor photo, whole-board input | Keep numbered original notes/photos and transcribe manually after the event. Do not silently treat OCR as verified. |
| Coordinator fails | Laptop/server/network loss | Local capture and workers continue. Restore it or start another coordinator and repoint sync processes; unchanged records can be resent. Live collective projection pauses until recovery. |

Do not switch to SmolLM2 during a live session without a rehearsal and a plan for first-valid stored digests. It is permitted but untested here. The worker does not automatically recompute already stored analyses when a model changes. Use a separate comparison database for model experiments.

## Collect results without a working network

There is no software-only way to maintain a live collective dashboard when the laptops have no communication path. The fallback is **local capture and summaries during discussion, followed by manual collection and aggregation**. An approved USB transfer is one option. Do not describe this as live cross-table collaboration.

### Make a self-contained text bundle at each table

Use this after stopping capture and finishing recovery/summarization for a stable final bundle. It exports original observations **and** stored idea digests. Normal `oselp export` creates a dashboard snapshot; that snapshot is not itself a JSONL file accepted by `ingest` and does not contain the original analyses table in the same format.

On T01, in PowerShell at the repository root:

```powershell
@'
import json
from pathlib import Path
from oselp.core import Store
store = Store("data/table.sqlite3")
Path("exports").mkdir(exist_ok=True)
bundle = {"events": store.events(), "analyses": list(store.analyses().values())}
Path("exports/T01-offline.json").write_text(json.dumps(bundle), encoding="utf-8")
print("Wrote exports/T01-offline.json")
'@ | .\.venv\Scripts\python.exe -
```

Change the output filename for T02–T08. These bundles contain transcript text and summaries, not WAVs or photos. Collect them under `imports` on the coordinator. Transfer source recordings and sidecars separately under clearly identified table/round folders if the retention plan requires them. Source artifact paths inside a bundle refer to the original laptop; the dashboard does not make those recordings remotely playable.

### Merge into a fresh coordinator database

Stop the coordinator server before this operation. For a separate coordinator, run:

```powershell
@'
import json
from pathlib import Path
from oselp.core import Store
store = Store("data/offline-merged.sqlite3")
for path in sorted(Path("imports").glob("*-offline.json")):
    bundle = json.loads(path.read_text(encoding="utf-8"))
    for event in bundle["events"]:
        store.ingest(event)
    for analysis in bundle["analyses"]:
        store.import_analysis(analysis)
    print("Imported", path.name)
print("Events:", len(store.events()), "Analyses:", len(store.analyses()))
'@ | .\.venv\Scripts\python.exe -
```

Duplicate unchanged records are safe; altered records can raise a conflict, and disallowed peer model names are rejected. A failed bundle may have been partially imported; retain it for inspection. Do not edit IDs or suppress exceptions to force a merge. Re-run only after resolving the cause; unchanged accepted entries remain idempotent.

Serve the merged view locally:

```powershell
.\.venv\Scripts\python.exe -m oselp `
  --db data\offline-merged.sqlite3 serve --port 8767
```

Open `http://localhost:8767`. If no token is desired for this loopback-only view, start it in a terminal without `OSELP_TOKEN`; otherwise use Connect with token. If some bundles contain transcripts without summaries, run a Granite worker against this merged database to complete them later. That is post-event computation, not evidence of real-time performance.

Export the final reviewed record as needed:

```powershell
.\.venv\Scripts\python.exe -m oselp `
  --db data\offline-merged.sqlite3 export --out exports\workshop-snapshot.json
```

## Rehearse and decide what to demonstrate

Use the exact Windows models, microphones, runtime versions, network, and topology planned for the event.

| Rehearsal | Evidence to collect |
|---|---|
| One laptop, 15 minutes | Audible recordings, correct microphone, usable transcription, source-to-card fidelity, stable RAM and processing |
| Two laptops plus coordinator | Authenticated API, actual new observations and summaries arriving, reconnect without duplicate growth |
| Eight tables, 45–60 minutes or actual event duration | Sustained capture, full-history network/dashboard load, per-table staleness, memory/paging, coordinator recovery |
| Deliberate five-minute network outage | Local capture continues; latest records catch up after reconnection |
| Worker/transcriber restart | Complete WAVs and sidecars recover; human notes mark real gaps |
| Sticky-note comparison | Legibility and errors against original paper, no claim of votes from duplicated ideas |

Use [PILOT.md](docs/PILOT.md) for proposed quality gates and the human-note comparison. Those gates are targets, not measured Windows results. Preserve human notes/stickies independently and prevent note takers from seeing AI results until their notes are complete if comparing the methods.

Choose the demonstration level honestly:

1. **Full intended live demonstration:** only if the tested audio, voice attribution, summarization, and multi-table update requirements actually pass. Current live speaker tracking has not passed this gate.
2. **Live table-level demonstration:** continuous local transcripts, draft idea cards, and source-linked collective concepts; individual speakers remain unknown.
3. **Delayed synthesis:** retain audio/transcripts locally and generate collective summaries after processing catches up or after manual transfer.
4. **Human-led fallback:** conventional notes and numbered stickies preserve outcomes when capture or model quality is inadequate. AI outputs are supplementary drafts.

Before the workshop, improvements most likely to matter at eight-table scale are incremental synchronization, richer per-table freshness/backlog monitoring, crash/power-loss recovery beyond the new graceful partial-chunk handling, automatic round metadata handling, and validated live speaker tracking. These are development needs, not features enabled by the commands above.

## Mac single-laptop equivalent

The earlier Mac test uses the same pipeline without peer sync. Use one fresh test database, e.g. `data/my-voice-test.sqlite3`, for recorder, worker, and server. The existing successful setup need not be reinstalled.

In the repository root, the one-time Python setup is:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "sounddevice>=0.5,<0.6" cmake
ollama pull granite3.3:2b
```

If whisper.cpp is not installed, build its official source; Apple command-line developer tools are required:

```bash
mkdir -p .local
git clone https://github.com/ggml-org/whisper.cpp.git .local/whisper.cpp
cmake -S .local/whisper.cpp -B .local/whisper.cpp/build
cmake --build .local/whisper.cpp/build --config Release -j 4
sh .local/whisper.cpp/models/download-ggml-model.sh base.en
```

Use the same reviewed source revision if repeating this across machines. Do not clone over an existing directory or update a working runtime mid-test without recording the version change.

Recorder terminal:

```bash
.venv/bin/python -m oselp --db data/my-voice-test.sqlite3 record \
  --session my-test --table T01 --topic OPEX --round 1 \
  --question "What should we protect, adapt, transform, or halt?" \
  --seconds 30 --directory data/audio/my-voice-test \
  --cli .local/whisper.cpp/build/bin/whisper-cli \
  --model .local/whisper.cpp/models/ggml-base.en.bin
```

Allow microphone access when requested. For a single-person test only, `--speaker Me` adds a provided label; it does not enable recognition.

Worker terminal, at the same repository root:

```bash
.venv/bin/python -m oselp --db data/my-voice-test.sqlite3 worker --table T01 --interval 5
```

Dashboard terminal, at the same repository root:

```bash
.venv/bin/python -m oselp --db data/my-voice-test.sqlite3 serve --port 8767
```

Open `http://localhost:8767`. After stopping capture, the recovery command is:

```bash
.venv/bin/python -m oselp --db data/my-voice-test.sqlite3 watch \
  data/audio/my-voice-test \
  --cli .local/whisper.cpp/build/bin/whisper-cli \
  --model .local/whisper.cpp/models/ggml-base.en.bin
```

For a staged test, run recorder, stop/recover, then worker, rather than running inference during recording. For a live test, keep recorder, worker, and dashboard running together. A single table will not create cross-table connections.

## Related documentation

- [Main README](README.md): project introduction and CLI capabilities.
- [Design](docs/DESIGN.md): evidence flow and illustrative hardware envelope.
- [Pilot](docs/PILOT.md): quality targets and comparison with human notes/stickies.
- [Verification results](docs/TEST_RESULTS.md): tested mechanics versus unverified capabilities.
- [Model policy](docs/MODEL_POLICY.md): permitted text models and unresolved provenance limits.
- [Ollama Windows documentation](https://docs.ollama.com/windows).
- [whisper.cpp source and releases](https://github.com/ggml-org/whisper.cpp).

This guide describes the code available at writing. Review the actual commit deployed at every table. It does not claim Windows eight-table validation, security authorization, or reliable live speaker identification.
