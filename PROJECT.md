# Local model serving

**Status: goal agreed, 25 December 2026.** Nothing is built. The proposed architecture and steps are in `PLAN.md` and wait for the owner's approval.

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
| Memory | All model services together stay within 2 GB. A declared figure per service is enough; no watchdog |
| Running together | Several models must be able to run at the same time within that cap |
| Gateway | llama-swap, with its configuration file and web page as the management interface |
| Agent access | A `transcribe` command with a short skill, not MCP |
| Start and stop | The gateway starts at login; a model stops after five idle minutes |
| Output | Plain text and automatic language detection by default; options for language and word timestamps |
| Testing | The chosen ASR model may be loaded on this Mac |
| Next interest | A streaming model for local dictation, being researched separately |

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
- The card says support must be installed from GitHub, but that is out of date: the `mlx-audio` 0.6.13 package on PyPI contains it.

**[llama-swap](https://github.com/mostlygeek/llama-swap), the chosen gateway**

- One program and one configuration file. Its documentation covers starting services on request, stopping them after an idle time, a transcription endpoint, a web page with running models and logs, and pass-through to services with other APIs.
- It can keep services within a total memory budget and stop idle ones to make room. The budget uses numbers declared in the configuration. It does not measure real memory or stop a service that uses more than it declared.

## Open decisions

1. Approval of `PLAN.md`.
2. Whether and how to add dictation, once the streaming search reports.
