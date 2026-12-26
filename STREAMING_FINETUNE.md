# Can we fine-tune Cohere Transcribe 2 Nano into a streaming model?

**Status: research only, 25 December 2026.** Nothing was trained, downloaded or run. Linked figures are other people's reported results. *Calculation* marks our own arithmetic, and *inference* marks our reasoning.

**Assumption, since corrected:** this study assumed that you dictate in Taiwan Mandarin, English, and both in one sentence. You have now said it is mostly English, which makes fine-tuning for Chinese even less useful. The findings below are unchanged.

## The answer

**It is feasible, but we recommend not doing it now.** For dictation, most of the benefit is available without training.

| Question | Answer |
|---|---|
| Can it be done? | Yes. Others have converted comparable offline models, including one built almost like Nano |
| Best training route | Keep the encoder frozen. Train only the decoder to write what is certain and then wait |
| Cost | About 35 hours on the free T4 for one full run, or 65 with two repeats: 8 to 15 days of your quota |
| Accuracy of live text | Plan for 0.5 to 1.5 points more errors than offline Nano. *Inference*, low to moderate confidence |
| Delay | Perhaps 0.5 to 1 second per word, against 1.7 to 2.2 seconds without training. *Inference*, low confidence |
| Accuracy of the final text | Same as offline Nano, with or without training, if the app transcribes the whole recording once more when you stop |
| True streaming, where audio is processed only once | Also possible, but it needs thousands of hours of audio and about $270 to $510 of rented GPU time, and it would probably lose more accuracy |

**What to do instead:** use Nano with repeated decoding, extended to Chinese. This is partly built already: [WhisperLiveKit](https://github.com/QuentinFuxa/WhisperLiveKit/blob/main/docs/backends.md#cohere-transcribe-2) and [Yuwp](https://github.com/duh17/yuwp#cohere-transcribe-2-live) both run Nano live and accept Chinese. Our earlier search missed this. If its live text is poor in Chinese, use [X-ASR for live text and Nano for the final text](#5-is-it-worth-doing), also without training.

**First step:** a test on your Mac, with no training, that could end the idea in an afternoon. See [the plan](#a-staged-plan).

## 1. What stops Nano from streaming

Nano has a 24-layer FastConformer encoder and a 4-layer decoder ([configuration](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano/blob/main/config.json)). Cohere says the models [do not support streaming](https://arxiv.org/html/2612.19230).

| Part | What it does | Blocks streaming? |
|---|---|---|
| Encoder attention | Every frame [sees the whole clip](https://github.com/huggingface/transformers/blob/v5.27.1/src/transformers/models/cohere_asr_v2/modeling_cohere_asr_v2.py#L605) | **Yes, the main obstacle.** New audio changes every earlier frame, so nothing can be kept |
| Encoder convolutions | Kernel 9, [padded equally on both sides](https://github.com/huggingface/transformers/blob/v5.27.1/src/transformers/models/cohere_asr_v2/modeling_cohere_asr_v2.py#L343), so each layer sees 4 future frames | **Yes.** *Calculation:* 24 layers × 4 frames × 80 ms = 7.7 s of possible look-ahead, even if attention were limited |
| Audio normalisation | Uses the [mean and variance of the whole clip](https://github.com/huggingface/transformers/blob/v5.27.1/src/transformers/models/cohere_asr/feature_extraction_cohere_asr.py#L357) | **Yes.** It must become a running estimate |
| Decoder | Writes until the clip ends. It was never taught to wait for more audio | **Yes.** On a cut clip it may guess the unfinished word |
| 8× subsampling | Small two-sided convolutions | Slightly. *Calculation:* about 70 ms of look-ahead |
| BatchNorm | [Uses stored statistics](https://github.com/huggingface/transformers/blob/v5.27.1/src/transformers/models/cohere_asr_v2/modeling_cohere_asr_v2.py#L356) at inference | Not at inference. In training it is the trap that ruined your runs 1 to 6 |
| Rotary positions | Encode relative distance | No |

**Changing only the attention mask is not enough.** NVIDIA's streaming FastConformer also [makes every convolution causal, removes the clip-wide normalisation and replaces BatchNorm](https://arxiv.org/abs/2312.17279).

**The timestamp heads help, but they cannot transcribe.** The CTC head reads the ninth of 24 layers, drops case and punctuation, and was [trained only to align a known transcript](https://arxiv.org/html/2612.19230). It has two good uses:

- **Finding where a word ends**, so old audio can be dropped. ctstream [already does this](https://github.com/pepinu/cohere-transcribe-stream/blob/main/docs/REPORT.md).
- **Making training labels** that say which words were complete at each moment.

The tokenizer also has [special tokens that look unused](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano/blob/main/tokenizer_config.json). *Inference:* one could mean "wait", with no change to the vocabulary.

## 2. Ways to make an offline model stream

```text
                         encoder, for each new piece of audio      decoder
A  Repeat decoding       re-reads the last ~20 s                   unchanged; software keeps what two passes agree on
B  Train the decoder     re-reads the last ~20 s                   learns to write what is certain, then wait
C  Limit the encoder     reads only the new piece, keeps state     retrained to match
```

Two other ideas belong inside route C:

- **A CTC or transducer decoder** streams naturally, but only if the encoder does. On Nano's present encoder it would only make decoding faster.
- **Distillation** is a way to train route C: the streaming copy learns to imitate the offline model. It needs audio but no transcripts.

### Evidence from converted models

Compare numbers only within a row. Each row has its own recordings and scoring. "Offline" is the original model on the whole recording.

| Route | Model | Errors, offline → live | Delay | Data and compute |
|---|---|---|---|---|
| **A** | [Nano with ctstream](https://github.com/pepinu/cohere-transcribe-stream#results), English | LibriSpeech clean 1.61 → 1.77; other 3.27 → 3.75; FLEURS 3.98 → 4.49 | On an M1 with FLEURS: median word final after 1.7 to 2.2 s; last word 0.8 to 1.2 s after speech ends | None |
| **A** | [Canary 1B v2](https://www.isca-archive.org/interspeech_2026/masmolla26_interspeech.pdf), a similar encoder-decoder | Earnings calls 11.79 → 11.75; parliament 6.25 → 6.50 | 2.2 to 2.4 s | None |
| **A** | [Qwen3-ASR-1.7B](https://arxiv.org/html/2611.06043v1), re-reading all audio | Chinese 5.14 → 5.31; English 5.16 → 5.20 (our averages) | 2 s steps | None |
| **B** | [R2T2-1.7B](https://arxiv.org/html/2611.06043v1), from Qwen3-ASR-1.7B | Chinese 5.14 → 6.05; English 5.16 → 5.58 (our averages) | 160 ms steps; words follow [about 0.2 to 0.6 s later](https://github.com/duh17/yuwp#r2t2), as quoted by Yuwp | 1,500 h of private audio. GPU hours not reported |
| **C** | [VISAI OpenSpeech](https://arxiv.org/abs/2611.41102), its decoder | English 7.53 → 9.12; Chinese 8.41 → 9.90 | 320 ms look-ahead | 71,500 h; 215 A100 hours for the encoder stage; decoder stage not reported |
| **C** | Same model, its CTC head | English 9.36 → 10.14; Chinese 8.61 → 9.64 | 1,040 ms look-ahead | Same encoder stage |
| **C** | [Qwen3-ASR-0.6B, causal encoder](https://huggingface.co/qfuxa/qwen3-asr-0.6b-streaming) | Long English talks: 12.6 with route A → 17.6 | 1.9 s pieces; median word 4.1 s | About 2,000 h, English only; about 6 H100 hours for the first phase |
| **C** | [WhisperRT, large-v2](https://arxiv.org/html/2508.12301v2) | LibriSpeech clean 2.70 → 4.98; other 5.20 → 9.57 | 300 ms pieces | 960 h, LoRA. GPU hours not reported |
| **C** | [Chinese and English speech LLM](https://arxiv.org/abs/2609.20121), with distillation | Six sets together 3.99 → 7.80 | 240 ms pieces | Five public corpora; five epochs on 32 GPUs |

### What the evidence says

- **Repeated decoding loses least**, because the encoder still sees recent audio in both directions. Its price is delay and repeated computing.
- **Decoder training works without touching the encoder.** R2T2 is the best result here for a converted model. One caution: Qwen's encoder was [already trained with windows of 1 to 8 s](https://arxiv.org/html/2611.06043v1), and Nano's was not.
- **Limiting the encoder costs more, and data decides how much.** VISAI matters most here. Its encoder [shares Nano's width, kernel size, subsampling, rotary positions and query-key normalisation](https://arxiv.org/abs/2611.41102). Even with 71,500 hours, it lost 0.8 to 1.6 points.
- **A few hundred hours is not enough for route C.** Streaming Whisper Medium made [21.1% errors after 725 hours and 17.3% after 5,800](https://arxiv.org/abs/2506.12154). Someone who tried to convert an offline FastConformer with 25 hours on a free Kaggle GPU [got 100% errors](https://github.com/NVIDIA-NeMo/NeMo/issues/15819), although a new tokenizer added to the difficulty.
- **Languages left out of training collapse.** Qwen's causal encoder was trained only on English. Its Chinese error rate went from [11.4% to 85.7%](https://huggingface.co/qfuxa/qwen3-asr-0.6b-streaming).
- **Skipping training does not work for route C.** Applying a streaming mask to Qwen's encoder untrained gave [65 to 91% errors, against 20%](https://github.com/QuentinFuxa/Qwen3-ASR-causal/blob/main/experiments/qwen3-causal/RUNS.md) for a two-sided window.

## 3. What each route needs for Nano

| | A: repeat decoding | B: train the decoder | C: limit the encoder |
|---|---|---|---|
| Change to the model | None | New decoder weights and a wait token | Attention, convolutions, normalisation, then the decoder |
| Audio needed | Test recordings only | About 500 h to start; R2T2 used 1,500 h | At least 5,000 h, in every language you want to keep |
| GPU | None | 16 GB T4 is enough. Your decoder LoRA already ran there at batch size 32 | A100 class |
| Cost | Nothing | About 35 T4 hours a run | About 130 A100 hours |
| Work on the Mac | Small: commit by character for Chinese | Small: load new weights, stop at the wait token | Large: new cached versions of attention, convolution and normalisation |
| Memory | Same as Nano today: [0.7 GB](https://huggingface.co/mlx-community/cohere-transcribe-2.0-nano-8bit) on its model card | Same | Similar, plus a small cache, *inference* |
| Expected extra errors, live text | English 0.2 to 0.5, measured. Chinese perhaps 0.2 to 1, *inference* | 0.5 to 1.5, *inference* | About 1 to 1.6 with VISAI's 71,500 h; more with less data, *inference* |

### How the costs were calculated

**Route B, on the T4**

- **Training speed.** [Your run E](../ASR-zhtw/results/runE/train.log) took about 1.6 s per step for 2,899 steps, or 1.29 h. It covered 64,918 Taiwan clips and about 27,800 replay clips. At average lengths of [3.36 s](https://huggingface.co/datasets/JacobLinCool/common_voice_25_zh-TW_taiwan_accent) and [about 9.9 s](https://github.com/pepinu/cohere-transcribe-stream/blob/main/docs/REPORT.md), that is 137 h of audio, so about 106 audio hours per GPU hour. We infer the T4 from its fp16 setting.
- **Labels.** [Your T4 evaluation](../ASR-zhtw/results/job_run.log) decoded about 5 h of audio in 734 s, or 25 times real time. For 500 h: 500 ÷ 25 = 20 h.
- **One run.** 20 h of labels + 500 h × 2 passes ÷ 106 = 10 h of training + 5 h assumed for evaluation = **35 h**, or 8 days at 4.5 h a day.
- **With two repeats.** Labels are reused: 20 + 3 × 15 = **65 h**, or 15 days. Paid Colab would cost roughly $7 to $10, since [$9.99 bought about 93 T4 hours](https://fastero.com/blog/colab-compute-units) in July and rates have risen since.

**Route C, on a rented A100**

- **Speed.** VISAI trained 71,500 h in 215 GPU hours, or 333 audio hours per GPU hour. Nano's encoder is larger, [358M](../ASR-zhtw/PLAN.md) against 247M parameters, which gives about 230. Running the offline teacher as well leaves about 172.
- **Pilot.** 1,000 h × 2 passes ÷ 172 = 12 h, or $24 at [$2.09 an hour](https://www.runpod.io/pricing).
- **Main run.** 5,000 h × 2 ÷ 172 = 58 h, or $121. We allow the same again for the decoder stage. Total: **about $270**, or **$510** if both stages are repeated once.
- **On the free T4.** By peak speed ([65](https://www.nvidia.com/en-us/data-center/tesla-t4/) against [312](https://www.nvidia.com/en-us/data-center/a100/) TFLOPS) the main encoder run alone would take about 280 h, or 62 days. Not practical.
- **Storage.** 5,000 h of uncompressed 16 kHz audio is about 576 GB. Your Mac has 25 GB free, so it would have to stay in the cloud.

### Training data

| Data | Speech | Hours | Licence |
|---|---|---|---|
| [Common Voice 25 zh-TW, cleaned](https://huggingface.co/datasets/JacobLinCool/common_voice_25_zh-TW_taiwan_accent) | Taiwan Mandarin, read | 118 | CC0 |
| [FormosaSpeech](https://huggingface.co/datasets/MediaTek-Research/formosaspeech) | Taiwan Mandarin, read | 67, *calculation* | Not stated on its card |
| [NTU machine learning lectures 2021](https://huggingface.co/datasets/ky552/ML2021_ASR_ST) | Taiwan Mandarin mixed with English | About 55, *calculation* from file size | MIT, according to its tag |
| [AISHELL-1](https://huggingface.co/datasets/AISHELL/AISHELL-1) | Mainland Mandarin, read | [151 after cleaning](https://arxiv.org/abs/2611.41102) | Apache 2.0 |
| [LibriSpeech](https://huggingface.co/datasets/openslr/librispeech_asr) | English, read | 960 | CC BY 4.0 |
| [ASCEND](https://huggingface.co/datasets/CAiRE/ASCEND) | Hong Kong Mandarin mixed with English | 11 | CC BY-SA 4.0 |
| [CS-Dialogue](https://huggingface.co/datasets/BAAI/CS-Dialogue) | Mandarin mixed with English, conversation | 104 | CC BY-NC-SA 4.0: non-commercial |
| [Emilia-YODAS](https://github.com/open-mmlab/Amphion/blob/main/preprocessors/Emilia/README.md) | Several languages, from the web | 114,000 | CC BY 4.0. The original Emilia is non-commercial |

**Route B's 500 hours are available under permissive licences.** *Calculation:* 118 + 55 + 151 + 200 of LibriSpeech = 524 h. Most of it is read speech, though, and dictation is spontaneous. Natural mixed speech from Taiwan is the real shortage.

### What your own fine-tuning adds

- **The T4 pipeline, replay data and regression gate can be reused** for route B.
- **Small changes spread.** At full strength, your first adapter raised mainland Mandarin errors [from 8.67 to 9.30](../ASR-zhtw/results/REPORT.md). A decoder that learns to wait could shift other languages in the same way.
- **Train on Simplified output**, as your results showed, and add your script head or OpenCC afterwards.

## 4. Is Nano the right starting point?

It is a good one, but no test shows that it is the best for your speech.

**In its favour.** Its English is strong, and its Mandarin-English result is better than we reported. We first quoted 14.91% errors on mixed speech, but that is an average over eight languages, raised mostly by Arabic, Korean and Japanese. For Chinese with English it is [4.09%](https://arxiv.org/html/2612.19230), better than Qwen3-ASR-0.6B at 5.07%.

**Against it.** X-ASR reports [6.75% errors](https://huggingface.co/Luigi/x-asr-zh-tw-en-streaming-native-demo) on 500 Taiwan Common Voice clips. Stock Nano made [10.95%](../ASR-zhtw/results/REPORT.md) in your test on 5,013. Different clips and scoring mean these cannot be compared, but nothing shows Nano ahead on Taiwan Mandarin.

| Alternative | What it offers | Why it is or is not better |
|---|---|---|
| **[R2T2-0.6B](https://huggingface.co/netease-youdao/Confucius4-R2T2-0.6B)** | Route B, already done by its authors. In their test it beats X-ASR: Chinese 7.55 against 8.83, English 6.57 against 9.06 (our averages) | **Try it before training anything.** But it has 782M parameters, above your 500M limit, [its own licence](https://github.com/netease-youdao/Confucius4-R2T2/blob/master/MODEL_LICENSE), and we found no confirmed live Mac runtime for this size |
| **Improve X-ASR** | True streaming at 160M parameters. A volunteer rebuilt [trainable weights](https://huggingface.co/Luigi/x-asr-zh-en-icefall-trainable) from the released files | **Best base if true streaming is essential.** A demonstration on an X-ASR checkpoint without punctuation used 200 lecture clips and cut mixed-speech errors [from 41% to 12.5%](https://huggingface.co/Luigi/x-asr-zh-en-streaming-ntuml2021-ft-demo), within the same lectures. English is harder to fix: even offline it makes [2.69% errors on LibriSpeech clean, against 3.14% at 480 ms](https://huggingface.co/GilgameshWind/X-ASR-zh-en), so streaming explains only part of its weakness |
| **Nemotron 3.5 Streaming** | Trained for several delays, with good Mac support | **No.** A Taiwan fine-tune took [47.5 h on two RTX 5090s](https://huggingface.co/Luigi/nemotron-3.5-asr-streaming-0.6b-zhtw) and reached 9.81%. X-ASR made 6.66% on the same clips |
| **[VISAI OpenSpeech Streaming](https://huggingface.co/VISAI-AI/visai-openspeech-streaming-flash-preview)** | Already streams Chinese and English at 337M parameters | **No.** Built mainly for Thai, and its English and Chinese are weaker |
| **[Trelis Streaming 1](https://huggingface.co/Trelis/streaming-transcription-1)** | A recent streaming model for 20 languages, Apache 2.0 | **No.** 2.3 billion parameters |

## 5. Is it worth doing?

**Not for dictation, unless the live text itself bothers you.** Dictation has an end. When you stop, the app can transcribe the whole recording once more, and the text you keep has Nano's full offline accuracy. *Calculation:* at the [113 times real time](https://huggingface.co/mlx-community/cohere-transcribe-2.0-nano-8bit) reported on an M4 Pro, 30 s of speech takes about 0.3 s. Your M4 will be slower.

| | A, extended to Chinese | B, decoder training |
|---|---|---|
| Final text | Offline Nano | Offline Nano |
| Live text | Slightly worse than offline | *Inference:* similar or slightly worse |
| Median delay before a word is fixed | 1.7 to 2.2 s, measured in English and Polish | *Inference:* 0.5 to 1 s |
| Text that changes on screen | Some, in the unfinished part | Little or none |
| Cost | A test, perhaps a small code change | 35 to 65 T4 hours, plus data work and a new model to maintain |

**Two models can also share the work.** X-ASR, which truly streams, could show the live text, and Nano could write the final text when you stop. Yuwp [already supports a different model for each role](https://github.com/duh17/yuwp#choosing-a-model), though not with X-ASR. `STREAMING_ASR.md` estimated 1.0 to 1.3 GB for X-ASR and Nano together, within your 2 GB. This gives quick live text and Nano's final accuracy without any training.

**So training would buy about one second and steadier live text, not better final text.** It becomes worth it if another program acts on each word at once, such as live translation or a voice agent. Route C is worth it only for long sessions where energy use matters.

**Chinese repeated decoding is not solved, though.** Yuwp re-reads only the last 2 seconds. On 15 clips of Chinese meeting speech, its [live Nano text had 22.2% errors, against 9.8% for the larger R2T2](https://github.com/duh17/yuwp#cohere-transcribe-2-live). ctstream's 20 s window should do better, and Qwen's Chinese result in section 2 supports that, but nobody has published the test for Nano.

## A staged plan

Each stage starts only if the one before it gives a reason to.

### Stage 1: the cheapest test that could end the idea

**No training; it runs on your Mac.** *Calculation:* about 35 minutes of computing. X-ASR needs 9 minutes for 5 h of test audio, at [0.3 s per 10 s](https://k2-fsa.github.io/sherpa/onnx/x-asr/python-api.html). Test 2 needs about 12,500 short decodes at [0.09 s on an M1](https://github.com/pepinu/cohere-transcribe-stream/blob/main/docs/REPORT.md), or 19 minutes, plus 6 for route A. An agent could write and run it in an hour or two, plus your time to record.

**Test 1: is Nano's best case good enough?** A streaming version will not reliably beat the offline model it came from.

- Record about 30 sentences: Mandarin, English, mixed, technical terms and numbers. Add your Common Voice test set, for which stock Nano's transcripts [are already saved](../ASR-zhtw/results/base.json).
- Compare **offline Nano** with **live X-ASR at 480 ms** on the same clips and scoring. Add R2T2-0.6B if it runs.
- **Stop if** offline Nano is not at least 1 point better than live X-ASR, with a 95% interval above zero. The best published conversion lost 0.4 to 0.9 points, so a smaller lead would disappear. Then use X-ASR for live text, or improve it.

**Test 2: is there anything left for training to win?**

- Run route A on about 200 clips with a 20 s window, committing Chinese by character.
- Cut the same clips every 160 ms and record how early Nano's text stops changing. That is roughly the best delay route B could learn, because it keeps the same encoder.
- **Stop fine-tuning if** route A is within 0.5 points of offline in Chinese and mixed speech, and within 0.5 s of that best delay.
- **Also stop if** the best delay is itself longer than 1.5 s. The encoder would then be the limit, and training the decoder would not help.

The thresholds are our proposals. Change them before the test, not after.

### Later stages

| Stage | What happens | Cost | Continue only if |
|---|---|---|---|
| **2. Use route A, or X-ASR live with Nano at the end** | Dictate with the better one from Stage 1 for a week | None | The delay or changing text still bothers you |
| **3. Small trial of B** | 50 h of audio; train the decoder with the wait token | *Calculation:* about 5 T4 hours | Words are fixed at least 0.5 s sooner than in A, with at most 1 more point of errors, and your regression gate passes |
| **4. Full B** | 500 h, including mixed speech | 35 to 65 T4 hours | It beats A in your own use |
| **5. Route C** | 1,000 h pilot, then 5,000 h | $24, then up to about $510 in total | You need true streaming, and the pilot loses under 3 points in **both** languages |

## Risks

- **The encoder may not cope with cut audio.** Nano learned from whole utterances. Test 2 checks this first.
- **Early mistakes stay.** Once a word is fixed, later words cannot correct it. Chinese has many words that sound alike, so it may suffer more than English.
- **The decoder is small.** Nano's has 85M parameters; R2T2 trained a 1.7-billion-parameter language model. Learning to recognise and to wait may be harder for four layers.
- **Loops and invented text.** Decoders can repeat themselves on unfinished audio. R2T2 used a [second, reinforcement learning stage](https://arxiv.org/html/2611.06043v1) against this. We did not include one in the cost.
- **Public test clips may have been in a model's training data.** Your own recordings are the fairest test.
- **The field moves quickly.** R2T2-0.6B is 11 days old. A better small streaming model may appear before a month of training ends.

## What we do not know

- **No published streaming conversion of Nano was found.** We searched papers, GitHub and the names of the first 200 models that Hugging Face lists as based on it. An unusually named or private one could exist.
- **How well route A works on Taiwan Mandarin and mixed speech.** This is the main uncertainty, and Stage 1 measures it.
- **Speed and memory on your M4.** ctstream measured an M1, and no figure here comes from your Mac. Memory needs care: Yuwp reports a [peak of 1.9 GiB](https://github.com/duh17/yuwp#cohere-transcribe-2-and-nano-vs-r2t2-batch) for Nano on another engine and a larger Mac, against 0.7 GB on the MLX card.
- **Yuwp's quality.** Its results come from its author. The final pass in that test used the larger Cohere model, and its published releases [stop in October](https://github.com/duh17/yuwp/releases), before Nano existed, so you would have to build it yourself.
- **WhisperLiveKit with Nano in Chinese.** The code accepts it, but we found no accuracy test.
- **R2T2's GPU cost and exact delays.** The paper gives no GPU hours and shows delay only in charts.
- **The licence terms of WenetSpeech**, the largest Mandarin corpus other projects used. Access needs an application.

## Decisions for you

1. **What bothers you about live dictation:** the delay, text that changes, or errors in the final text? Only the first two are reasons to train.
2. **Is 500M parameters a firm limit, or is 2 GB of memory the real one?** If it is memory, test R2T2-0.6B first.
3. **Answered: you dictate mostly in English.** ctstream already does that job, so it is the first thing to try for live text.
4. **Shall we run Stage 1?** It needs about 30 recorded sentences and permission to download X-ASR.
5. **Do you want true streaming as a learning project, whatever the practical gain?** That is a fair reason, but it needs a budget of about $270 to $510.
