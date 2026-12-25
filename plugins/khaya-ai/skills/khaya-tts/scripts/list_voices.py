#!/usr/bin/env python3
"""List the languages and voices of the Khaya AI Text-to-Speech API.

    python list_voices.py                      # volta-tts languages
    python list_voices.py --language twi       # voices for Twi on volta-tts
    python list_voices.py --all                # voices for every language (one call each)
    python list_voices.py --model standard     # the standard model's languages
    python list_voices.py --models             # models available to your key (needs a key)

Uses KHAYA_API_KEY if set. Without a key it tries the public endpoints and, if
they refuse, prints the bundled snapshot instead.
"""
import argparse
import json
import os
import sys

sys.dont_write_bytecode = True  # keep the skill folder clean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _khaya  # noqa: E402

# Snapshot taken 2026-12-23 from GET /tts/v1/languages and /tts/v1/speakers.
_STANDARD = {
    "Dangme": "ada", "Akuapem Twi": "atw", "Asante Twi": "twi", "Dagbani": "dag", "Dagaare": "dga",
    "Ewe": "ewe", "English": "eng", "Fante": "fat", "French": "fra", "Ga": "gaa", "Gonja": "gjn",
    "Gurene": "gur", "Hausa": "hau", "Igbo": "ibo", "Kasem": "xsm", "Kikuyu": "kik",
    "Konkomba (Likpakpaanl)": "xon", "Konkomba (Likoonli)": "lxn", "Krio": "kri", "Kusaal": "kus",
    "Luo": "luo", "Mampruli": "maw", "Mende": "men", "Meru/Kimeru": "mer", "Nzema": "nzi",
    "Pidgin": "pcm", "Shona": "sna", "Swahili": "swa", "Temne": "tem", "Wali": "wlx", "Wolof": "wol",
    "Yoruba": "yor",
}
SNAPSHOT = {
    "volta-tts": dict(_STANDARD, **{"Buli": "bwu", "Kinyarwanda": "kin", "Lingala": "lin"}),
    "standard": _STANDARD,
}
SNAPSHOT_VOICES = {
    "volta-tts": {"twi": ["female", "female_high", "male_low", "male_high"],
                  "*": ["female", "male_low", "male_high"]},
    "standard": {"*": ["male_low", "male_high", "female"]},
}


def get(path, key, params):
    return _khaya.request_json("GET", path, key=key, params=params)[0]


def speakers_for(code, model, key):
    params = {"language": code}
    if model:
        params["model"] = model
    data = get("/tts/v1/speakers", key, params)
    speakers = data.get("speakers", []) if isinstance(data, dict) else data
    if isinstance(speakers, dict):  # older shape: {"Multilingual": [...]}
        speakers = [s for group in speakers.values() for s in group]
    return speakers


def main():
    p = argparse.ArgumentParser(description="List Khaya AI TTS languages and voices.")
    p.add_argument("--model", "-m", default="volta-tts",
                   help="Model (default volta-tts; 'standard' for the API's default model)")
    p.add_argument("--language", "-l", help="Show the voices for this language code")
    p.add_argument("--all", action="store_true", help="Show the voices for every language")
    p.add_argument("--models", action="store_true", help="List the TTS models instead (needs a key)")
    p.add_argument("--json", action="store_true", dest="as_json", help="Output raw JSON")
    p.add_argument("--api-key", help="Khaya AI API key (overrides KHAYA_API_KEY)")
    args = p.parse_args()

    key = _khaya.get_api_key(args.api_key, required=False)
    if args.models:
        _khaya.print_models("tts", key)
        return

    model = None if _khaya.is_default_model(args.model) else args.model
    label = model or "standard"
    snapshot = False
    try:
        languages = get("/tts/v1/languages", key, {"model": model} if model else None).get("languages", {})
        codes = [args.language] if args.language else (sorted(languages.values()) if args.all else [])
        voices = {c: speakers_for(c, model, key) for c in codes}
    except _khaya.ApiError as e:
        if e.status != 401 or label not in SNAPSHOT:
            sys.exit(str(e))
        snapshot = True
        languages = SNAPSHOT[label]
        codes = [args.language] if args.language else (sorted(languages.values()) if args.all else [])
        table = SNAPSHOT_VOICES[label]
        voices = {c: table.get(c, table["*"]) for c in codes}

    if args.as_json:
        print(json.dumps({"model": label, "languages": languages, "speakers": voices},
                         ensure_ascii=False, indent=2))
        return

    if not args.language:
        print("Languages for model {} ({}):".format(label, len(languages)))
        width = max((len(name) for name in languages), default=8)
        for name in sorted(languages):
            print("  {}  {}".format(name.ljust(width), languages[name]))
    if voices:
        print("\nVoices (model {}):".format(label) if not args.language else
              "Voices for {} (model {}):".format(args.language, label))
        for code, ids in voices.items():
            print("  {}: {}".format(code.ljust(4), ", ".join(ids)))
    else:
        print("\nVoices depend on model and language. Run with --language CODE (or --all) to list them.")
    if snapshot:
        print("(Bundled snapshot from 2026-12-23; set KHAYA_API_KEY to fetch the live list.)")


if __name__ == "__main__":
    main()
