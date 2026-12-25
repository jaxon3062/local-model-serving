# Local model serving

**Status: goal agreed, plan in progress, 25 December 2026.** Nothing is built. The architecture is still being settled with the owner.

## Goal

One place on the owner's Mac to run and manage several small model services for his coding agents. It is a tool for daily use, not a system built to learn from or show.

The owner compares it to Kubernetes managing containers: services are declared once, and one interface shows what is running and controls it. Agents send every request to one address. A request starts the service it needs, and a service that has been idle for a while stops and gives its memory back.

The first and only service in version one is speech recognition (ASR). Others, such as a "decision model", come later.

## Requirements

From the owner's answers on 25 December 2026:

| Topic | Decision |
|---|---|
| Purpose | A working tool. Reuse existing software and write only what is missing |
| Access | This Mac only |
| Isolation | No real containers, because they cannot use the Mac's GPU. Services run as ordinary Mac processes |
| Management | One interface over all services |
| First service | ASR only. The candidate is [cohere-transcribe-2.0-nano-8bit](https://huggingface.co/mlx-community/cohere-transcribe-2.0-nano-8bit) |
| Memory | All model services together stay within 2 GB |

From the source chat: no streaming, start on request, and sleep when idle. The rest of that chat is ChatGPT's suggestion, not a requirement.

## Known facts

Checked on 25 December 2026. Nothing has been run yet.

**The Mac**

- Apple M4 with 16 GB of memory; about 10 GB of swap was in use. The disk had 25 GB free and was 95% full.
- `mlx-audio` 0.6.10 is installed, but its server fails to start because `uvicorn` is missing. The ASR service needs its own environment.

**The ASR model**

- It is already downloaded (543 MB). The licence is Apache 2.0.
- Its model card reports 0.7 GB peak memory and 113 times real time, measured on an M4 Pro. This Mac has a plain M4, and a long recording may need more memory, so both must be measured here.
- It covers 14 languages, including Chinese and English. The card recommends naming the language for clips under 4 seconds.
- The card says support was merged into `mlx-audio` on 7 December 2026 and must be installed from GitHub. PyPI now has 0.6.13; whether that release includes it is unchecked.

**[llama-swap](https://github.com/mostlygeek/llama-swap), a possible gateway**

- One program and one configuration file. Its documentation covers starting services on request, stopping them after an idle time, a transcription endpoint, a web page with running models and logs, and pass-through to services with other APIs.
- It can keep services within a total memory budget and stop idle ones to make room. The budget uses numbers declared in the configuration. It does not measure real memory or stop a service that uses more than it declared.

## Open decisions

1. Whether to use llama-swap or write a gateway.
2. What the management interface must offer beyond llama-swap's web page.
3. How agents call the service: a command with a skill, or MCP.
4. Whether a declared memory budget is enough, or real use must be enforced.
5. When the gateway starts, and how long a service stays idle before it stops.
6. What the transcription output looks like by default.
