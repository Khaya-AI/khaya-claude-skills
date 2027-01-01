# Changelog

## 2.1.0 - 2027-01-01

### Added

- `khaya-tts`: the older default model is named `multi` (as in docs.khaya.ai), not "standard".
- `khaya-tts`: `synthesize.py --tone-marks` sends `"tone_marks": true`, so volta-tts reads tone marks in the text (á = high, à = low). Without it, tone marks are ignored. New "Tone marks" section in the skill.

## 2.0.0 - 2026-12-23

Rewritten for the new Khaya AI API and the models released on 2026-12-21.

### Breaking changes

- New base URL `https://api.khaya.ai` (was `https://translation-api.ghananlp.org`). Override with `KHAYA_BASE_URL`; the per-API `KHAYA_MT_BASE_URL`, `KHAYA_TTS_BASE_URL` and `KHAYA_ASR_BASE_URL` variables are removed.
- New auth header `Authorization: Bearer <KHAYA_API_KEY>` (was `Ocp-Apim-Subscription-Key`). Keys from translation.ghananlp.org do not work; create a key at https://app.khaya.ai/api-keys.
- New routes: `/translate/v1/translate`, `/tts/v1/synthesize`, `/asr/v1/transcribe`, plus `/languages`, `/models` and `/tts/v1/speakers` per service.
- Translation requests use `{"text", "source_language", "target_language", "model"}` and return an object with `text` and `warnings` (the script still parses the old plain-string response).
- `synthesize.py --speaker` no longer restricts choices to three voices; voices now depend on model and language.

### Added

- Model selection with `--model` on every script. Defaults: `pra-mt` for translation, `volta-tts` for TTS, API choice for ASR (currently `birim-asr`). `--model standard` sends no model field.
- `pra-mt` any-to-any translation between ~42 languages, including African-to-African directly (e.g. Twi to Ewe) and Spanish, Portuguese, Chinese, Russian, Arabic, French and German.
- Translation custom terms: `--phrase`, `--glossary`, `--keep` and `--terms-file`, with a warning when required terms are missing from the output.
- ASR key terms: `--key-term` (repeatable) and `--key-terms-file` (max 100 terms, 64 characters each).
- ASR `--subtitles out.srt|out.vtt` built from word timings, M4A input, a 25 MB pre-upload size check with ffmpeg split instructions, and `--content-type`.
- `volta-tts` voices, including `female_high` for Twi; `list_voices.py --language`/`--all` and `synthesize.py --list-speakers` query `/tts/v1/speakers`. Output format follows the `--output` extension.
- `--models` on the list scripts (`/<service>/v1/models`).
- Language lists work without an API key, with a bundled snapshot as fallback.
- New error handling for all error body shapes: 401 (create a key), 402 (out of credits, no retry), 403 `SUBSCRIPTION_PAYMENT_REQUIRED` (billing link, no retry), 413, 415, 422, proxy 403s; 429 and 5xx retried with backoff honouring `Retry-After`; request ID printed on errors.
- Translation limit raised to 50,000 characters per request; long text is chunked at 5,000 characters (`--chunk-size`) on paragraph and sentence boundaries, keeping line breaks.
- Updated language snapshots: translation 42 (pra-mt), TTS 35 (volta-tts), ASR 38 (adds Fula, Lingala, Luganda, Kposo).

## 1.0.0 - 2026-07-21

- Initial release: khaya-asr (ASR v3), khaya-tts (TTS v2), khaya-translate (Translation v2).
