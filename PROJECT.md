# Local model serving

**Status: draft goal, 25 December 2026.** Nothing is built and no architecture is chosen. The owner is still being asked about the requirements; the open decisions are at the end.

## Goal

One local service on the owner's Mac that lets his coding agents, such as Claude Code, use small specialised models. The first use is speech recognition (ASR).

Each model runs as its own separate worker behind a single entry point. A request starts the worker it needs. When no request has come for a while, the worker stops and gives its memory back.

## What the owner asked for

From his messages in the source chat:

- A local inference service that his coding agents can use for ASR.
- No streaming. He dropped that requirement during the chat.
- Later, several small models, each in its own container. His examples were speech synthesis (TTS) and image detection.
- A gate, proxy or router in front that starts an idle container on request and lets it sleep after a quiet period, like containers in web services.

He also said earlier in the chat that he wants to try different models from Hugging Face.

Everything else in the chat is ChatGPT's suggestion, not a requirement. That includes llama-swap, MCP, the memory scheduler, the manifest format and the distributed roadmap.

## Known constraints

Checked on the Mac on 25 December 2026:

| Fact | Why it matters |
|---|---|
| Apple M4 with 16 GB of memory; about 10 GB of swap was in use | Memory is the tightest limit. Idle models must really exit |
| 25 GB of free disk, 95% full | Few large models or container images will fit |
| Docker (OrbStack) and Apple's `container` tool are installed | Both run Linux, where MLX cannot use the Mac's GPU |
| `mlx-audio` 0.6.10 is installed, but its server fails to start because `uvicorn` is missing | The ASR server needs its own working environment |
| Cohere Transcribe 2.0 Nano is downloaded, in the original (874 MB) and 8-bit MLX (543 MB) versions | The first model needs no new download |
| The owner's Taiwanese Mandarin fine-tunes of that model are in the same cache | They are a possible later ASR model |

[llama-swap](https://github.com/mostlygeek/llama-swap) already documents starting model servers on demand, stopping them after an idle timeout, transcription and speech endpoints, and pass-through to servers with other APIs. It has not been tried here.

## Open decisions

1. Whether this is mainly a tool to use soon or a serving system to build and learn from.
2. Which agents and devices may call it.
3. Which models come first, and what counts as a working first version.
4. Whether "container" means real container isolation or only the start-and-sleep behaviour.
5. How much memory the models may use, and how long a first request may take.

The choice between an existing gateway and a custom one, the way agents call the service, and the way models are added all depend on these answers.
