# Streaming speech recognition for dictation

**Status: research only, 25 December 2026.** No model was downloaded or run and nothing was installed. Every speed, memory and accuracy figure comes from a linked source, mostly the model's own authors. Text marked *Inference* is our reasoning.

**Assumption, since corrected:** this research assumed dictation in Mandarin as spoken in Taiwan, English, and both in one sentence. The owner has now said that he dictates mostly in English, with any Chinese written in Traditional characters. The search favoured Chinese, so its recommendation must be checked again for English before anyone acts on it. The findings below are unchanged.

## Recommendation

**First choice: X-ASR zh-en, the 480 ms version, 8-bit, with Traditional output.** It truly streams, handles mixed Chinese and English, adds punctuation, and is small enough to run beside the file transcription model. It runs on the processor through sherpa-onnx, whose own guide shows it streaming on an Apple M4. Use the [repackaged copy that writes Traditional characters](https://huggingface.co/Luigi/x-asr-zh-tw-en-streaming-native-demo): the same model with a converted character table.

**Fallback: Qwen3-ASR-0.6B-zh-TW, 8-bit for MLX.** It is tuned for Taiwan Mandarin and mixed speech and reports fewer errors. It does not truly stream: it re-reads recent audio about every two seconds, so words appear later, and it needs more memory.

**Dictation does not need a model service.** Dictation apps that contain X-ASR already exist. A service is worth building only if he wants this model under the same gateway as the others.

**Suggested order**

1. Try what is installed. superwhisper 3.7.0 already has a local Cohere model on this Mac, and its release notes describe live dictation with it. This costs only a settings change, if his licence includes it.
2. If that is not good enough, try X-ASR through Vibe XASR, an app that contains it.
3. Put X-ASR behind the gateway only if he likes the model and wants it managed there.

**What would change the choice**

| If this turns out to be true | Then |
|---|---|
| superwhisper's live mode is good enough on his speech | Add nothing |
| X-ASR makes too many errors on his voice or his technical terms | Use the fallback |
| He dictates only in English | Search again; this search favoured Chinese |
| Dictation must also understand Taiwanese (Hokkien) | None of the small models here is suitable |

## Two kinds of "live" text

- **True streaming:** the model processes each new piece of audio once and carries its state forward.
- **Repeated decoding:** a model re-reads a growing or sliding stretch of audio again and again. It can look live, but it costs more computing and often shows words later.

## Serious candidates

### Fit

| Model | Kind | Delay | Size and memory | Chinese script | Punctuation | Licence |
|---|---|---|---|---|---|---|
| **X-ASR zh-en**, 480 ms, 8-bit | [True streaming](https://huggingface.co/GilgameshWind/X-ASR-zh-en) | 480 ms pieces; versions from 160 to 1920 ms. Delay from speech to screen: not reported | [169 MB on disk](https://huggingface.co/Luigi/x-asr-zh-tw-en-streaming-native-demo/tree/main). Memory [324 MB on Linux](https://www.sumshare.cn/docs/code/sherpa-onnx/%E6%A8%A1%E5%9E%8B%E9%80%89%E5%9E%8B/) or [549 MB peak in another runtime, on an M1](https://huggingface.co/OpenASR/xasr-zh-en) | Simplified; [Traditional in the repackaged copy](https://huggingface.co/Luigi/x-asr-zh-tw-en-streaming-native-demo) | Yes | [Apache 2.0](https://huggingface.co/GilgameshWind/X-ASR-zh-en) |
| **Qwen3-ASR-0.6B-zh-TW**, 8-bit | [Repeated decoding](https://github.com/moona3k/mlx-qwen3-asr#streaming) of up to 30 s | 2 s steps by default | [0.84 GB on disk](https://huggingface.co/Maxkuo/Qwen3-ASR-0.6B-zh-TW-mlx-q8). Memory not reported; [about 1.2 GB for the unquantized base model](https://github.com/moona3k/mlx-qwen3-asr) | Traditional, [sometimes Simplified](https://huggingface.co/Maxkuo/Qwen3-ASR-0.6B-zh-TW-mlx-q8) | Not reported on its card | [CC BY-SA 4.0](https://huggingface.co/Maxkuo/Qwen3-ASR-0.6B-zh-TW-mlx-q8) |
| **Cohere Transcribe 2 Nano in superwhisper** | [Not a streaming model](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano), so *inference:* repeated decoding | Not reported | 257 MB on this Mac. Memory not reported | Not reported | Not reported | App: paid Pro feature. [Model: Apache 2.0](https://huggingface.co/mlx-community/cohere-transcribe-2.0-nano-8bit) |
| **VoxNexus-ASR-zh-28M** | [True streaming](https://arxiv.org/html/2612.14803) | 960 ms pieces | [28 MB on disk](https://arxiv.org/html/2612.14803). Mac memory not reported | Not reported | Not reported | [Free for non-commercial use, after a sign-up form](https://huggingface.co/voxnexusai/VoxNexus-ASR-zh-28M-v1) |
| **Nemotron 3.5 ASR Streaming 0.6B** | [True streaming](https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b) | 80 ms to 1.12 s pieces. [First words after 1.9 s (median)](https://github.com/Blaizzy/mlx-audio/blob/main/docs/guides/nemotron-live-input.md) in a small MLX test | [0.76 GB on disk](https://huggingface.co/mlx-community/nemotron-3.5-asr-streaming-0.6b-8bit/tree/main), 8-bit. Memory not reported | [Simplified](https://huggingface.co/Luigi/nemotron-3.5-asr-streaming-0.6b-zhtw), according to a Taiwan fine-tune of it | Yes | [OpenMDW 1.1](https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b) |
| **Confucius4-R2T2-0.6B** | [Re-reads earlier audio](https://arxiv.org/html/2611.06043v1), but never changes text it has shown | 80 ms to 2 s pieces | [0.68 GB on disk](https://huggingface.co/Nairod785/Confucius4-R2T2-0.6B-GGUF/tree/main), a community conversion. Memory not reported | Not reported | Not reported | [NetEase's own licence](https://github.com/netease-youdao/Confucius4-R2T2/blob/master/MODEL_LICENSE) |

### Accuracy

Error rates in percent; lower is better. Compare numbers only within one row, because each row uses its own recordings and scoring.

| Test and who ran it | X-ASR | Others |
|---|---|---|
| Taiwan Mandarin, read aloud, 500 clips ([repackager of X-ASR](https://huggingface.co/Luigi/x-asr-zh-tw-en-streaming-native-demo)) | 6.75 | None tested |
| Taiwan speech mixing Chinese and English, 40 clips, Chinese characters only ([same person](https://github.com/vieenrose/jetson-stt)) | 8.2 | None in this row |
| Taiwan Mandarin, read aloud, 120 clips ([author of the Nemotron fine-tune](https://huggingface.co/Luigi/nemotron-3.5-asr-streaming-0.6b-zhtw)) | 6.66 | Nemotron 38.43; its Taiwan fine-tune 9.81 |
| Chinese, average of five sets at 160 ms ([authors of R2T2](https://huggingface.co/netease-youdao/Confucius4-R2T2-0.6B); averages are ours) | 8.8 | R2T2-0.6B 7.6; Nemotron 20.6 |
| English, average of eight sets at 160 ms (same source; averages are ours) | 9.1 | R2T2-0.6B 6.6; Nemotron 10.2 |
| Mixed Chinese and English at 960 ms ([authors of VoxNexus](https://arxiv.org/html/2612.14803)) | 10.97 | VoxNexus 9.75 |
| Taiwan Mandarin, read aloud, 400 clips, on an M5 Mac ([author of the fine-tune](https://huggingface.co/Maxkuo/Qwen3-ASR-0.6B-zh-TW-mlx-q8)) | Not tested | Qwen3-ASR-0.6B-zh-TW 4.98 |
| Taiwanese lectures with mixed speech, same Mac (same source) | Not tested | Qwen3-ASR-0.6B-zh-TW 7.48; untuned model 13.96 |

The Qwen figures are for complete recordings. Its error rate in live use is not reported; for the untuned model, the runtime's author reports [11.3% live against 9.5% offline](https://github.com/moona3k/mlx-qwen3-asr#streaming) over many languages.

**No source tested X-ASR and the Qwen fine-tune on the same recordings.** The fallback looks more accurate for Taiwan speech, but only a test on his voice can show by how much.

### Does the runtime really stream it on a Mac?

| Model | Evidence |
|---|---|
| X-ASR | Yes. The [sherpa-onnx guide](https://k2-fsa.github.io/sherpa/onnx/x-asr/python-api.html) feeds it 0.2-second pieces, prints growing text, and handled 10 s of audio in 0.3 s on an M4 MacBook Pro |
| Qwen3-ASR | Repeated decoding only. [mlx-qwen3-asr](https://github.com/moona3k/mlx-qwen3-asr#streaming) documents a live mode and a microphone command |
| Nemotron 3.5 | Yes. [mlx-audio](https://github.com/Blaizzy/mlx-audio/blob/main/docs/guides/nemotron-live-input.md) documents live sessions |
| VoxNexus | Yes on paper. Its [report](https://arxiv.org/html/2612.14803) gives sherpa-onnx streaming code; it measured phones, not Macs |
| R2T2-0.6B | Not confirmed. [CrispASR](https://github.com/CrispStrobe/CrispASR/blob/main/docs/server.md) documents live sessions for the 1.7B version |

### Why the others are not first

- **VoxNexus** is very small and does well on mixed speech, but its Chinese model is separate from its English one, and nothing is reported for Taiwan Mandarin.
- **Nemotron** has the best MLX support but is weak in Chinese. The Taiwan fine-tune helps, but its author says X-ASR is still better, and we found no MLX version of it.
- **R2T2-0.6B** is promising but was released on 14 December, and we found no confirmed Mac runtime for live use.

### Known weaknesses of X-ASR

- **Repeated characters can be dropped.** A user reports `95559` heard as `9559`; the issue is [still open](https://github.com/Gilgamesh-J/X-ASR/issues/14).
- **Technical terms.** One tester's `vitest` became [`VIRUS`](https://www.sumshare.cn/docs/code/sherpa-onnx/%E6%A8%A1%E5%9E%8B%E9%80%89%E5%9E%8B/). Custom word lists exist, but users report [unreliable results](https://github.com/Gilgamesh-J/X-ASR/issues/12).
- **Numbers** come out as [Chinese characters, not digits](https://github.com/Gilgamesh-J/X-ASR/issues/8), unless the app converts them.
- **The last word can be lost** if recording stops abruptly. The [sherpa-onnx example](https://k2-fsa.github.io/sherpa/onnx/x-asr/python-api.html) loses the final character of its test sentence. The repackaged copy's card advises adding about [2 seconds of silence](https://huggingface.co/Luigi/x-asr-zh-tw-en-streaming-native-demo) at the end.

## From microphone to text field

```text
hotkey -> app records the microphone -> speech model -> live text -> text field
          (needs microphone and Accessibility permission)
```

The app does most of this work. It listens for the hotkey, shows the live text, and pastes or types the result into the active field. A speech model or a gateway cannot do that alone.

### superwhisper, already installed

- **We found no documented way to connect our own streaming model.** Its company-plan documentation says custom models apply to [language models only, not voice models](https://superwhisper.com/docs/enterprise/configuration). An older [release note](https://superwhisper.com/changelog) mentions custom cloud transcription models, but nothing describes a local or live speech server.
- **It can show live text with its own local models.** The documentation lists [Parakeet](https://superwhisper.com/docs/common-issues/realtime) as the local choice, and its [voice model page](https://superwhisper.com/docs/models/voice) does not list Chinese for it.
- **Its sources disagree about Cohere.** The documentation says Cohere Transcribe has [no live mode](https://superwhisper.com/docs/models/voice). The newer [release notes for 3.6.0](https://superwhisper.com/changelog), 7 December, describe "Realtime dictation with Cohere" and better live text for Chinese. Version 3.7.0 is installed here, with Cohere Transcribe 2 Nano (4-bit) in its model folder.
- **Live text appears in superwhisper's window.** The result is [pasted at the cursor when dictation ends](https://superwhisper.com/docs/llms-full.txt).
- **Cost:** live mode and Cohere need a [Pro licence](https://superwhisper.com/docs/billing/plans). We did not check which licence he has.
- **Chinese mixed with English is one of its better pairs.** Cohere's card warns that Nano makes [more than twice as many errors](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano) as the larger model on mixed-language speech, 14.91% against 7.05%, but that is an average over eight language pairs. For Chinese with English, Cohere reports [4.09%](https://arxiv.org/html/2612.19230). This also matters for file transcription, which uses the same model.

### Other apps

| App | Speech model | Text in the field | Model service needed? | Concern |
|---|---|---|---|---|
| [Vibe XASR](https://github.com/Gilgamesh-J/X-ASR) | X-ASR, included | Types live, or inserts at the end | **No** | Last release [5 June 2026](https://github.com/Gilgamesh-J/X-ASR/releases). Memory not reported |
| [Floe](https://github.com/WangHong-yang/Floe) | X-ASR 160 ms, included | Inserts at the end; live is optional | **No** | Preview, not notarized by Apple. No Traditional option found |
| [QingYu](https://github.com/cloveric/tarovoice) | X-ASR from a [separate local service](https://github.com/cloveric/tarovoice/blob/main/docs/LOCAL_ASR.md) | Live preview near the cursor, inserts at the end | Yes | Repository created 17 December 2026 |
| [localvoxtral](https://github.com/T0mSIlver/localvoxtral) | Its own, or [any OpenAI Realtime-compatible server](https://t0msilver.github.io/localvoxtral/docs/under-the-hood/) | Types live, or inserts at the end | Only for our own model | Its default model uses 3.5 GB |

Vibe XASR has a [switch for Traditional output](https://github.com/Gilgamesh-J/X-ASR/blob/main/projects/Vibe_XASR/macos_build/native/app/Sources/VibeIME/Paste.swift). It converts character shapes, not vocabulary, so 软件 becomes 軟件 rather than 軟體.

These are small projects that would receive microphone and Accessibility access. That is a trust decision for the owner.

macOS also has its own on-device recogniser, which gives [quick provisional results](https://developer.apple.com/videos/play/wwdc2025/277/) and [supports Taiwan Chinese](https://noteymeet.com/guides/transcription-languages-mac). It is not an open model, and it is set to one language at a time, so mixed speech is a risk.

## Fit with the gateway

[llama-swap](https://llama-swap.ai/docs/guides/api-integration/v1-realtime) offers two routes. Its realtime route, `/v1/realtime`, finds the model name, starts that model, and then passes messages through unchanged. The app and the model server must therefore already speak the same protocol. Its [pass-through route](https://github.com/mostlygeek/llama-swap#readme), `/upstream/<model>/`, forwards any other path to a server.

| Model server | Route | Notes |
|---|---|---|
| **X-ASR with QingYu's service script** | Pass-through | Uses [ordinary web requests](https://github.com/cloveric/tarovoice/blob/main/docs/LOCAL_ASR.md) and has a health check. *Inference from its code:* the app accepts a local address with a path, so it could point at the gateway. Best match with an existing app |
| X-ASR with the [sherpa-onnx server](https://k2-fsa.github.io/sherpa/onnx/python/streaming-websocket-server.html) | Pass-through | Has its own WebSocket messages, not OpenAI's. None of the apps above documents support for them |
| X-ASR with [CrispASR](https://huggingface.co/cstr/x-asr-zh-en-GGUF) | Realtime | Sends OpenAI-style messages, but on a separate port with no health check there. *Inference from the code of both:* localvoxtral marks progress during speech, and CrispASR would treat each mark as the end of the turn. Not ready to combine |
| Qwen3-ASR with [WhisperLiveKit](https://github.com/QuentinFuxa/WhisperLiveKit/blob/main/docs/API.md) | Realtime | Documents the message style that localvoxtral uses. *Inference:* add `?model=` to the address. The Taiwan fine-tune is untested here |
| Nemotron with [mlx-audio](https://github.com/Blaizzy/mlx-audio/blob/main/docs/guides/nemotron-live-input.md) | Realtime | The same server software as file transcription |

An open realtime session [counts as a request in progress](https://llama-swap.ai/docs/guides/api-integration/v1-realtime), so the gateway will not stop the model during dictation.

### Memory beside file transcription

The file model peaks at [0.7 GB](https://huggingface.co/mlx-community/cohere-transcribe-2.0-nano-8bit) on its model card. That figure is not from this Mac, and long recordings may need more.

| Dictation model | Estimated total | Fits in 2 GB? |
|---|---|---|
| X-ASR, 8-bit | 1.0 to 1.3 GB | Yes, with room to spare |
| Nemotron, 8-bit | At least 1.5 GB | Probably, but tight |
| Qwen3-ASR-0.6B-zh-TW, 8-bit | At least 1.5 GB | Uncertain |

*Inference:* the totals add published figures. For Nemotron and Qwen we had only file sizes, so real use will be higher. X-ASR runs on the processor, so it should also compete less with file transcription, which uses the graphics chip.

A dictation app that contains its own model runs outside the gateway. The gateway cannot stop it or count its memory.

## Known only from the makers

- X-ASR's training on about one million hours of speech, and its main accuracy tables. Other teams tested it too, but they were presenting competing models.
- The Traditional copy's accuracy. One person made and tested it. The method is simple and [documented](https://github.com/vieenrose/jetson-stt).
- The Qwen fine-tune's results on Taiwan and mixed speech.
- superwhisper's live mode with Cohere, which has no published delay, method or Chinese accuracy.
- What Vibe XASR, Floe, QingYu and localvoxtral say they do. We read documentation and some code, and ran none of them.

## What to measure on this Mac

Use the same 30 or so sentences for every option: Taiwan Mandarin, English, mixed sentences, his usual technical terms, and numbers with repeated digits.

1. **Errors**, counted separately for Mandarin, English and mixed speech.
2. **Delay** from speaking to the first word, and from stopping to the final text.
3. **Lost endings** when he stops right after the last word.
4. **Memory** at rest, while dictating, and while a file is transcribed at the same time.
5. **Start-up time**, to decide whether the model can stop when idle or must stay loaded.
6. **Insertion** in the apps he uses most, including a terminal.
7. **Gateway only:** whether live text arrives promptly through the pass-through route.

## Decisions for the owner

1. Answered: he dictates mostly in English, and any Chinese is written in Traditional characters.
2. Is a separate dictation app acceptable, or must the model run under the gateway?
3. If it is a separate app, does its memory count towards the 2 GB limit?
4. Is he willing to give a small open-source app microphone and Accessibility access?

## Rejected

| Model | Reason |
|---|---|
| [Voxtral Mini 4B Realtime](https://t0msilver.github.io/localvoxtral/docs/under-the-hood/) | True streaming, but uses 3.5 GB |
| [X2Streaming-ASR-4B](https://huggingface.co/x-square-robot/X2Streaming-ASR-4B-1009) | Built on Voxtral 4B; too large |
| [Audio8-ASR-Infinite](https://huggingface.co/appautomaton/audio8-asr-infinite-int8-mlx) | 4.4 GB in 8-bit |
| [Confucius4-R2T2, 1.7B](https://huggingface.co/mlx-community/Confucius4-R2T2-8bit/tree/main) | 2.5 GB in 8-bit |
| [VibeVoice-ASR-Streaming-1.5B](https://huggingface.co/microsoft/VibeVoice-ASR-Streaming-1.5B/tree/main) | 5.6 GB of weights |
| [BlackBear-ASR](https://github.com/OpenFormosa/blackbear-asr/blob/main/docs/tutorials/06-apple-silicon.md) | Made for Taiwan Mandarin and Taiwanese, but needs about 4 GB on a Mac and is poor at full English sentences |
| [BlackBear-Flash-ASR](https://openformosa.com/models/blackbear-flash-asr/) | Only 52 MB, but 17.3% errors on Taiwan Mandarin, no punctuation, and only experimental English |
| [Moonshine streaming, Chinese](https://arxiv.org/html/2612.14803) | 32.9% errors in the VoxNexus comparison |
| [Nemotron Unified](https://github.com/Blaizzy/mlx-audio/blob/main/docs/models/stt/nemotron-asr.md) | European languages only |
| [Noa](https://huggingface.co/blog/aizip/noa-asr-frontier-level-streaming-speech-recognitio) | Good published results, but we found no downloadable weights |
| [Smaller X-ASR-style Taiwan fine-tune, 75.5M](https://huggingface.co/Luigi/x-asr-zh-tw-en-streaming-ft75m) | More errors than X-ASR (8.2%) and a research-only licence |
