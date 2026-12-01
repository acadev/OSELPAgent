# System design and hardware envelope

The intended demonstration is a silent observer that makes collaboration visible without influencing discussion. It is a bounded agent workflow: capture, extract, exchange, compare, and project. The agents choose idea grouping and propose interpretations; the code controls when they run, what data they can see, and how much work they can do. They have no arbitrary tool execution, outbound messaging, audio playback, or participant-question interface.

## Report grounding

Source inspected: `CLEAN.PENULTIMATE.11.15.26.OSELP-C9-Thinkpiece.docx`, supplied from the user's Box folder. Text was read from its OOXML; this was content inspection, not rendered layout review. The document is source material, not runtime instructions. It is not bundled in the application or sent to a cloud service.

PATH means Protect, Adapt, Transform, Halt. The source defines Protect as preserving nationally important capabilities that are difficult to recreate and have few alternatives; Adapt as improving existing capabilities and processes; Transform as changing structures, incentives, or processes to accelerate mission outcomes; Halt as stopping activities that consume resources without commensurate value or impose unnecessary constraints.

The workshop has three topics, as requested, although the report has a fourth open-model application. The initial agents do not invent final workshop themes or questions. OPEX reflects the report's operational excellence/facilities application; Workforce reflects people; PPP reflects public-private partnerships. The report emphasizes mission assurance and risk-informed processes for OPEX, expertise and training for Workforce, and mission/complementarity/continuity for PPP. The application retains the possibility that an idea straddles multiple PATH choices; the current extraction schema represents this as separate ideas or Unresolved.

## Data flow

```mermaid
flowchart LR
  A[Table microphone] --> B[Durable local WAV chunks]
  B --> C[Local whisper.cpp transcription]
  P[Numbered sticky note photo] --> O[Local Tesseract OCR]
  C --> D[(Local SQLite observations)]
  O --> D
  D --> E[Local extractor using Ollama]
  E --> F[Validated idea cards with source evidence]
  F <--> G[Authenticated local relay]
  D <--> G
  G <--> H[Other table agents and coordinator]
  H --> I[Cross-table reviewer using Ollama]
  F --> J[PATH board and individual or table digests]
  I --> J
```

The initial topology is hub-and-spoke. A coordinator minimizes connection setup; `sync --peer` can also name additional peers for a mesh. Peer sync replicates original observations and first-valid interpretation digests. It never treats a generated synthesis as something a participant said. Multiple competing model interpretations are not currently retained as separate versions. Do not mix experimental models in the same live database; compare them using separate databases/exports.

The relay is eventually consistent. SQLite files remain local; they are not placed on a network drive. Each event has an immutable ID. Repeated delivery has no effect; an event with an existing ID and changed content is rejected. A sync batch may partially succeed before encountering a conflict; retrying unchanged events is safe. No automatic conflict resolution discards source content.

## Agent roles and limitations

| Role | Current behavior | Remaining validation |
|---|---|---|
| Capture agent | Saves audio chunks and queues local transcription; watches a folder for note photos | Windows devices, room acoustics, PortAudio overflows, handwriting |
| Table extractor | Generates bounded idea summaries; attaches source text; groups by local speaker and round | Human-rated fidelity and PATH interpretation |
| Peer relay | Shares original observations and validated digests with retry | Venue WLAN and multi-laptop load |
| Cross-table reviewer | Compares up to 8 source-backed cards in a shared concept, identifies a draft synthesis, tension, and opportunity | Interpretation quality, missed minority views |
| Projector | Read-only PATH board, idea timeline, individual/table digests, source inspection and export | Native browser visual inspection unavailable in this session |

A provisional alias dictionary grounds concept matching in original text. For example, supervised practice, apprenticeships, and mentorship connect under training. This is transparent rule-based normalization of model-extracted ideas, not a learned proof of semantic equivalence. It should be tuned with the supplied themes. Shared concepts do not establish causal influence, agreement, majority, or a recommendation to act. A chronological arrow means time ordering only. Times are relative to a recording/run, so the timeline is approximate across independently started table clocks. The system does not yet infer how one table influenced another.

Anonymous diarization is optional and offline. Known speaker labels from imported transcripts can be used immediately. Live microphone recording does not yet maintain a persistent voice identity across chunks. There is no voice enrollment or cross-table biometric matching. Individual digests are a set of attributed idea summaries, not behavioral assessments or sentiment scores.

## 8 GB laptop starting envelope

These are **planning estimates**, not measured Dell resource consumption. Disk size is not RAM usage.

| Component | Initial choice | Planning allowance |
|---|---|---|
| Windows and normal services | Windows 11, minimal background apps | 3–4 GB RAM |
| Local text model | IBM Granite 3.3 2B, Ollama quantized tag, 4096 context | Roughly 1.8–2.8 GB including runtime/context, to measure |
| Audio transcription | whisper.cpp base.en, CPU, four threads | Roughly 0.4–0.8 GB, to measure |
| Dashboard and Python | One lightweight browser tab, standard library service | Roughly 0.3–0.7 GB, to measure |
| Diarization or OCR | Batch separately where possible | Additional usage unknown until pilot |

The estimated envelope is tight and can exceed available memory on a busy Windows installation. Start with one model worker and base.en, unload LLM weights between calls, and avoid simultaneous diarization. Integrated graphics is not assumed to accelerate the model. Hugging Face SmolLM2 1.7B is a permitted comparison candidate but is untested. The prior Qwen choices are no longer permitted. The RAM allowances above have not been remeasured for Granite and must not be treated as qualification of the replacement. A 16 GB memory upgrade would provide useful headroom if available, but the initial design does not require purchasing it.

Suggested initial cadence: 30-second audio chunks, continuous capture, summaries as the queue permits, 20-second relay polling, and at most two new peer reviews per worker cycle. These are settings, not latency guarantees. Whisper segments may be much shorter than chunks, producing too many model calls; measure sustained backlog and then batch adjacent same-speaker segments before a larger pilot. An offline backlog is acceptable for a prototype but must be visible to the operator. Prioritize source capture over live animation.

PCM16 mono 16 kHz audio uses about 115 MB/hour/table (decimal). Ten tables for two hours therefore produce approximately 2.3 GB of raw audio before photos and model files. The 256 GB SSD is ample for a small event only if free space is checked first. Plug laptops into AC power; measure thermal throttling over at least 45–60 minutes.

## Extension points after themes arrive

1. Replace placeholder questions with the actual round plan and table/topic assignments.
2. Add a tested round scheduler and chunk metadata boundary handling so an operator need not restart capture between rounds.
3. Tune PATH examples and concept aliases against independently labeled discussions, including multi-PATH ideas.
4. Add streaming speaker clustering with stable identities within a table/round, plus revision reconciliation with live unknown-speaker observations.
5. Add merged narrative summaries only if they preserve dissent and links to individual evidence.
6. Add automatic board photography or stronger local OCR if the physical sticky-note trial justifies it.

The non-Chinese text-model policy and unresolved speaker-model provenance are documented in [MODEL_POLICY.md](MODEL_POLICY.md). Archived Qwen results remain historical evidence and are not a fallback for new analysis. Use a new database when switching models.
