# Version one: architecture and plan

**Status: approved by the owner and built, 25 December 2026.** The goal and requirements are in `PROJECT.md`, the results of each step are below, and daily use is in `README.md`.

## What it does

The owner dictates in Orca, or an agent runs `transcribe meeting.m4a`, and gets text back. Behind both, one gateway starts the speech model if it is not running, passes the request on, and stops the model after five idle minutes. Later models join by adding an entry to one file, and several can run at once while their declared memory adds up to 2 GB or less.

## Architecture

```text
Claude Code, Codex, omp, terminal          Orca's dictation
            |                                   |
      transcribe command                        |
            |                                   |
            +---------------+-------------------+
                            |
          llama-swap gateway, 127.0.0.1:9292      <- models.yaml
          routing, start and stop, memory budget     web page: status, logs, stop
                            |
        +-------------------+-------------------+
        |                   |                   |
   asr (version one)   streaming model     decision model
   mlx-audio server    later, if chosen    later
```

Each service is an ordinary Mac process with its own Python environment, so it can use the GPU and its dependencies cannot break another service.

| Part | Choice | Job |
|---|---|---|
| Gateway | [llama-swap](https://github.com/mostlygeek/llama-swap), pinned at v286 | One address, start on request, idle stop, memory budget, web page |
| Configuration | `models.yaml` in this repository | The one list of services: how to start each, its memory figure, its idle time |
| ASR service | `mlx-audio` 0.6.13 with its server parts, serving `cohere-transcribe-2.0-nano-8bit`, started by `services/asr/server.py` | Speech to text, with the defaults and memory limits our clients need |
| Dictation | Orca's "OpenAI-compatible" speech entry | The first client |
| Agent access | `transcribe` command and one short skill | The same use in every agent and in the terminal |
| Start at login | A macOS LaunchAgent | Keeps only the gateway running |

## Several models at once

llama-swap has a routing mode called [`capacity`](https://github.com/mostlygeek/llama-swap/blob/main/docs/kb/guides/routing/groups-and-matrix.md) that fits this requirement. Each service declares its memory, and any combination within the total may run together.

The configuration is in `models.yaml`. The behaviour below comes from llama-swap's documentation, and `tests/several_models.py` confirms it:

- **A new service fits:** it starts beside the others.
- **It does not fit, and others are idle:** the gateway stops idle ones to make room.
- **It does not fit, and all are busy:** the request waits.
- **One service declares more than 2 GB:** the configuration is rejected.

The gateway trusts the declared figures and does not measure memory. Each figure is therefore set from measured peak use plus a margin. Models that run together also share one GPU, so they slow each other down.

## Orca's dictation

Orca records until the owner stops, at most 10 minutes, then sends one WAV file and waits for one JSON answer. Reading its code (version 1.4.323) and testing showed three things the service must handle:

- **Answer format:** Orca does not ask for a format, and `mlx-audio` would answer in NDJSON. The launcher makes JSON the default.
- **Language:** Orca sends one only if the owner chooses it, and `mlx-audio` would assume English. The launcher makes automatic detection the default. The owner speaks mostly English, so English is the right choice in Orca (see [Which language to choose](#which-language-to-choose-in-orca)).
- **Chinese characters:** the model writes Simplified, and the launcher converts it to Traditional for every client.
- **Saving the entry:** Orca first sends an empty form and refuses to save if the answer is 404, which is what llama-swap gives on its usual address. The base URL `http://127.0.0.1:9292/upstream/asr/v1` names the service, so the service itself answers and Orca saves.

llama-swap's request filters cannot supply the defaults, because they change only JSON requests, not file uploads.

## The `transcribe` command

```text
transcribe FILE [--language CODE] [--timestamps]
```

It prints plain text; `--timestamps` returns word times as JSON. Errors go to standard error with a non-zero exit code, so an agent can tell failure from an empty transcript.

- **Any format:** it converts the file to 16 kHz mono with `ffmpeg`, so video and compressed audio work too.
- **Long recordings:** it cuts them at quiet points into parts of at most 5 minutes and joins the text. Short parts also keep a dictation from waiting long behind a file.
- **Style:** the server offers no switch between "clean" and "verbatim" transcripts, so version one gives verbatim ones, with fillers and repetitions.

## Steps

| Step | Work | It passes when |
|---|---|---|
| 1. ASR service alone | Build its environment; transcribe short English and Mandarin clips; measure peak memory and time for 1, 10 and 60 minutes of audio | Transcripts are sensible, and peak memory leaves room under 2 GB |
| 2. Gateway | Install llama-swap; write `models.yaml`; measure the first and later requests | A request starts the service, idling stops it, and its memory is released |
| 3. Several models | Test the budget with small stand-in services that hold no model | Two run at once when they fit; an idle one stops when they do not; a busy one is never stopped |
| 4. Agent access | Write the command and the skill | Claude Code, Codex and omp each transcribe a file when asked |
| 5. Daily use | Start at login; write a one-page README, including how to add a service | It works after logging out and in, and a second service is added by following the README |

### Results, 25 December 2026

| Step | Result |
|---|---|
| 1. ASR service alone | **Passed after limiting memory.** Unmodified, `mlx-audio` peaked at 3.1 GB for 10 minutes. With the limits in `services/asr/server.py` it peaks at 1.05 GB, or 1.23 GB with word times. One 60-minute request still needed 2.1 GB, so the service refuses more than 11 minutes and the command sends parts |
| 2. Gateway | **Passed.** A request starts the service; it stopped 302 seconds after the last request and its process was gone |
| 3. Several models | **Passed** with stand-ins, in `tests/several_models.py` |
| 4. Agent access | **Passed.** Claude Code, Codex and omp each transcribed a file when asked. Codex had to leave its sandbox to reach the gateway |
| 5. Daily use | **Partly passed.** The gateway runs as a LaunchAgent and a second service was added by following the README. Logging out and in waits for the owner |

| Measured on this Mac | Time | Peak memory of the service |
|---|---|---|
| Dictation of a few seconds, model stopped | 0.7 to 2.4 s | |
| Same, model running | 0.15 to 0.5 s | 0.8 GB |
| Dictation of 10 minutes, model stopped / running | 10 to 12 s / 9 s | 1.05 GB |
| 60-minute file with `transcribe` | 80 s | 1.0 GB |
| Two 10-minute requests with word times and a dictation at once | | 1.29 GB, so 1,400 MB is declared |

- **Orca waits long enough.** It allows 30 seconds plus about 15 seconds for each minute recorded. The longest wait seen was 12 seconds, behind two agents transcribing long files at once.
- **A colder start may take longer.** The model file was probably still in the Mac's file cache in every test, as when it was used earlier the same day. The first start after a login was not measured.
- **Chinese comes out in Traditional characters.** The model itself writes Simplified. The conversion takes under 1 ms for a sentence, plus about 60 ms for the first Chinese text after a start. In 110 real clips that the model heard correctly, every converted character matched the reference.
- **Accuracy was only read, not measured, in these first tests.** They used fourteen short clips: Taiwan Mandarin and mixed speech from public recordings, and English, Mandarin and mixed sentences spoken by the Mac's own voices. Everyday sentences were mostly right. Literary Mandarin had many wrong characters, and "GitHub Actions" became "git hop actions".

### Which language to choose in Orca

The same clips were sent through the gateway without a language, with `en`, and with `zh`, which is what Orca sends for Traditional Chinese.

| Clips | No language | `en` | `zh` |
|---|---|---|---|
| 125 short English commands, five Mac voices, all under 2 s: came out exactly right | 114 | 113 | 106 |
| Same clips: came out in Chinese | 0 | 0 | 9 |
| 133 fragments under 2.5 s, cut from 8 clips of real English speech: came out in another language | 1 | 0 | 45 |
| 200 real Taiwan Mandarin clips: characters wrong | 11.4% | 14.4% | 10.8% |
| Same clips: came out without any Chinese | 1 | 3 | 0 |

- **`zh` is wrong for English speech.** "Looks good to me." became 六月之一。 Sentences of 3 seconds or more were mostly the same with every setting, but `zh` also dropped small words.
- **`en` is the best fit for mostly English speech**, but only slightly ahead of no language. The difference is a few very short clips, where no language gave French or Japanese.
- **Limits:** the real English comes from few speakers, none of them the owner, and the technical sentences are synthetic voices. The fragments are cut from the middle of sentences, which is harder than real dictation.

## Not in version one

- Live text while speaking. It needs a streaming model; the research is in `STREAMING_ASR.md` and `STREAMING_FINETUNE.md`.
- The decision model, or any other model.
- Access from other devices, a custom dashboard, MCP, and a watchdog that enforces real memory use.

## Risks

| Risk | What we do |
|---|---|
| The gateway trusts the declared memory and never measures it | The ASR service limits itself, and its figure comes from measurement on this Mac |
| The Mac already swaps heavily | Stop idle models. The first request after a long idle time may be slower than measured here |
| llama-swap and `mlx-audio` change quickly, and the launcher relies on `mlx-audio` internals | Versions are pinned; run the checks in `README.md` before upgrading |
| Orca may change what it sends | `tests/orca.mjs` repeats its requests; compare it with Orca's code if dictation stops working |
