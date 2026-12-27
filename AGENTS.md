# Local model serving

This macOS gateway starts local models on demand for Orca and command-line clients. LaunchAgent keeps the gateway available, not the speech model.

## Run and check

- Install or update: `./install.sh` (not run). This changes the LaunchAgent and gateway; it is not a check. See [README.md](README.md) for prerequisites and cached weights.
- Transcribe: `bin/transcribe clip.wav` (not run; loads ASR on demand).
- Fast check: `services/asr/.venv/bin/python tests/traditional_chinese.py` passed without a gateway or model.
- Capacity: `services/asr/.venv/bin/python tests/several_models.py` (not run; starts a second gateway).
- Orca connection: `node tests/orca.mjs http://127.0.0.1:9292/upstream/asr/v1` (not run).
- Dictation: `node tests/orca.mjs http://127.0.0.1:9292/upstream/asr/v1 asr clip.wav` (not run; live inference).

## Layout

- `models.yaml` registers services and declares memory use. `launchd/` holds the template, not the installed plist.
- `services/asr/server.py` adapts mlx-audio; `traditional.py` converts text while preserving alignment.
- [PROJECT.md](PROJECT.md) sets requirements. [PLAN.md](PLAN.md) records implementation and measurements. Streaming notes describe research, not the installed service.

## Rules

- Do not run training or evaluation on this Mac without explicit owner approval.
- Follow [SYSTEM_DESIGN.md](SYSTEM_DESIGN.md) for localhost access, capacity, and Chinese output. The gateway trusts declared memory, so measure before changing reservations.
- Review the [upgrade checks](README.md) when changing mlx-audio: the wrapper depends on its internals.

## Done means

Verify text and timestamp behavior for conversion changes. For gateway changes, report capacity and Orca checks separately; a passing conversion test does not exercise either.
