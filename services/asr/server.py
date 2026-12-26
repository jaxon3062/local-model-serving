"""The mlx-audio server, with the defaults our clients rely on and bounded memory.

OpenAI's clients, Orca's dictation among them, may send only a model and a file. mlx-audio
would then answer in NDJSON and assume English. Here such a request gets one JSON object
and automatic language detection. Values a client sends still win, except the model name:
this service runs one model, whose memory use was measured. Chinese is answered in
Traditional characters unless the language is zh-Hans.

As shipped, mlx-audio used 3 GB for a 10-minute recording and kept growing with length.
The gateway trusts the memory figure in models.yaml, so measure again after changing a
limit here or upgrading mlx-audio.
"""

import functools
import inspect
import os
import signal
import threading
import time

import mlx.core as mx
from fastapi import Form, HTTPException
from mlx_audio import server
from mlx_audio.stt.models.cohere_asr_v2 import cohere_asr_v2

from traditional import convert_transcript

MODEL = "mlx-community/cohere-transcribe-2.0-nano-8bit"
PATH = "/v1/audio/transcriptions"
DEFAULTS = {"response_format": "json", "language": "auto"}
MB = 1024**2
SAMPLE_RATE = 16000
MAX_MINUTES = 11  # Orca records at most 10


def bound_memory() -> None:
    # Audio is cut into chunks of varying length, so MLX rarely reuses a freed buffer and
    # its cache grows with every chunk.
    mx.set_cache_limit(64 * MB)
    # Word timestamps buffer about 0.8 MB per second of audio up to this limit (4 GB in
    # mlx-audio), and align longer recordings one 35-second chunk at a time.
    cohere_asr_v2._MAX_ALIGNMENT_BYTES = 64 * MB

    read = server.audio_read

    def read_bounded(file, **_):
        # Decode straight to what the model takes, not to 64-bit samples at the original
        # rate, and no further than needed to see that a recording is too long.
        limit = MAX_MINUTES * 60
        audio, rate = read(
            file,
            dtype="int16",
            sample_rate=SAMPLE_RATE,
            nchannels=1,
            duration=limit + 1,
        )
        if len(audio) > limit * rate:
            raise HTTPException(
                413, f"Audio is longer than {MAX_MINUTES} minutes. Send it in parts."
            )
        return audio, rate

    server.audio_read = read_bounded


def set_transcription_defaults() -> None:
    endpoint = server.stt_transcriptions
    parameters = dict(inspect.signature(endpoint).parameters)
    for name, value in DEFAULTS.items():
        parameters[name] = parameters[name].replace(default=Form(value))

    @functools.wraps(endpoint)
    async def transcriptions(**fields):
        return await endpoint(**{**fields, "model": MODEL})

    transcriptions.__signature__ = inspect.Signature(list(parameters.values()))
    routes = server.app.router.routes
    routes.remove(next(r for r in routes if getattr(r, "path", None) == PATH))
    server.app.post(PATH)(transcriptions)


def write_traditional_chinese() -> None:
    # Every output format is made from what the model returns, so convert it there.
    generate = cohere_asr_v2.Model.generate

    @functools.wraps(generate)  # the server reads its parameters
    def generate_traditional(self, audio, *, language="en", **options):
        simplified = language == "zh-Hans"
        result = generate(
            self, audio, language="zh" if simplified else language, **options
        )
        if not simplified and language != "ja":
            convert_transcript(result)
        return result

    cohere_asr_v2.Model.generate = generate_traditional


def stop_with_gateway() -> None:
    """Without this, a crashed gateway would leave the model in memory with nobody to stop it."""
    gateway = os.getppid()

    def watch():
        while os.getppid() == gateway:
            time.sleep(2)
        os.kill(os.getpid(), signal.SIGTERM)

    threading.Thread(target=watch, daemon=True).start()


if __name__ == "__main__":
    stop_with_gateway()
    bound_memory()
    set_transcription_defaults()
    write_traditional_chinese()
    server.main()
