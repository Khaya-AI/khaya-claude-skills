---
name: khaya-asr
description: Transcribe speech to text in 38+ African languages (Twi, Ewe, Ga, Dagbani, Fante, Hausa, Swahili, Yoruba, Fula, Lingala, Luganda, and more) using the Khaya AI ASR API and its birim-asr model, with key-term hints for names and jargon. Use this skill whenever the user wants to transcribe, caption, subtitle, or convert audio or voice recordings (voice notes, interviews, radio shows) in a Ghanaian or African language into text, asks for speech recognition / speech-to-text / ASR for African languages, mentions Khaya AI or GhanaNLP transcription, or needs word-level timestamps or SRT/VTT subtitles for African-language audio. Requires a Khaya AI API key in the KHAYA_API_KEY environment variable.
---

# Khaya AI Automatic Speech Recognition

Transcribes audio to text in 38 Ghanaian and African languages with the `birim-asr` model (version 2 added Fula, Lingala, Luganda and Kposo, and makes about 20% fewer word errors on Twi). Optional word-level timings and key-term hints. Base URL: `https://api.khaya.ai` (override with `KHAYA_BASE_URL`).

## Requirements

The only credential needed is a Khaya AI API key, read from the `KHAYA_API_KEY` environment variable. If it is not set, ask the user for their key and export it for the session (or pass `--api-key`). Users sign up at https://app.khaya.ai (free Developer plan; one credit wallet across all Khaya APIs) and create a key at https://app.khaya.ai/api-keys

Scripts use only the Python standard library - no packages to install. (Python developers can also use the official SDK: `pip install -U khaya`.)

## Workflow

1. If the language or its code is uncertain, list supported languages (works without a key):

   ```bash
   python scripts/list_languages.py
   python scripts/list_languages.py --models   # models (needs a key)
   ```

2. Transcribe:

   ```bash
   # Plain transcription (prints the text)
   python scripts/transcribe.py recording.mp3 --language twi

   # Names and terms the audio is likely to contain (repeatable, or a file)
   python scripts/transcribe.py show.m4a --language twi --key-term "Kwame Nkrumah" --key-term Asantehene
   python scripts/transcribe.py show.m4a --language twi --key-terms-file terms.txt

   # Word-level timestamps, saved as JSON
   python scripts/transcribe.py recording.wav --language ewe --timestamps word --json --output transcript.json

   # Subtitles built from word timings (.srt or .vtt)
   python scripts/transcribe.py interview.flac --language dag --subtitles interview.srt
   ```

`--model birim-asr` pins the model; by default the API chooses (currently birim-asr).

**Audio.** Accepted: MP3, WAV, FLAC, OGG, M4A (`video/*` also accepted with `--content-type`). Convert other formats first: `ffmpeg -i in.webm -ac 1 -ar 16000 out.wav`. Max 25 MB per request (413 `REQUEST_TOO_LARGE`); the script checks before uploading. Split longer audio, transcribe each part and join the text: `ffmpeg -i long.mp3 -ac 1 -ar 16000 -f segment -segment_time 600 part_%03d.wav`. Billing is estimated from upload size; 16 kHz mono WAV gives an estimate close to the real duration.

**Key terms.** Up to 100 per request, each 1-64 characters (sent as repeated `terms` query parameters). A terms file is one term per line, or a JSON list.

**Timestamps.** Use `--timestamps word`. Known issue: `--timestamps segment` currently returns 0.0 for every segment time, so build subtitles from word timings (`--subtitles` does this). If the API returns `UNSUPPORTED_TIMESTAMPS`, retry without timestamps and tell the user.

## Language codes

ISO 639-3. Snapshot (live list: `scripts/list_languages.py`): `eng` African English, `fra` African French, `atw` Akuapem Twi, `bwu` Buli, `dga` Dagaare, `dag` Dagbani, `ada` Dangme, `ewe` Ewe, `fat` Fante, `ful` Fula, `gaa` Ga, `gjn` Gonja, `gur` Gurene, `hau` Hausa, `ibo` Igbo, `xsm` Kasem, `kik` Kikuyu, `kin` Kinyarwanda, `xon_likoonli` Konkomba-Likoonli, `xon_likpakpaanl` Konkomba-Likpakpaanl, `kpo` Kposo, `kri` Krio, `kus` Kusaal, `lin` Lingala, `lug` Luganda, `luo` Luo, `maw` Mampruli, `men` Mende, `mer` Meru, `pcm` Naija Pidgin, `nzi` Nzema, `sna` Shona, `swa` Swahili, `tem` Temne, `twi` Twi, `wlx` Wali, `wol` Wolof, `yor` Yoruba.

Note the Konkomba codes differ from the TTS and translation APIs (`xon_likoonli`, `xon_likpakpaanl`).

## API reference (for direct calls without the scripts)

Auth: header `Authorization: Bearer $KHAYA_API_KEY`. Docs: https://docs.khaya.ai

| Operation | Request |
|---|---|
| Transcribe | `POST /asr/v1/transcribe?language=<code>[&timestamps=word][&model=birim-asr][&terms=A&terms=B]` - body is the raw audio bytes with a matching `Content-Type` (`audio/mpeg`, `audio/wav`, `audio/flac`, `audio/ogg`, `audio/mp4`) |
| Languages | `GET /asr/v1/languages` returns `{"languages": [{"code": "ewe", "name": "Ewe"}, ...]}` |
| Models | `GET /asr/v1/models` returns `{"models": [...], "default": ...}` |

Successful response: `{"text": "...", "timings": {"unit": "seconds", "granularity": "word", "words": [{"word", "start", "end"}]}}` (`timings` only when `timestamps=` is set).

Errors: `{"error": {"code", "message", "details"}}` or `{"detail": {"error", "message", ...}}`. 401 `INVALID_API_KEY` (create a key at app.khaya.ai/api-keys), 402 out of credits (top up, don't retry), 403 `SUBSCRIPTION_PAYMENT_REQUIRED` (billing link), 413 `REQUEST_TOO_LARGE`, 415 `UNSUPPORTED_MEDIA_TYPE`, 422 `VALIDATION_FAILED`, 429 rate limit. The scripts retry 429/5xx with backoff, print errors legibly with the request ID; relay the message to the user.
