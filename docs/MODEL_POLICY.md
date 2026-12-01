# Model provenance and deployment policy

As of December 1, 2026, the workshop text-model client defaults to IBM Granite and excludes Qwen. This implements the requested non-Chinese model preference as an explicit developer-based selection policy. It is not a claim that any nationality makes a model safe or unsafe, nor a supply-chain or security certification.

| Use | Current candidate | Status |
|---|---|---|
| Text extraction and optional peer review | IBM `granite3.3:2b` | Default; must pass the same quality and hardware gates as other models |
| Text comparison candidate | Hugging Face `smollm2:1.7b` | Permitted, not benchmarked here |
| Speech recognition | OpenAI Whisper base.en through whisper.cpp | Retained; actual audio quality and Dell performance unverified |
| Speaker segmentation and embeddings | Explicit local paths only | No replacement pair qualified; previous 3D-Speaker recommendation withdrawn |
| Sticky-note OCR | Local Tesseract installation and language data | Printed-fixture integration tested; deployment files still require provenance review |

IBM identifies the Granite team as developer and Apache 2.0 as its license in the [official model card](https://huggingface.co/ibm-granite/granite-3.3-2b-instruct). The [official Ollama tag](https://ollama.com/library/granite3.3:2b) is roughly 1.5 GB, Q4_K_M. Hugging Face identifies its Smol Models Research team and Apache 2.0 licensing in the [SmolLM2 model card](https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct). These identify publishers and licenses, not the provenance of every training example, contributor, dependency, or hosting location.

## Enforced in the application

- New text-model clients accept only the two explicit local tags in `oselp/models.py`. Qwen tags and cloud-routed model names are rejected. No automatic model substitution is attempted.
- The text-model endpoint must be localhost. No model tool-execution permissions are supplied.
- Incoming peer digests using an unapproved text-model name are rejected. Raw observation sharing remains unchanged. Update all laptops to the same policy and start fresh databases before a real workshop.
- Existing historical databases and benchmark files are not deleted or relabeled. A pre-existing Qwen interpretation can still appear when an old database is opened; it must not be confused with a fresh Granite run.

## Limits and deployment controls

A tag can be replaced locally, and a localhost Ollama endpoint is still a software service. The allowlist does not inspect model contents, prove developer origin, or prevent a modified runtime from making network connections. For the workshop, obtain weights and runtimes from reviewed sources, record SHA-256 digests and versions, and distribute the same artifacts to every laptop. Validate file hashes before use. Prefer non-executable model formats; do not enable remote model code execution.

After downloading models, local inference should be tested with external network access disabled. Local table-to-table traffic can remain enabled on a dedicated LAN. Set and verify firewall/egress controls separately; this application does not configure Windows networking. A successful offline rehearsal is evidence of offline operation in that configuration, not proof that every component is trustworthy.

The optional sherpa-onnx speaker adapter is especially important to distinguish from the text model: changing Qwen does not change segmentation/embedding weights or the runtime's maintainers and dependencies. It remains an unqualified optional feature. Do not use the old 3D-Speaker recommendation for a non-Chinese-weight deployment. There is no origin check for arbitrary local speaker-model paths. Have the intended speaker models and runtime approved independently before enabling diarization, or retain unknown-speaker transcription for the first pilot.

These controls reduce exposure while preserving uncertainty. A separate security review is needed for any institutional authorization claim. Keep security assurance distinct from summary accuracy: a locally run model can still invent claims or miss dissent.
