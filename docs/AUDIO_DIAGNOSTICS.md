# Debugging missing Source observations

Source observations are original transcript segments, before Ollama creates summaries. Clear speech in a saved WAV means the next checks are Whisper output, ingestion, and the selected database/session. Changing theme prompts will not repair missing transcripts.

## Update without reinstalling

From the repository folder in PowerShell, stop the table launcher with Ctrl+C, then:

```powershell
git pull --ff-only origin main
```

Keep the existing virtual environment, downloaded models, recordings and databases. If Git reports local changes, preserve them before merging; do not reset the checkout or delete data.

## Test the saved audio first

For the default session/database:

```powershell
.\.venv\Scripts\python.exe -m oselp diagnose --table T01 --transcribe
```

This selects the latest WAV with a metadata sidecar in `data/audio/OSELP-LIVE/T01`, inspects its format/levels, retranscribes a copy, and prints the actual text. It reads the workshop database without modifying it. The diagnostic transcript goes to an isolated database under `data/diagnostics`, never to the controller or workshop worker. No Ollama is needed.

To choose a recording explicitly:

```powershell
.\.venv\Scripts\python.exe -m oselp diagnose --table T01 --wav "C:\OSELPAgent\data\audio\OSELP-LIVE\T01\your-recording.wav" --transcribe
```

If you started a fresh session with a different database, supply exactly those values:

```powershell
.\.venv\Scripts\python.exe -m oselp --db data\session2\table-T01.sqlite3 diagnose --table T01 --session OSELP-SESSION-2 --transcribe
```

Use `--audio-dir` for a nondefault recording folder, or `--whisper-cli` and `--whisper-model` for custom runtime/model paths. A wrong database path is reported, never silently created.

## Interpret the report

| Finding | Next step |
|---|---|
| No completed WAV selected | Check session/folder and recorder output. Wait for a chunk to close. Use an explicit `--wav` for a known saved file. |
| Audio all zeros, very quiet or clipped | Check input selection, mute, Windows desktop microphone permissions, gain and seating. Listen to the WAV. Quietness thresholds are heuristics, not speech detection. |
| Clear WAV but transcription fails | Read `transcription.error` and the adjacent `.whisper.log`. Missing DLLs, incorrect model paths, runtime errors and timeouts are now exposed. |
| Transcription succeeds but printed text is empty or inaccurate | Compare against the WAV. Test the same sentence in a quieter setting. Assess another microphone or larger Whisper model only after measuring Dell speed/memory. |
| Diagnostic text correct but local `audio_observations` is zero | Inspect `recent_transcription_errors`, `files.whisper_json_count`, database path and `sessions_found`. Diagnostic success does not backfill workshop data; recover the original files with the existing `watch` workflow. |
| Local source excerpts correct but controller missing them | Check HTTP controller URL, token, sync output, matching session and table filters. Audio files themselves are not synced. |
| Controller source text correct but themes/cards poor | Investigate worker/Ollama extraction separately; recognition already succeeded. |

Source-observation count is a segment count, not a word count. `observations_emitted` counts segments emitted by this transcription attempt; replay does not imply new workshop inserts. Check the printed text and matching local excerpts, not just a nonzero count. On the dashboard select the intended session/table/source and **Resume live** if the display is paused. Coverage and receipt timestamps do not establish that microphones are recording.

## Optional fresh microphone test

Stop the live table launcher and any other application using that input before this test:

```powershell
.\.venv\Scripts\python.exe -m oselp diagnose --table T01 --record-seconds 15 --transcribe
```

Speak a complete, nonsensitive sentence. This prints input levels each second and saves an isolated WAV. List devices and choose a name or numeric index if necessary:

```powershell
.\.venv\Scripts\python.exe -m sounddevice
.\.venv\Scripts\python.exe -m oselp diagnose --table T01 --device 2 --record-seconds 15 --transcribe
```

Restart the normal table launcher after testing. Normal recording now logs the selected input, finalized chunk levels, transcription time, segment count and explicit errors. Whisper stdout/stderr is retained beside each processed WAV as `.whisper.log`. Empty transcription is reported explicitly. Saved audio and metadata remain available for recovery.

Each run writes a `report.json` path to the terminal. Reports include recent source excerpts and local paths: review/redact before sharing. For troubleshooting, share the transcription text/error, `audio_observations`, `awaiting_analysis`, and recent transcription errors; the full recording is usually unnecessary.
