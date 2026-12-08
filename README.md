# OSELP PATH workshop agents

A working initial prototype for silent workshop observation with automatic, open-vocabulary subject discovery. Each table summarizes its own transcript, shares source-linked idea cards, and contributes to a collective PATH dashboard. Agents never ask participants for topics, questions, or clarification.

The target is the specified Windows 11 Dell Core 5 120U laptop with 8 GB RAM. The core app uses Python's standard library. The default text model is IBM Granite 3.3 2B, tested on 13 synthetic observations on the development Mac; prior Qwen3 tests are historical only. Windows audio, speaker clustering, OCR quality, and Dell latency/memory remain pilot gates. This is an initial prototype, not a validated unattended workshop deployment.

For the complete Windows eight-table deployment, Wi-Fi tests, operating procedures, pitfalls, and recovery options, see [Windows workshop setup and fallback guide](README_WINDOWS_WORKSHOP.md).

## Start a table without topics or questions

The preferred Windows startup now supervises capture, subject discovery, summaries, and sharing in one terminal:

```powershell
$env:OSELP_TOKEN = "your-workshop-token"
.\.venv\Scripts\python.exe -m oselp table --table T01 --controller http://CONTROLLER_IP:8765
```

Change only the table ID on the other laptops. No topic, theme list, question or agenda is required. For a standalone microphone test, omit the controller and add `--dashboard`. The controller roster now needs only session/table IDs; subject areas and keywords emerge locally. See [Automatic subjects and one-command Windows setup](README_AUTOMATIC_TABLES.md) for installation, paths, preflight, shutdown and recovery. Older multi-command examples below are still supported advanced workflows; their topic/question flags are optional legacy metadata.

## Collective overview and connected idea cards

The dashboard now opens with a cumulative phrase cloud, subject-by-table matrix, topic coverage, and source-linked reflection points. Switch between Overview, Idea cards, PATH board, comparisons and source records without losing scope. Pause display updates holds the underlying data while capture continues. Phrase size counts distinct tables discussing a subject, not votes or agreement.

Try the eight-table scripted director demo (use a new database):

```powershell
python -m oselp --db data/director-demo.sqlite3 demo --eight-tables
python -m oselp --db data/director-demo.sqlite3 serve --port 8767 --roster examples/demo-eight-roster.json
```

Open **http://localhost:8767**. For real eight-table coverage, edit `examples/workshop-eight-tables.json` and pass it to the coordinator using `serve --roster`. Its session/table IDs must match the recorders. See the [visual analytics operating guide](docs/VISUAL_ANALYTICS.md) for source-counting rules, view controls, holds, and limitations. No additional LLM calls are required.

## Start the demonstration

From this directory, with Python 3.11 or newer:

```powershell
python -m oselp --db data/demo.sqlite3 demo
python -m oselp --db data/demo.sqlite3 serve
```

Open **http://127.0.0.1:8765**. Alternatively run `scripts/start-demo.ps1`. The demonstration has three tables, 13 observations, two rounds, anonymous speakers, two sticky notes, disagreement, and connections across topics. The banner explicitly identifies scripted summaries; no model is needed. Use the view selector for the collective overview, idea cards, PATH, idea flow, individual voices, table digests, or source observations. Expand cards to inspect evidence. Session, topic, and round filters prevent accidental pooling. The JSON export contains sources and interpretations.

## Run actual local inference

Install [Ollama for Windows](https://docs.ollama.com/windows), start it, and download the small open model:

```powershell
ollama pull granite3.3:2b
python -m oselp --db data/live.sqlite3 ingest examples/observations.jsonl
python -m oselp --db data/live.sqlite3 worker --review
```

In another terminal:

```powershell
python -m oselp --db data/live.sqlite3 serve
```

This processes synthetic **source observations with real inference**, unlike the scripted demo. Do not ingest example observations into a real workshop database. The text-model policy permits only `granite3.3:2b` (IBM, default) and `smollm2:1.7b` (Hugging Face). Qwen and cloud-routed names are rejected for new text inference and incoming peer digests. There is no application cloud fallback. Both candidates are Apache 2.0 models. IBM's Ollama package is about 1.5 GB on disk; that is not a RAM measurement or a Dell qualification. The code bounds context at 4096 tokens, uses four CPU threads, and unloads the model after calls. Model-specific thinking flags are omitted for compatibility. A single worker executes calls sequentially. Do not run multiple model workers on one 8 GB laptop.

See [model provenance and deployment policy](docs/MODEL_POLICY.md). Model developer origin is a selection criterion, not proof that weights or software are free from vulnerabilities, poisoning, or malicious behavior. Approved names are not cryptographic attestations of installed weights.

The worker extracts short idea summaries, PATH suggestions, stances, and concepts. Original observation text is attached by application code as evidence. Validation checks structure, evidence, and minimum summary length; it does **not** prove semantic fidelity. The cross-table reviewer compares quotes from at least two tables, proposes a synthesis, identifies tension and an opportunity, and must return valid evidence IDs. The display never calls these links consensus. Previous generated syntheses are not fed back as participant evidence.

The reviewer is optional and its narrative hypotheses are hidden by default behind the operator’s Experimental checkbox. Source-linked concept connections remain visible. Historical small-model reviewer tests exposed invented tensions between compatible ideas; do not project these hypotheses as findings. With a table-restricted worker, omit `--review`; run it on the coordinator to avoid duplicating expensive work. Individual/table summaries are collections of attributed idea summaries, not free-form narratives that erase speaker differences.

## Deploy one laptop per table

Use unique table IDs; multiple tables may share a topic. Each has its own SQLite database. The coordinator can be another laptop or one designated table laptop. No GPU or paid service is required by the design. Set a workshop token in every participating terminal, without putting it in a shared document:

```powershell
$env:OSELP_TOKEN = 'replace-with-a-long-random-workshop-token'
```

Coordinator:

```powershell
python -m oselp --db data/coordinator.sqlite3 serve --host 0.0.0.0
```

Table 1, in separate terminals:

```powershell
python -m oselp --db data/table1.sqlite3 worker --table "Table 1"
python -m oselp --db data/table1.sqlite3 sync --peer http://COORDINATOR_IP:8765
python -m oselp --db data/table1.sqlite3 serve --port 8766
```

Coordinator worker:

```powershell
python -m oselp --db data/coordinator.sqlite3 worker --review
```

Replace `COORDINATOR_IP` with the actual address. The sync loop exchanges original text and validated idea digests every 20 seconds, with immutable IDs and safe retries. Each table consequently receives other tables' contributions and can show cross-table themes. Audio files and photos stay on the source laptop. The coordinator can analyze missing digests as a fallback; its pending count includes work not yet received. WLAN client isolation or Windows firewall rules can prevent table communication. Test this at the venue. Loss of networking does not stop local capture or analysis; reconnection merges the backlog.

LAN service requires a token. The built-in server uses **HTTP**, so the token and text are not encrypted on the wire. Use an isolated trusted workshop LAN for the pilot; use an approved TLS reverse proxy/VPN if the venue network is not trusted. Do not expose this prototype to the public Internet. The token provides workshop access, not participant-level authorization. The browser asks only the operator for a token when necessary; agents never prompt participants. For a completely passive projected view, connect the operator before participants arrive.

## Capture audio silently

Install the optional recorder dependency in a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install "sounddevice>=0.5,<0.6"
```

Obtain a Windows build of [whisper.cpp](https://github.com/ggml-org/whisper.cpp) and its `base.en` model from its official project. Start with base.en, then compare small.en if accuracy is inadequate and RAM/latency allow it. The app expects `whisper-cli.exe` and a local `ggml-base.en.bin` path. It does not silently download binaries or models. Record with a USB conference microphone near the center of the table; compare it against the built-in microphone before selecting hardware.

```powershell
python -m oselp --db data/table1.sqlite3 record --session workshop --table "Table 1" --topic OPEX --round 1 --question "Actual question here" --cli C:\tools\whisper-cli.exe --model C:\models\ggml-base.en.bin --directory data\audio\table1-round1
```

The recorder saves 30-second 16 kHz mono PCM16 WAV chunks. Normal Ctrl+C also preserves a nonempty final partial chunk with recovery metadata. Transcription runs in a separate bounded thread; a full queue leaves WAVs on disk for recovery. Model summarization runs in a separate process. Transcription errors and input overflows are recorded as service alerts. Chunk boundaries can split sentences; this needs live quality assessment. A crash can damage the current open WAV but not previously closed chunks. Ctrl+C retains complete and nonempty partial chunks with sidecars; a crash or power loss can still leave an incomplete current artifact.

Recover pending complete recordings after stopping the recorder (do not run both transcribers concurrently):

```powershell
python -m oselp --db data/table1.sqlite3 watch data\audio\table1-round1 --cli C:\tools\whisper-cli.exe --model C:\models\ggml-base.en.bin
```

`watch` is a one-pass recovery command. Replays are idempotent for the same audio, metadata, and model output; a changed transcription is a new observation version, not a silent overwrite. Question metadata is optional and subjects are discovered automatically; explicit round metadata remains fixed per recorder run. The operator starts the next configured round; there are no participant prompts or automatic question discovery. `examples/workshop.json` is a planning template, **not yet an executable scheduler**. Themes and question schedules can be added when supplied.

## Track voices without inventing identities

Live mono capture currently labels speakers **unknown**. It does not yet provide validated live diarization. The system can ingest externally diarized observations or run an optional offline round-level anonymous speaker-clustering adapter. This is the main remaining capability to validate for your intended demonstration.

For a full-round 16 kHz mono PCM16 WAV, install `sherpa-onnx` and `numpy` in the virtual environment. Obtain an open segmentation and embedding model from the official [sherpa-onnx diarization examples](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/offline-speaker-diarization.py); check each model's license, not just the runtime license. The previous 3D-Speaker embedding recommendation is withdrawn under the non-Chinese-model preference. No replacement speaker model has yet been qualified. The generic adapter accepts explicit local paths and does not enforce their origin; leave it unused until the chosen segmentation and embedding weights have both been reviewed. Record exact versions/hashes for deployment.

```powershell
python -m oselp diarize round1.wav --segmentation C:\models\segmentation.onnx --embedding C:\models\speaker-embedding.onnx --out data\turns.json
python -m oselp --db data/attributed-round1.sqlite3 transcribe round1.wav --turns data\turns.json --session workshop --table "Table 1" --topic OPEX --round 1 --question "Actual question" --cli C:\tools\whisper-cli.exe --model C:\models\ggml-base.en.bin
```

Cluster labels are scoped to one recording and are explicitly unverified. Do not run clustering separately on 30-second chunks and assume labels persist. Use the full round or a future streaming tracker. A transcript segment is attributed only when one cluster covers at least 75% of its interval and competing speech covers at most 20%; otherwise it remains unknown. These thresholds are heuristics, not calibrated probabilities. Long mixed-speaker Whisper segments can remain unknown even when diarization identifies turns. For now use a **separate attributed database** for post-round processing so live unknown-speaker observations are not double counted. Audio concatenation/reconciliation and streaming identity tracking are not yet automated. A manual speaker label supplied through `--speaker` is recorded as provided, not recognized by AI.

## Capture sticky notes

Use four PATH areas on paper, with numbered sticky notes. Photograph one note at a time into a local folder, named with its unique note ID, e.g. `T1-R1-001.png`. Keep participants' usual paper workflow. Capture can be done by an organizer without agent questions. The prototype uses local [Tesseract](https://github.com/tesseract-ocr/tesseract) rather than loading a large vision model onto an 8 GB laptop:

```powershell
python -m oselp --db data/table1.sqlite3 sticky-watch data\photos\table1-round1 --session workshop --table "Table 1" --topic OPEX --round 1 --question "Actual question"
```

This watches for new images and ingests OCR text; stable note IDs prevent repeat ingestion. Tesseract must be on PATH or passed with `--cli`. It works best with printed/block-letter notes, not arbitrary handwriting. Whole-board note detection, PATH-column recognition, handwriting recognition, and automatic camera photography are **not implemented**. Sticky authors remain unattributed. OCR is labeled unverified. A photograph and a spoken version of the same idea remain two source observations; the UI does not claim independent votes or count participants from them. A future stronger OCR adapter can use the same ingestion contract.

## Tests and exports

```powershell
python -m unittest discover -s tests -v
python scripts/integration_test.py
python scripts/model_probe.py --out exports/model-benchmark.json
python -m oselp --db data/table1.sqlite3 export --out exports\table1.json
```

The integration test binds temporary localhost port 18765 and tests actual HTTP sync, token rejection, duplicate messages, analysis sharing, restart, outage recovery, content-type and Origin checks. The model probe needs running local Ollama and uses the 13 synthetic examples. It measures provisional label agreement, structure, and latency, not independent human-rated summary quality. See [testing results](docs/TEST_RESULTS.md), [design and hardware limits](docs/DESIGN.md), and [the room pilot and comparison protocol](docs/PILOT.md).

Recordings and transcripts are local sensitive workshop records. Organizers should notify attendees of recording and AI processing before the workshop and apply the event's retention and access policy. There is no participant interruption or consent dialog from the agents during discussion. Raw recordings, photos, and the internal report are not included in shared source code.

Missing or sparse Source observations? Use the [audio and transcript diagnostic guide](docs/AUDIO_DIAGNOSTICS.md).
