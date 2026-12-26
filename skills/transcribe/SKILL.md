---
name: transcribe
description: Turn speech in a local audio or video file into text with the user's own local model, using the `transcribe` command. Use whenever the user asks to transcribe, get the text or words of, summarise, search or quote a recording, voice memo, meeting, lecture, podcast or video file on this Mac, or gives an audio file whose content is needed. Nothing leaves the Mac. Not for live dictation, translation, speaker labels or generating speech.
---

# Transcribe

```sh
transcribe FILE                  # plain text
transcribe FILE --language en    # name the language instead of detecting it
transcribe FILE --timestamps     # JSON: {"text", "words": [{"word", "start", "end"}]}, in seconds
```

- Takes any audio or video format ffmpeg reads, of any length. Expect about 1 second per minute of audio, plus a few seconds when the model has been idle.
- Languages: ar de el en es fr it ja ko nl pl pt vi zh. Detection is the default and handles mixed Chinese and English. Name the language for clips under 4 seconds, but only if you know it: English named as `zh` can come out as Chinese.
- Chinese comes out in Traditional characters as used in Taiwan, with the speaker's own vocabulary. Do not convert it again. Use `--language zh-Hans` only if the user asks for Simplified. A character with several Traditional forms (里, 后, 干) is occasionally wrong.
- Recordings over 5 minutes are cut at pauses; each part starts a new line of text.
- A non-zero exit code means failure, with the reason on standard error. Empty output with exit code 0 means no speech was found.
- The transcript is raw model output. Names and technical terms may be wrong, so do not present them as verified.
- The command talks to `127.0.0.1:9292`. If it cannot reach the gateway inside a sandbox, run it again outside the sandbox before looking further. If that fails too, see `README.md` in `~/Documents/Projects/local-model-serving`.
