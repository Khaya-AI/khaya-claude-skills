---
name: khaya-tts
description: Convert text into natural-sounding, tone-aware speech audio in 35 African languages and dialects (Asante Twi, Akuapem Twi, Fante, Ewe, Ga, Dagbani, Hausa, Igbo, Swahili, Yoruba, Wolof, Krio, Pidgin, Lingala, Kinyarwanda, and more) using the Khaya AI Text-to-Speech API and its volta-tts model. Use this skill whenever the user wants text read aloud, spoken audio, voiceovers, audio versions of text, or TTS in a Ghanaian or African language, mentions Khaya AI or GhanaNLP speech synthesis, or asks to generate WAV/MP3/OGG speech from text. Requires a Khaya AI API key in the KHAYA_API_KEY environment variable.
---

# Khaya AI Text-to-Speech

Synthesizes text into audio with the `volta-tts` model (more natural, tone-aware) across 35 languages and dialects. Base URL: `https://api.khaya.ai` (override with `KHAYA_BASE_URL`).

## Requirements

The only credential needed is a Khaya AI API key, read from the `KHAYA_API_KEY` environment variable. If it is not set, ask the user for their key and export it for the session (or pass `--api-key`). Users sign up at https://app.khaya.ai (free Developer plan; one credit wallet across all Khaya APIs) and create a key at https://app.khaya.ai/api-keys

Scripts use only the Python standard library - no packages to install. (Python developers can also use the official SDK: `pip install -U khaya`.)

## Workflow

```bash
# Twi speech to WAV (volta-tts, default voice)
python scripts/synthesize.py "Wo ho te sen?" --language twi --output greeting.wav

# Choose a voice; format follows the output extension (or --format wav|mp3|ogg)
python scripts/synthesize.py "Wo ho te sen?" --language twi --speaker female_high -o greeting.mp3

# Read the text from a file
python scripts/synthesize.py --text-file story.txt --language dag -o story.wav

# Older multi model (the API default when no model is sent; no tone marks, fewer languages)
python scripts/synthesize.py "Mia woezor" --language ewe --model multi -o welcome.wav

# Tone-marked text (á = high, à = low): the voice follows the marks
python scripts/synthesize.py "Ɛ̀nó né àdwúmá pà." --language twi --tone-marks -o toned.wav

# Discover languages and voices (works without a key); models need a key
python scripts/list_voices.py
python scripts/list_voices.py --language twi
python scripts/list_voices.py --models
```

## Voices

Voices depend on model and language; an unknown voice returns `INVALID_SPEAKER`. Check with `list_voices.py --language <code>` (or `synthesize.py --language <code> --list-speakers`). On volta-tts every language has `female`, `male_low`, `male_high`; Twi (`twi`) adds `female_high`. Omit `--speaker` for the language's default voice.

## Tone marks

Tonal languages such as Twi can be written with tone marks: acute = high tone (á), grave = low tone (à). By default volta-tts ignores tone marks in the text. Pass `--tone-marks` (API field `"tone_marks": true`, volta-tts only) and the voice follows them, which fixes words whose meaning depends on tone.

- Mark the text you send to the voice; keep unmarked spelling for subtitles if you show them.
- Leave English words and names unmarked.
- Output can vary a little between calls; if one line sounds off, regenerate just that line.
- A native speaker should check the marks. Wrong marks produce wrong tones.

## Language codes

ISO 639-3. Some dialects have their own codes and voices - they are not aliases: Asante Twi `twi` vs Akuapem Twi `atw`; Konkomba Likpakpaanl `xon` vs Likoonli `lxn`.

| Language | Code | Language | Code | Language | Code | Language | Code |
|---|---|---|---|---|---|---|---|
| Akuapem Twi | atw | Fante | fat | Kinyarwanda* | kin | Mende | men |
| Asante Twi | twi | French | fra | Konkomba (Likpakpaanl) | xon | Meru/Kimeru | mer |
| Buli* | bwu | Ga | gaa | Konkomba (Likoonli) | lxn | Nzema | nzi |
| Dagaare | dga | Gonja | gjn | Krio | kri | Pidgin | pcm |
| Dagbani | dag | Gurene | gur | Kusaal | kus | Shona | sna |
| Dangme | ada | Hausa | hau | Lingala* | lin | Swahili | swa |
| English | eng | Igbo | ibo | Luo | luo | Temne | tem |
| Ewe | ewe | Kasem | xsm | Mampruli | maw | Wali | wlx |
| | | Kikuyu | kik | | | Wolof | wol |
| | | | | | | Yoruba | yor |

\* volta-tts only. Live list: `python scripts/list_voices.py`.

## API reference (for direct calls without the scripts)

Auth: header `Authorization: Bearer $KHAYA_API_KEY`. Docs: https://docs.khaya.ai

| Operation | Request |
|---|---|
| Synthesize | `POST /tts/v1/synthesize` with JSON below; response body is the audio bytes (`Content-Type: audio/wav|mp3|ogg`) |
| Languages | `GET /tts/v1/languages?model=volta-tts` returns `{"languages": {"Asante Twi": "twi", ...}}` (name to code) |
| Voices | `GET /tts/v1/speakers?language=twi&model=volta-tts` returns `{"speakers": ["female", "female_high", ...]}` |
| Models | `GET /tts/v1/models` returns `{"models": [...], "default": ...}` |

```json
{"text": "Wo ho te sen?", "language": "twi", "speaker_id": "female_high",
 "format": "mp3", "model": "volta-tts", "stream": false}
```

Add `"tone_marks": true` (volta-tts only) to make the voice read tone marks in `text`; without it they are ignored.

Errors: `{"error": {"code", "message", "details"}}` or `{"detail": {"error", "message", ...}}`. 401 `INVALID_API_KEY` (create a key at app.khaya.ai/api-keys), 402 out of credits (top up, don't retry), 403 `SUBSCRIPTION_PAYMENT_REQUIRED` (billing link), 400/422 `VALIDATION_FAILED` (`EMPTY_TEXT`, `UNSUPPORTED_LANGUAGE`, `INVALID_SPEAKER`), 429 rate limit. The scripts retry 429/5xx with backoff, print errors legibly with the request ID; relay the message to the user.
