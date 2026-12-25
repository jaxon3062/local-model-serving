// Sends what Orca 1.4.323 sends (src/main/speech/openai-transcription-client.ts and
// openai-api-key-verification.ts) and accepts only what it accepts.
//   node tests/orca.mjs BASE_URL MODEL WAV [LANGUAGE]   one dictation
//   node tests/orca.mjs BASE_URL                        the check made when the entry is saved
import { readFile } from 'node:fs/promises'

const [baseUrl, model, wavPath, language] = process.argv.slice(2)
const url = `${baseUrl.replace(/\/+$/, '')}/audio/transcriptions`
const post = (form, timeoutMs) =>
  fetch(url, { method: 'POST', headers: {}, body: form, signal: AbortSignal.timeout(timeoutMs) })

if (!model) {
  const response = await post(new FormData(), 10_000)
  const saved = ![401, 404, 405].includes(response.status)
  console.log(`save check: HTTP ${response.status}, ${saved ? 'accepted' : 'REFUSED'} by Orca's rules`)
  console.log(await response.text())
  process.exit(saved ? 0 : 1)
}

// Orca writes a bare 44-byte header, so rebuild one around the samples of any 16 kHz mono file.
const source = await readFile(wavPath)
const samples = source.subarray(source.indexOf('data') + 8)
const header = Buffer.alloc(44)
header.write('RIFF', 0)
header.writeUInt32LE(36 + samples.length, 4)
header.write('WAVEfmt ', 8)
header.writeUInt32LE(16, 16)
header.writeUInt16LE(1, 20)
header.writeUInt16LE(1, 22)
header.writeUInt32LE(16_000, 24)
header.writeUInt32LE(32_000, 28)
header.writeUInt16LE(2, 32)
header.writeUInt16LE(16, 34)
header.write('data', 36)
header.writeUInt32LE(samples.length, 40)

const form = new FormData()
form.append('model', model)
if (language) form.append('language', language)
form.append('file', new Blob([header, samples], { type: 'audio/wav' }), 'dictation.wav')

const timeoutMs = 30_000 + Math.ceil((44 + samples.length) / 125)
const started = performance.now()
const response = await post(form, timeoutMs)
const data = await response.json().catch(() => ({}))
const seconds = ((performance.now() - started) / 1000).toFixed(2)
if (!response.ok || typeof data.text !== 'string') {
  console.error(`REFUSED by Orca's rules: HTTP ${response.status}`, data)
  process.exit(1)
}
console.log(`${seconds} s of ${timeoutMs / 1000} s allowed: ${data.text.trim().slice(0, 200)}`)
