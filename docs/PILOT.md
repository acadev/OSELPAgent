# Room pilot and human comparison

The next test should be a rehearsal with the actual Dell laptops, microphones, room, and network. Existing software tests validate mechanics, not workshop capture quality.

## Pilot sequence

1. **Single laptop, 15 minutes.** Four volunteers, normal seating, explicit turns followed by natural interruptions. Start with a USB conference mic and compare a second run using the built-in mic. Organizers handle recording notice and setup before discussion. Participants receive no agent prompts.
2. **Three tables, 30 minutes.** One topic per table, using illustrative questions until final themes arrive. Include a deliberately shared theme, a conditional proposal, a minority objection, and an ambiguous Adapt/Transform idea. Synchronize round starts. Place laptops far enough apart to test table bleed. Use clocks visible to the operator for troubleshooting.
3. **Failure rehearsal.** Disable network for five minutes, restore it, restart a worker, and replay a delivered batch. Confirm that local capture continues, source counts do not grow on replay, and peers catch up without losing dissent. Stop a transcription process and recover complete WAVs with `watch`.
4. **Sticky-note rehearsal.** Use printed note IDs and legible block lettering. Photograph individual notes into each table's watched folder. Include one hard-to-read note and confirm that OCR is not presented as verified. Whole-board OCR is outside the current implementation.
5. **Sustained rehearsal, 45–60 minutes.** Use the final cadence on AC power. Record Windows memory, CPU, free disk, recording overflow alerts, event backlog, and time from speech to displayed card. The 1–2 second Mac model calls already measured do not predict Dell performance.

## Provisional acceptance gates

These are proposed targets to agree before deployment, not observed results.

| Measure | Initial pilot target | How to measure |
|---|---|---|
| Durable capture | All complete chunks present; no unexplained gaps | Audio duration, sidecars and overflow alerts |
| Speech fidelity | Word error rate at most 20% in normal speech; track overlap separately | Human reference transcript for sampled intervals |
| Speaker assignment | At least 90% precision on assigned segments; report unknown coverage separately | Anonymous human labels and time alignment |
| Speaker coverage | At least 75% of intelligible non-overlapped speech assigned for an individual-voice demonstration | Report precision and coverage together |
| Idea recall | At least 85% of reference substantive ideas represented | Independent human coding |
| Factual support | At least 95% of sampled summary claims supported; zero invented decisions | Source-linked review, with severity labels |
| Dissent retention | All deliberately planted minority objections preserved | Predesignated rehearsal checks |
| PATH utility | At least 80% within human-accepted label sets | Two reviewers, allowing multi-label ambiguity |
| Online display delay | Median under 90 seconds; 95th percentile under 180 seconds | Speech timestamp → analyzed card timestamp |
| Backlog | Returns to baseline after the interruption; no sustained growth at normal conversation rate | Pending counts and elapsed times |
| Memory | Peak below 7 GB total used on 8 GB laptop, without sustained paging | Task Manager / Performance Monitor |
| Sticky accuracy | At least 90% words correct for the agreed note style | Paired photo/transcription review |

If live speaker gates fail, demonstrate table summaries live and label individual summaries as a post-round experimental feature. Do not claim the full individual-voice capability is ready. If model fidelity fails, retain transcripts and present source excerpts rather than unsupported synthesized claims. No escalation question is sent to participants; the operator sees service alerts.

## Compare with conventional sticky notes and text notes

Use the **same discussions** for passive AI capture and normal human note taking so topic difficulty is shared. Human note takers should not see AI outputs before finishing their notes. Participants can use usual stickies without being asked to accommodate the model beyond a pre-agreed legible note style. Keep these outputs distinct:

- Human notes and original physical stickies.
- AI summaries from audio only.
- AI summaries from sticky-note OCR only.
- A combined view, retaining source type and avoiding counting the same idea twice as independent support.

The current application provides source provenance and exports, but not automatic semantic deduplication or a source-filter UI. Reviewers can separate sources in exported JSON; a dedicated comparison view can be added after the pilot.

Build a reference idea list from sampled audio plus note photos, using two independent human reviewers and reconciliation. Blind reviewers to whether each final summary came from AI or humans where practical. Compare idea recall, unsupported claims, dissent retention, speaker attribution, PATH labeling, cross-topic connections judged useful, time to produce a usable summary, and operator effort. Normalize by distinct ideas rather than word count. A cross-table link is useful only if reviewers can identify its supporting evidence; visually attractive links alone do not count as collaboration.

Counterbalance table/topic assignments or repeat with a second round to reduce facilitator and topic effects. With only a few tables, report descriptive results and representative errors; avoid causal claims or statistical significance from a small convenience sample. Keep an error log: missed turn, wrong speaker, merged dissent, omitted condition, wrong PATH, OCR corruption, duplicated source, and invented connection.

## Information needed for the next iteration

Final themes and workshop questions for each topic; number of tables and participants per table; round duration and rotation pattern; microphone availability; whether individual voices need to be live or can be post-round; venue WLAN restrictions; availability of a coordinator/projection laptop; and the workshop recording/retention arrangement. These can refine the existing prototype without changing the evidence schema.
