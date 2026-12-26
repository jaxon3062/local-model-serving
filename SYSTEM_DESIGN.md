# System Design

## 1. One llama-swap gateway with a declared memory budget

- **Date:** 2026-12-25
- **Status:** Accepted

### Decision
One llama-swap process on `127.0.0.1:9292` takes every request. `models.yaml` is the only list of services. The `capacity` router lets any combination of services run together while their declared `memory_mb` adds up to 2048 or less. A service stops after 300 idle seconds. A macOS LaunchAgent keeps the gateway, and only the gateway, running.

### Purpose
One address and one interface for all local model services, several models at once, and at most 2 GB used by them together.

### Trade-offs
- **Gains:** no gateway code of our own; start on request, idle stop, a web page and the memory budget come ready-made.
- **Costs:** the budget trusts declared figures and never measures memory. Each figure must therefore come from a measurement on this Mac.

### Rationale
Chosen by the owner when he approved `PLAN.md`. Containers were rejected because they cannot use the Mac's GPU. A watchdog on real memory use was rejected as unnecessary.

## 2. Client defaults live in one launcher around the mlx-audio server

- **Date:** 2026-12-25
- **Status:** Accepted

### Decision
The ASR service runs `services/asr/server.py`. It starts the unmodified, version-pinned mlx-audio server and changes only the defaults of `POST /v1/audio/transcriptions`: `response_format` becomes `json`, and `language` becomes `auto`. A value sent by the client still wins. The launcher also fixes the model, whatever name the client sends.

### Purpose
Orca's dictation sends neither field unless a language is chosen, and expects one JSON object. mlx-audio alone would answer in NDJSON and assume English.

### Trade-offs
- **Gains:** every client gets the same behaviour, and no other service is affected.
- **Costs:** the launcher depends on the name and parameters of one mlx-audio function. An upgrade that renames them stops the service at startup instead of changing its behaviour silently.

### Rationale
Settled during implementation, within the task the owner approved. Alternatives:

- **llama-swap request filters:** rejected, because in v286 `setParams` applies to JSON bodies only. For a multipart upload it rewrites nothing but `model`.
- **A separate proxy between gateway and service:** rejected, because it adds a process and copies every upload.
- **A patched copy of mlx-audio:** rejected, because it must be maintained at every upgrade.

## 3. Orca's dictation and a `transcribe` command are the first clients

- **Date:** 2026-12-25
- **Status:** Accepted

### Decision
Orca's dictation uses the gateway through its "OpenAI-compatible" speech entry, with the base URL `http://127.0.0.1:9292/upstream/asr/v1`. Agents and the terminal use a `transcribe` command with a short skill, which calls `http://127.0.0.1:9292/v1`. Both reach the same service.

### Purpose
The owner wants dictation in Orca served by his own model first, and agents need file transcription.

### Trade-offs
- **Gains:** no dictation app of our own, and one service for both uses.
- **Costs:** text appears only after the recording stops, and the first request after an idle period also waits for the model to start. Saving the entry in Orca starts the model too.

### Rationale
Chosen by the owner. He rejected superwhisper as the dictation client, and MCP for agent access.

The base URL was settled by testing. When an entry is saved, Orca sends an empty form and refuses to save if the answer is 404. On `/v1` llama-swap itself answers 404, because the form names no model. On `/upstream/asr/v1` the URL names the service, so the service answers 422 and Orca saves.

## 4. Closed to other devices and to web pages

- **Date:** 2026-12-25
- **Status:** Accepted

### Decision
The gateway and every service listen on `127.0.0.1` only, with no API key. The gateway and the ASR service grant browser access (CORS) only to the gateway's own page. The gateway does not keep copies of responses (`captureBuffer: 0`).

### Purpose
The owner requires access from this Mac only. Transcripts are private speech.

### Trade-offs
- **Gains:** nothing on the network can connect, a web page open in a browser cannot read logs or transcripts, and dictated text is not kept by the gateway.
- **Costs:** any program running on this Mac can use the service, and the web page cannot show past transcripts.

### Rationale
Access from this Mac only was chosen by the owner. The browser rule and the capture setting are the agent's assessment: llama-swap allows every web origin and keeps recent responses in memory by default. An API key was not added because every local program that needs the service would have to hold it.

## 5. The ASR service bounds its own memory; the command splits long recordings

- **Date:** 2026-12-25
- **Status:** Accepted

### Decision
The launcher from #2 caps MLX's buffer cache at 64 MB, decodes audio straight to 16 kHz mono 16-bit, aligns word timestamps in batches of at most 64 MB, and refuses audio longer than 11 minutes with HTTP 413. `transcribe` cuts longer recordings at quiet points into parts of at most 5 minutes and joins the results.

### Purpose
The gateway trusts the declared memory figure, so the service must stay under it for every client. Unmodified, mlx-audio peaked at 3.1 GB for 10 minutes of audio on this Mac and kept growing. With the caps, one 60-minute request still peaked at 2.1 GB, over the 2 GB total.

### Trade-offs
- **Gains:** one request peaks at about 1.2 GB, however long the client's audio is. Orca's limit of 10 minutes fits in one request.
- **Costs:** the caps make a 10-minute recording about 1 second slower. The service handles one request at a time, so a dictation waits for the part being transcribed, about 6 seconds for each program transcribing a long file. A client other than `transcribe` must split long recordings itself. The caps rely on mlx-audio internals and must be checked at every upgrade.

### Rationale
`PLAN.md` already chose splitting in the command if 60 minutes did not fit. The limit in the service is the agent's addition: without it, any other client could exceed the declared figure. Declaring the full 2 GB was rejected, because no second model could then run beside ASR.

## 6. Chinese is written in Traditional characters by the service, without changing words

- **Date:** 2026-12-25
- **Status:** Accepted

### Decision
The launcher from #2 converts the model's Chinese to Traditional characters as used in Taiwan, for every client and every output form. It uses OpenCC's `s2tw` profile, which changes characters and not vocabulary, and then writes 台 instead of 臺. Word times keep their words, because the conversion never changes the length of a text.

Text counts as Chinese when more than four fifths of its Chinese, Japanese and Korean characters are Simplified Chinese ones (GB 2312). Kana, Hangul, and characters that only Japanese or Traditional Chinese uses count against it. A request with the language `ja` is never converted. The language `zh-Hans` asks for Simplified.

### Purpose
The model writes Simplified. The owner wants Traditional as the default for all Chinese in this project.

### Trade-offs
- **Gains:** one place serves dictation, the command and later clients. English text is only scanned for Chinese characters, and OpenCC loads when the first Chinese text arrives.
- **Costs:** a character with several Traditional forms is sometimes wrong. On 17,688 Taiwanese sentences turned into Simplified and back, 0.38% of the characters differed from the original, some of them equally valid spellings. A short Japanese phrase made only of characters that Simplified Chinese also has, such as 大学, looks like Chinese and is converted unless the client sends `ja`.
- **Known limit:** converting twice can spoil a few words, for example 干擾 into 幹擾. This happens if Orca's own conversion is also on, which it is only when its Language is Traditional Chinese, or when Language is Auto-detect and Orca's interface is in Traditional Chinese. It is rare: none of 200 real transcripts was affected, apart from 台 becoming 臺.

### Rationale
The default was chosen by the owner. The method is the agent's choice, within the task he gave:

- **Conversion in each client:** rejected, because every new client would have to repeat it.
- **`s2twp`, which also changes vocabulary to Taiwan usage:** rejected, because a transcript should keep the words that were spoken. It also differed more on the same sentences (0.56%).
- **`s2tw` alone:** it writes 臺灣 and 後臺. In the same sentences, Taiwanese writers used 台 twice as often as 臺.
