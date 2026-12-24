---
name: khaya-translate
description: Translate text between 40+ languages - Ghanaian and African languages (Twi, Ewe, Ga, Fante, Dagbani, Gurene, Hausa, Yoruba, Swahili, Kikuyu, Lingala, Wolof, and more) plus English, French, Spanish, Portuguese, German, Arabic, Russian and Chinese - including African-to-African directly (e.g. Twi to Ewe), using the Khaya AI Translation API and its pra-mt model. Use this skill whenever the user wants to translate to, from or between Ghanaian or African languages, localize content into African languages, keep brand names or fixed terms in a translation, mentions Khaya AI or GhanaNLP translation, or asks what a phrase means in Twi, Ewe, Ga, or another supported language. Requires a Khaya AI API key in the KHAYA_API_KEY environment variable.
---

# Khaya AI Machine Translation

Translates text between ~42 languages with the `pra-mt` model: any listed language to any other, including African-to-African directly (`twi` to `ewe`, `dag` to `hau`). Base URL: `https://api.khaya.ai` (override with `KHAYA_BASE_URL`).

## Requirements

The only credential needed is a Khaya AI API key, read from the `KHAYA_API_KEY` environment variable. If it is not set, ask the user for their key and export it for the session (or pass `--api-key`). Users sign up at https://app.khaya.ai (free Developer plan; one credit wallet across all Khaya APIs) and create a key at https://app.khaya.ai/api-keys

Scripts use only the Python standard library - no packages to install. (Python developers can also use the official SDK: `pip install -U khaya`.)

## Workflow

```bash
# English to Twi (model pra-mt by default)
python scripts/translate.py "Hello, how are you?" --from eng --to twi

# African-to-African, no pivot through English
python scripts/translate.py "Mema wo akye" --from twi --to ewe

# Files in and out
python scripts/translate.py --input letter.txt --from twi --to eng --output letter_en.txt

# Explicit pair form; older English-pair models (no model field sent)
python scripts/translate.py "Good morning" --lang eng-gaa --model standard

# List languages (works without a key) and models (needs a key)
python scripts/list_languages.py
python scripts/list_languages.py --models
```

The API accepts up to 50,000 characters per request. The script splits longer text on paragraph and sentence boundaries (`--chunk-size`, default 5000), translates each chunk and rejoins them with the original line breaks. `--json` prints the result with any API `warnings` (also shown on stderr).

## Custom terms (pra-mt only)

Per request, nothing stored, best effort:

| Flag | Sends | Behaviour |
|---|---|---|
| `--phrase "Good morning.=Maakye."` | `phrases` | Used when the whole input equals the source exactly. Reliable. |
| `--glossary pineapple=aborɔbɛ` | `glossary` | Fixed translation inside sentences. Often ignored. |
| `--keep "MTN MoMo"` | `keep` | Leave untranslated (names, brands). Often ignored. |
| `--terms-file terms.json` | all three | `{"phrases": {...}, "glossary": {...}, "keep": [...]}` |

All flags repeat. The script warns on stderr when a `keep` term or glossary target is missing from the output. Always check that required terms appear, and tell the user when they do not.

## Language codes

ISO 639-3 three-letter codes. Two-letter legacy codes (`en`, `tw`) are still accepted with a warning; prefer three letters.

pra-mt snapshot (live list: `scripts/list_languages.py`): `ada` Dangme, `arb` Arabic, `atw` Akuapem Twi, `bwu` Buli, `cmn` Chinese, `dag` Dagbani, `deu` German, `dga` Dagaare, `eng` English, `ewe` Ewe, `fat` Fante, `fra` French, `gaa` Ga, `gjn` Gonja, `gpe` Ghanaian Pidgin, `gur` Gurune, `hau` Hausa, `ibo` Igbo, `kik` Kikuyu, `kin` Kinyarwanda, `kri` Krio, `kus` Kusaal, `lin` Lingala, `luo` Luo, `lxn` Konkomba (Likoonli), `maw` Mampruli, `men` Mende, `mer` Kimeru, `nzi` Nzema, `pcm` Nigerian Pidgin, `por` Portuguese, `rus` Russian, `sna` Shona, `spa` Spanish, `swa` Swahili, `tem` Temne, `twi` Twi, `wlx` Wali, `wol` Wolof, `xon` Konkomba (Likpakpaanl), `xsm` Kasem, `yor` Yoruba.

Without a model (`--model standard`) only English pairs work, for 12 languages: `eng twi ewe gaa fat yor dag kik gur luo mer kus`.

## API reference (for direct calls without the scripts)

Auth: header `Authorization: Bearer $KHAYA_API_KEY`. Docs: https://docs.khaya.ai

| Operation | Request |
|---|---|
| Translate | `POST /translate/v1/translate` with JSON `{"text", "source_language", "target_language", "model": "pra-mt", "custom_terms": {...}}` returns `{"text", "source_language", "target_language", "warnings": [...]}` |
| Languages | `GET /translate/v1/languages?model=pra-mt` returns `{"languages": {"eng": "English", ...}}` |
| Models | `GET /translate/v1/models` returns `{"models": [...], "default": ...}` |

Errors: `{"error": {"code", "message", "details"}}` or `{"detail": {"error", "message", ...}}`. 401 `INVALID_API_KEY` (create a key at app.khaya.ai/api-keys), 402 out of credits (top up, don't retry), 403 `SUBSCRIPTION_PAYMENT_REQUIRED` (billing link), 422 `VALIDATION_FAILED` (e.g. `TEXT_TOO_LONG`, `UNSUPPORTED_LANGUAGE_PAIR`), 429 rate limit. The scripts retry 429/5xx with backoff, print errors legibly with the request ID; relay the message to the user.
