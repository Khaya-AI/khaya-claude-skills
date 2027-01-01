#!/usr/bin/env python3
"""Synthesize speech with the Khaya AI Text-to-Speech API (POST /tts/v1/synthesize).

Examples:
    python synthesize.py "Wo ho te sen?" --language twi -o greeting.wav
    python synthesize.py "Wo ho te sen?" --language twi --speaker female_high -o hi.mp3
    python synthesize.py --text-file story.txt --language ewe --speaker female --format mp3 -o story.mp3
    python synthesize.py --language twi --list-speakers
    python synthesize.py "Ɛ̀nó né àdwúmá pà." --language twi --tone-marks -o toned.wav

The default model is volta-tts. Use --model standard to send no model field.
--tone-marks (volta-tts only) makes the voice follow tone marks in the text (á = high, à = low);
without it, tone marks are ignored.

Auth: set KHAYA_API_KEY (or pass --api-key). Create a key at https://app.khaya.ai/api-keys
"""
import argparse
import os
import sys

sys.dont_write_bytecode = True  # keep the skill folder clean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _khaya  # noqa: E402

DEFAULT_MODEL = "volta-tts"
FORMATS = ("wav", "mp3", "ogg")


def fetch_speakers(language, model, key):
    params = {"language": language}
    if model:
        params["model"] = model
    data, _ = _khaya.call_or_exit(_khaya.request_json, "GET", "/tts/v1/speakers", key=key, params=params)
    speakers = data.get("speakers", []) if isinstance(data, dict) else data
    if isinstance(speakers, dict):  # older shape: {"Multilingual": [...]}
        speakers = [s for group in speakers.values() for s in group]
    return speakers


def main():
    p = argparse.ArgumentParser(description="Synthesize speech via the Khaya AI TTS API.")
    p.add_argument("text", nargs="?", help="Text to synthesize (or use --text-file)")
    p.add_argument("--text-file", help="Read the text to synthesize from this file")
    p.add_argument("--language", "-l", required=True,
                   help="ISO 639-3 code (e.g. twi, atw, ewe, gaa). Run list_voices.py for the full list.")
    p.add_argument("--speaker", "-s",
                   help="Voice, e.g. female, male_low, male_high (female_high for Twi on volta-tts). "
                        "Voices depend on model and language; omit for the default voice")
    p.add_argument("--model", "-m", default=DEFAULT_MODEL,
                   help="Model name (default volta-tts). Use 'standard' to send no model field")
    p.add_argument("--format", "-f", choices=FORMATS,
                   help="Audio format (default: from --output extension, else wav)")
    p.add_argument("--output", "-o", help="Output file path (default: speech.<format>)")
    p.add_argument("--tone-marks", action="store_true",
                   help="Read tone marks in the text (á = high, à = low). volta-tts only; "
                        "without this flag, tone marks in the text are ignored")
    p.add_argument("--list-speakers", action="store_true",
                   help="Print the voices for --language and --model, then exit")
    p.add_argument("--api-key", help="Khaya AI API key (overrides KHAYA_API_KEY)")
    p.add_argument("--timeout", type=int, default=600, help="Request timeout in seconds (default 600)")
    args = p.parse_args()

    model = None if _khaya.is_default_model(args.model) else args.model
    if args.tone_marks and model != DEFAULT_MODEL:
        p.error("--tone-marks needs --model volta-tts")

    if args.list_speakers:
        key = _khaya.get_api_key(args.api_key, required=False)
        for s in fetch_speakers(args.language, model, key):
            print(s)
        return

    if args.text_file:
        with open(args.text_file, "r", encoding="utf-8") as f:
            text = f.read().strip()
    elif args.text is not None:
        text = args.text.strip()
    else:
        p.error("provide TEXT as an argument or use --text-file")
    if not text:
        sys.exit("Error: the input text is empty.")

    fmt = args.format
    if not fmt and args.output:
        ext = os.path.splitext(args.output)[1].lower().lstrip(".")
        fmt = ext if ext in FORMATS else None
    fmt = fmt or "wav"

    key = _khaya.get_api_key(args.api_key)
    payload = {"text": text, "language": args.language, "format": fmt, "stream": False}
    if args.speaker:
        payload["speaker_id"] = args.speaker
    if model:
        payload["model"] = model
    if args.tone_marks:
        payload["tone_marks"] = True

    audio, headers = _khaya.call_or_exit(_khaya.request, "POST", "/tts/v1/synthesize", key=key,
                                         json_body=payload, timeout=args.timeout, accept="audio/*")
    ctype = (headers.get("Content-Type") or "").lower()
    if "json" in ctype or "text/" in ctype:
        sys.exit("Unexpected non-audio response ({}): {}".format(ctype, audio[:300].decode("utf-8", "replace")))
    if not audio:
        sys.exit("Error: the API returned no audio.")

    out_path = args.output or "speech.{}".format(fmt)
    with open(out_path, "wb") as f:
        f.write(audio)
    print("Saved {} bytes of {} audio to {} (model {}, voice {}{})".format(
        len(audio), fmt, out_path, model or "standard", args.speaker or "default",
        ", tone marks on" if args.tone_marks else ""))


if __name__ == "__main__":
    main()
