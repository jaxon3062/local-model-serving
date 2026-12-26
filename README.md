# Local model serving

One gateway on this Mac starts small model services when a request arrives, lets several run together within 2 GB, and stops each after five idle minutes. The first service is speech recognition. The reasons behind the design are in `SYSTEM_DESIGN.md`.

## Use

- **See and control everything:** <http://127.0.0.1:9292/ui/> shows what is running and the logs, and can stop a service.
- **Transcribe a file:** `transcribe recording.m4a`, with `--language zh` or `--timestamps` if needed. Agents find the command through the `transcribe` skill.
- **Dictate in Orca:** Settings, Voice, Speech Model, Cloud, OpenAI-compatible:

| Field | Value |
|---|---|
| Base URL | `http://127.0.0.1:9292/upstream/asr/v1` |
| Model | `asr` |
| API Key | leave empty |
| Language | English |

**Keep Orca's Language on English for mostly English speech.** Chinese is still recognised and written in Chinese, with somewhat more errors, and a very short sentence may come out as English words. Auto-detect is nearly as good for English and better for Chinese. Do not choose Chinese or Traditional Chinese: short English sentences then often come out as Chinese. The numbers are in `PLAN.md`.

**Chinese is always written in Traditional characters**, for every client. Only characters are converted, not vocabulary, so 软件 becomes 軟件. For Simplified, use `transcribe FILE --language zh-Hans`, or send `zh-Hans` as the language.

## Install or update

Run `./install.sh`. It needs `uv` and `ffmpeg`, and the model must already be in the Hugging Face cache, because the service never downloads. macOS asks once whether `llama-swap` may use the Documents folder, where this project is; the gateway waits until you allow it. Expect the question again after a new llama-swap version.

Before moving to a new version of llama-swap (`install.sh`), mlx-audio or OpenCC (both in `services/asr/pyproject.toml`), run the checks below.

## Add a service

1. Give it its own environment under `services/`, and make it listen on `127.0.0.1` and the port it is given. It should also stop when its parent process ends, as `services/asr/server.py` does, or a crash of the gateway leaves it in memory.
2. Measure its peak memory under the largest request it should accept: `footprint -p PID | grep peak`.
3. Add an entry under `models:` in `models.yaml`. The gateway reloads the file by itself.

```yaml
  my-service:
    cmd: services/my-service/run --host 127.0.0.1 --port ${PORT}
    checkEndpoint: /health                # must answer 200 once it is ready
    capacities: { memory_mb: 500 }        # measured peak plus a margin
```

Call it at `http://127.0.0.1:9292/upstream/my-service/...`, or at `/v1/...` with `"model": "my-service"` if it follows OpenAI's API. All declared figures that should run together must fit in 2048. The gateway does not check real memory use.

## Check

```sh
~/.local/bin/llama-swap -config models.yaml -validate
services/asr/.venv/bin/python tests/several_models.py              # the shared memory budget
services/asr/.venv/bin/python tests/traditional_chinese.py         # Traditional characters
node tests/orca.mjs http://127.0.0.1:9292/upstream/asr/v1          # Orca's check when saving
node tests/orca.mjs http://127.0.0.1:9292/upstream/asr/v1 asr clip.wav [en]   # a dictation
```

`clip.wav` must be 16 kHz mono 16-bit. The gateway's own log is `~/Library/Logs/local-model-gateway.log`.

## Remove

```sh
launchctl bootout gui/$UID/local.model-gateway
rm ~/Library/LaunchAgents/local.model-gateway.plist ~/Library/Logs/local-model-gateway.log
rm ~/.local/bin/llama-swap ~/.local/bin/transcribe
rm ~/.claude/skills/transcribe ~/.agents/skills/transcribe
rm -r services/asr/.venv
```

The downloaded model stays in `~/.cache/huggingface/hub`.
