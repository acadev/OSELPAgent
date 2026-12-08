# Automatic subjects and one-command Windows table setup

Each table now discovers subject areas and keywords from its own transcript. Operators no longer supply OPEX/Workforce/PPP, a theme list, workshop questions, or an agenda to start listening. The table follows changes in the conversation and groups source-linked idea summaries under discovered subjects. PATH remains the optional Protect/Adapt/Transform/Halt interpretation framework; it is not a topic taxonomy.

The eight-table arrangement is unchanged: local Whisper and IBM Granite run at each table; a controller receives transcripts and idea cards and projects the collective dashboard. This guide is the preferred startup workflow. The older individual record/worker/sync commands remain available for recovery and advanced use.

## Install once on each Windows table laptop

Use the same repository commit on all eight tables and the controller. Update or clone the private [OSELPAgent repository](https://github.com/acadev/OSELPAgent). Examples assume a writable `C:\OSELPAgent` directory; replace the path if using your user folder.

Install Python 3.11 or newer and [Ollama for Windows](https://docs.ollama.com/windows). In PowerShell:

```powershell
cd C:\OSELPAgent
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install "sounddevice>=0.5,<0.6"
ollama pull granite3.3:2b
```

Keep Ollama running. Obtain a reviewed Windows x64 CPU build from the official [whisper.cpp releases](https://github.com/ggml-org/whisper.cpp/releases). Extract the EXE **and all accompanying DLLs** together into:

```text
tools\whisper\whisper-cli.exe
```

Download the English model, as used by the official project's model-download script:

```powershell
New-Item -ItemType Directory -Force models | Out-Null
Invoke-WebRequest `
  -Uri "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.en.bin" `
  -OutFile models\ggml-base.en.bin
```

Before the workshop, allow desktop microphone access in Windows, select/test the microphone, connect AC power, prevent sleep, and close unnecessary applications. Complete any OS microphone permission interaction during setup, not during the discussion. Use the same reviewed runtime/model files on each laptop. No Node.js, npm, cloud model or new speaker model is required. Model-origin and live speaker-attribution limits in [MODEL_POLICY.md](docs/MODEL_POLICY.md) still apply.

## Start the controller

The live roster now contains only table IDs and a session name. No subject assignments are necessary. Edit `examples\workshop-eight-tables.json` only if the session or table IDs change:

```json
{
  "session": "OSELP-LIVE",
  "tables": [
    {"table":"T01"}, {"table":"T02"}, {"table":"T03"}, {"table":"T04"},
    {"table":"T05"}, {"table":"T06"}, {"table":"T07"}, {"table":"T08"}
  ]
}
```

On the controller, in PowerShell:

```powershell
cd C:\OSELPAgent
$env:OSELP_TOKEN = "replace-with-a-long-random-workshop-token"
.\.venv\Scripts\python.exe -m oselp --db data\coordinator.sqlite3 serve --host 0.0.0.0 --port 8765 --roster examples\workshop-eight-tables.json
```

Find the controller's Wi-Fi IPv4 address with `ipconfig`. The examples below use `192.168.50.10`; replace it with the real address. The Wi-Fi must permit device-to-device communication and the controller's firewall must permit TCP 8765 on the workshop network. Test from a table:

```powershell
Test-NetConnection 192.168.50.10 -Port 8765
```

Internet access alone does not establish local connectivity. See [the network/fallback guide](README_WINDOWS_WORKSHOP.md#test-wi-fi-communication) if this test fails. The relay remains HTTP with a shared token, not encrypted HTTPS. Use the approved trusted workshop LAN; do not expose it directly to the Internet.

## Start each table with one command

On T01:

```powershell
cd C:\OSELPAgent
$env:OSELP_TOKEN = "replace-with-a-long-random-workshop-token"
.\.venv\Scripts\python.exe -m oselp table --table T01 --controller http://192.168.50.10:8765
```

On the other tables, change **only** `T01` to `T02` through `T08`. All use the same controller URL and token. The token is inherited by the child processes; it is not included in their command-line arguments or stored in a checked-in configuration file.

This single command starts:

1. Continuous capture with 30-second chunks and local Whisper transcription.
2. A Granite worker restricted to this table's observations, discovering subjects and keywords while summarizing ideas.
3. Synchronization with the controller every 20 seconds between exchanges.

The default session is `OSELP-LIVE`. Technical table/session identifiers are still necessary to distinguish sources, but they do not constrain what people discuss. The default round identifier is `1`, a grouping label; the command does not assume a question or change an agenda. If you need explicit round separation, use the low-level recorder or restart the session with an agreed identifier; automatic detection of official workshop round boundaries is not implemented.

Data defaults:

```text
T01 database: data\table-T01.sqlite3
T01 audio:    data\audio\OSELP-LIVE\T01\
T02 database: data\table-T02.sqlite3
T02 audio:    data\audio\OSELP-LIVE\T02\
```

Files are local to each laptop. Audio/photos are not automatically transferred by sync. Different subject areas do not require a new recorder run. All actual table/model/paths are printed in a dry run:

```powershell
.\.venv\Scripts\python.exe -m oselp table --table T01 --controller http://192.168.50.10:8765 --dry-run
```

Dry run checks file resolution and shows commands without opening a microphone, starting processes, creating a database, or connecting to Ollama/the controller. Real startup additionally checks sounddevice, the controller token, and the local installed Ollama model. It does not prove microphone quality, runtime DLL compatibility, controller connectivity, or Dell throughput; rehearse those.

For different speech-file locations, override only the paths:

```powershell
.\.venv\Scripts\python.exe -m oselp table --table T01 --controller http://192.168.50.10:8765 --whisper-cli "C:\tools\whisper\whisper-cli.exe" --whisper-model "C:\models\ggml-base.en.bin"
```

A tested input name can be supplied as `--device "USB Microphone"`. Table IDs accept letters/digits/hyphens/underscores, e.g. `T01`.

For a new workshop or rehearsal, choose a fresh shared session name rather than mixing it into a previous event:

```powershell
.\.venv\Scripts\python.exe -m oselp table --table T01 --session OSELP-REHEARSAL --controller http://192.168.50.10:8765
```

Use that same session on every table and in the controller roster. Old records are retained in the database; select the intended session in the dashboard. No topic/question settings are introduced by this change.

## Standalone laptop test without a controller

This starts recording, inference, and a local dashboard in one terminal:

```powershell
.\.venv\Scripts\python.exe -m oselp table --table T01 --dashboard
```

Open **http://localhost:8767**. If `OSELP_TOKEN` is already set in this terminal, connect using that token. Otherwise the loopback-only dashboard needs no token. Omit the controller argument when no shared network is available; do not point a table at a nonexistent server and assume sharing succeeded.

On the existing Mac checkout the equivalent is:

```bash
.venv/bin/python -m oselp table --table T01 --dashboard
```

The launcher automatically finds `.local/whisper.cpp/build/bin/whisper-cli` and `.local/whisper.cpp/models/ggml-base.en.bin` from the earlier Mac setup. Run it from the repository root. Explicit path overrides are also supported.

## What appears on the projected dashboard

Open `http://localhost:8765` on the controller and connect with the workshop token. Select the session and All subject areas. The Subject area selector is populated from inferred source labels rather than three predefined topics.

- Idea cards show a draft subject, the supported summary, draft PATH/stance, and original source evidence.
- Table digests group cards by table, round and discovered subject. A table can move from neutron scattering to cryogenic refrigeration without an operator changing its configuration.
- Keywords and lexical phrases can appear from a single table; a second table is no longer needed before a subject can emerge locally.
- The cloud and matrix continue to size/count by distinct table coverage. Repetition within T01 is not another table vote.
- Inferred subject comparisons use all eligible workshop tables as the denominator; a subject seen at two tables is not incorrectly presented as 2/2 just because those are the only tables that mentioned it. The configured table roster still reveals missing tables.
- Pause/resume and source drill-down work as before. No additional model is required by the cloud.

The historical `topic` field in APIs is retained for compatibility, but its dashboard meaning for automatic records is now a discovered subject. Raw capture records keep `Unassigned`; inferred labels are stored with the analyses and projected into the dashboard. The raw transcript is never rewritten to look as though a subject was supplied by the operator.

## Discovery method and limits

The model receives observation text, not configured topics or questions. It proposes a short subject and up to four keyword phrases with each idea. Labels must occur in the source text after case/whitespace normalization. Unsupported labels cannot become dashboard categories; the system uses a grounded keyword fallback or Unassigned instead. Summaries and PATH/stance interpretation remain AI drafts.

There is no predefined workshop theme list or report-specific synonym dictionary in the active subject/keyword pipeline. Generic language stop words and the PATH framework remain. The lexical fallback considers bounded one-, two-, and three-word phrases locally; it can be noisy and is visibly distinguished from model-selected source phrases. It operates even when model inference is pending. Display limits and the existing candidate cap still apply.

This is source-grounded open-vocabulary discovery, not a validated semantic ontology. Labels can vary in granularity; related phrases such as “neutron scattering” and “neutron scattering measurements” may remain separate subject areas. Shared source phrases can still connect their evidence in the cloud. There is no guaranteed synonym merging, perfect scientific taxonomy, automatic identification of agreement, or reliable live speaker diarization. Silence/noise and a poor transcript can still lead to poor summaries. Subject grouping is a collection of attributed idea summaries, not a separately verified whole-conversation essay.

## Stop and recover

Press Ctrl+C in the launcher terminal. It signals capture first, then stops the worker, sync and optional local dashboard. A nonempty partial final chunk is now finalized with recovery metadata during normal interruption. A crash/power loss can still damage the currently open recording. Shutdown allows a bounded wait for transcription; it does not guarantee every pending job or final sync has completed.

For T01, recover sidecar-backed WAVs on the original laptop and original path:

```powershell
.\.venv\Scripts\python.exe -m oselp --db data\table-T01.sqlite3 watch data\audio\OSELP-LIVE\T01 --cli tools\whisper\whisper-cli.exe --model models\ggml-base.en.bin
```

Then finish pending summaries:

```powershell
.\.venv\Scripts\python.exe -m oselp --db data\table-T01.sqlite3 worker --table T01 --interval 5
```

When that table's pending count has drained, stop the worker and perform a final exchange:

```powershell
.\.venv\Scripts\python.exe -m oselp --db data\table-T01.sqlite3 sync --peer http://192.168.50.10:8765 --once
```

Use the session-specific audio folder if `--session` was changed. Do not run recovery concurrently with the active recorder. Do not move the original artifacts or change the transcription model casually when replaying; see the main fallback guide for immutable-ID/path/version caveats.

If sharing fails, the launcher keeps local capture and summaries running while sync reports errors and retries. If a child process actually exits, the launcher reports failure and shuts its remaining child processes down rather than leaving an unnoticed partial stack. Rehearse this behavior and use the low-level `record` command or an independent recorder as a capture-first fallback. An absent Ollama installation causes preflight failure before capture; it does not silently switch to cloud inference.

If only eight laptops are available, T01 may still run the controller server separately against `data\table-T01.sqlite3` and omit `--controller` from its own launcher. Use `serve --host 0.0.0.0 --roster ...` in another terminal for that server; `--dashboard` alone binds only localhost and is not a LAN coordinator.

## Update and test before the workshop

Stop old processes, update every laptop and the controller to the same commit, and restart them. Existing records/analyses are not automatically reclassified. Prefer a new session/database for a clean rehearsal. Legacy `--topic` and `--question` arguments remain optional metadata on the low-level recorder commands; they are not required and are not sent to the extractor. Do not mix older agents that reject unassigned subjects with this version.

Current checks include automatic-topic ingestion, source grounding, subject changes within one table, multiple subjects within one observation, local lexical discovery, table-only rosters, relay propagation, supervisor failure cleanup, final partial-chunk recovery, and browserless dynamic-subject UI tests. Actual local Granite was tested on nine synthetic observations spanning eight tables and unfamiliar scientific subject areas; all nine returned valid source-backed subjects, with approximately 1.867 seconds median call time on the development Mac. This is not an independent subject-accuracy study or a Dell throughput measurement.

Windows console signals, real microphone/drivers, the one-command supervisor on physical Dells, sustained eight-table throughput, and native projector/browser layout still need rehearsal. Previously established voice-attribution and security limits remain.

Missing or sparse Source observations? Use the [audio and transcript diagnostic guide](docs/AUDIO_DIAGNOSTICS.md).
