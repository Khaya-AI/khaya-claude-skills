# Khaya AI Skills for Claude

[Claude](https://claude.ai) skills for the [Khaya AI](https://khaya.ai) APIs — speech and text AI for African languages:

| Skill | Model | What it does |
|---|---|---|
| `khaya-asr` | `birim-asr` | Transcribe audio to text in 38+ African languages, with word timestamps, SRT/VTT subtitles and key-term hints |
| `khaya-tts` | `volta-tts` | Synthesize natural, tone-aware speech (WAV/MP3/OGG) in 35 languages and dialects, with per-language voices and optional tone marks (`--tone-marks`) |
| `khaya-translate` | `pra-mt` | Translate between 40+ languages, including African-to-African directly (e.g. Twi to Ewe), with custom terms |

The only requirement is a Khaya AI API key — sign up at [app.khaya.ai](https://app.khaya.ai) (free Developer plan; one credit wallet across all APIs), create a key at [app.khaya.ai/api-keys](https://app.khaya.ai/api-keys), then set it as the `KHAYA_API_KEY` environment variable. The bundled scripts use only the Python standard library.

## Install

### Claude Code, Claude Desktop, or Cowork (recommended)

```
/plugin marketplace add Khaya-AI/khaya-claude-skills
/plugin install khaya-ai@khaya-ai
```

All three skills install together and trigger automatically when you ask Claude to transcribe, voice, or translate African-language content.

Upgrading from 1.x: run `/plugin marketplace update khaya-ai`, then reinstall. Old keys from translation.ghananlp.org do not work with the new API; create a new key at [app.khaya.ai/api-keys](https://app.khaya.ai/api-keys).

### Manual (per-skill)

Copy any skill directory from `plugins/khaya-ai/skills/` into `~/.claude/skills/`:

```bash
cp -r plugins/khaya-ai/skills/khaya-translate ~/.claude/skills/
```

### claude.ai / desktop app upload

Zip a skill directory with a `.skill` extension and upload it under **Settings → Capabilities**:

```bash
./build_skill_packages.sh   # writes khaya-asr.skill, khaya-tts.skill, khaya-translate.skill to dist/
```

(Team/Enterprise org owners can provision skills org-wide from admin settings.)

## Usage examples

Once installed, just ask Claude naturally:

- "Transcribe this Twi radio clip, give me word-level timestamps and an SRT file"
- "Read this paragraph aloud in Twi with the female_high voice, save as MP3"
- "Translate this letter from Twi straight into Ewe, and keep 'MTN MoMo' untranslated"

Claude fetches supported languages and voices live from the API (`/languages`, `/speakers`, `/models`), so new languages work without updating the skills. The language lists work without a key; if the API refuses, the scripts fall back to a bundled snapshot.

Prefer code? The official Python SDK covers the same features: `pip install -U khaya`.

## Configuration

| Variable | Purpose |
|---|---|
| `KHAYA_API_KEY` | Your API key (sent as `Authorization: Bearer <key>`) |
| `KHAYA_BASE_URL` | Optional API base URL override (default `https://api.khaya.ai`) |

## API documentation

Full API reference: [docs.khaya.ai](https://docs.khaya.ai) · Questions: subscriptions@khaya.ai

## Network access note (Cowork / Claude desktop app)

The skills call `https://api.khaya.ai`. Claude Code and local environments can
reach it directly, but **Cowork's sandbox restricts outbound network access to
an allowlist**, so API calls from Cowork may fail with a proxy `403` until
`api.khaya.ai` is allowed. On Team/Enterprise plans, an org owner can add it
under **Admin settings -> Capabilities** (network access). This is a platform
restriction, not an issue with the skills or your API key.

## License

MIT — see [LICENSE](LICENSE).
