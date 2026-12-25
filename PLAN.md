# Version one: architecture and plan

**Status: proposed, 25 December 2026. Waiting for the owner's approval; nothing is built.** The goal and requirements are in `PROJECT.md`.

## What it does

An agent runs `transcribe meeting.m4a` and gets text back. Behind that command, one gateway starts the speech model if it is not running, passes the request on, and stops the model after five idle minutes. Later models join by adding an entry to one file, and several can run at once while their declared memory adds up to 2 GB or less.

## Architecture

```text
Claude Code, Codex, omp, terminal
            |
      transcribe command            other commands or HTTP clients, later
            |                                   |
            +---------------+-------------------+
                            |
          llama-swap gateway, 127.0.0.1:9292      <- models.yaml
          routing, start and stop, memory budget     web page: status, logs, stop
                            |
        +-------------------+-------------------+
        |                   |                   |
   asr (version one)   dictation model     decision model
   mlx-audio server    later, if chosen    later
```

Each service is an ordinary Mac process with its own Python environment, so it can use the GPU and its dependencies cannot break another service.

| Part | Choice | Job |
|---|---|---|
| Gateway | [llama-swap](https://github.com/mostlygeek/llama-swap), current release v286 | One address, start on request, idle stop, memory budget, web page |
| Configuration | `models.yaml` in this repository | The one list of services: how to start each, its memory figure, its idle time |
| ASR service | `mlx-audio` 0.6.13 with its server parts, serving `cohere-transcribe-2.0-nano-8bit` | Speech to text |
| Agent access | `transcribe` command and one short skill | The same use in every agent and in the terminal |
| Start at login | A macOS LaunchAgent | Keeps only the gateway running |

## Several models at once

llama-swap has a routing mode called [`capacity`](https://github.com/mostlygeek/llama-swap/blob/main/docs/kb/guides/routing/groups-and-matrix.md) that fits this requirement. Each service declares its memory, and any combination within the total may run together.

```yaml
globalTTL: 300                 # stop after five idle minutes
routing:
  router:
    use: capacity
    settings:
      capacity:
        pools: { memory_mb: 2048 }
models:
  asr:
    cmd: <asr environment>/bin/python -m mlx_audio.server --host 127.0.0.1 --port ${PORT}
    checkEndpoint: /
    useModelName: mlx-community/cohere-transcribe-2.0-nano-8bit
    env: ["HF_HUB_OFFLINE=1"]  # never download by accident
    capacities: { memory_mb: 1024 }   # placeholder until measured
```

This is a sketch and has not been run. According to its documentation:

- **A new service fits:** it starts beside the others.
- **It does not fit, and others are idle:** the gateway stops idle ones to make room.
- **It does not fit, and all are busy:** the request waits.
- **One service declares more than 2 GB:** the configuration is rejected.

The gateway trusts the declared figures and does not measure memory. Each figure is therefore set from measured peak use plus a margin. Models that run together also share one GPU, so they slow each other down.

## The `transcribe` command

```text
transcribe FILE [--language zh] [--timestamps]
```

It prints plain text; `--timestamps` returns word times as JSON. Errors go to standard error with a non-zero exit code, so an agent can tell failure from an empty transcript.

Reading the `mlx-audio` 0.6.13 code showed three things the command must handle:

- **Language:** the model code defaults to English when no language is sent. The command always sends one, `auto` unless the user names it.
- **Audio size:** the server decodes a file at its original quality before shrinking it, which could take gigabytes for a long recording. The command first converts to 16 kHz mono with `ffmpeg`.
- **Style:** the server offers no switch between "clean" and "verbatim" transcripts, so version one gives verbatim ones, with fillers and repetitions.

## Steps

| Step | Work | It passes when |
|---|---|---|
| 1. ASR service alone | Build its environment; transcribe short English and Mandarin clips; measure peak memory and time for 1, 10 and 60 minutes of audio | Transcripts are sensible, and peak memory leaves room under 2 GB |
| 2. Gateway | Install llama-swap; write `models.yaml`; measure the first and later requests | A request starts the service, idling stops it, and its memory is released |
| 3. Several models | Test the budget with small stand-in services that hold no model | Two run at once when they fit; an idle one stops when they do not; a busy one is never stopped |
| 4. Agent access | Write the command and the skill | Claude Code, Codex and omp each transcribe a file when asked |
| 5. Daily use | Start at login; write a one-page README, including how to add a service | It works after logging out and in, and a second service is added by following the README |

If 60 minutes of audio does not fit in step 1, the command will split long recordings at quiet points and join the text.

Only the ASR model is loaded on this Mac during testing, and nothing else is downloaded except the software above.

## Not in version one

- Dictation and streaming. A search for a suitable model is under way; its result goes in `STREAMING_ASR.md`.
- The decision model, or any other model.
- Access from other devices, a custom dashboard, MCP, and a watchdog that enforces real memory use.

## Risks

| Risk | What we do |
|---|---|
| The model card's 0.7 GB peak was measured on another Mac | Measure in step 1 before building on it |
| The Mac already swaps heavily | Stop idle models, and report the effect on the first request |
| llama-swap and `mlx-audio` change quickly | Pin the versions that pass the tests |
| llama-swap's features are read from its documentation only | Steps 2 and 3 test the ones this plan needs; if one fails, bring the choice back to the owner |
