#!/usr/bin/env python3
"""List the languages supported by the Khaya AI ASR API.

    python list_languages.py                    # languages of the API's default model
    python list_languages.py --model birim-asr  # languages of a specific model
    python list_languages.py --models           # models available to your key (needs a key)

Uses KHAYA_API_KEY if set. Without a key it tries the public endpoint and, if
that refuses, prints the bundled snapshot instead.
"""
import argparse
import json
import os
import sys

sys.dont_write_bytecode = True  # keep the skill folder clean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _khaya  # noqa: E402

# Snapshot taken 2026-12-23 from GET /asr/v1/languages (model birim-asr).
SNAPSHOT = [
    ("eng", "African English"), ("fra", "African French"), ("atw", "Akuapem Twi"), ("bwu", "Buli"),
    ("dga", "Dagaare"), ("dag", "Dagbani"), ("ada", "Dangme"), ("ewe", "Ewe"), ("fat", "Fante"),
    ("ful", "Fula"), ("gaa", "Ga"), ("gjn", "Gonja"), ("gur", "Gurene"), ("hau", "Hausa"),
    ("ibo", "Igbo"), ("xsm", "Kasem"), ("kik", "Kikuyu"), ("kin", "Kinyarwanda"),
    ("xon_likoonli", "Konkomba-Likoonli"), ("xon_likpakpaanl", "Konkomba-Likpakpaanl"),
    ("kpo", "Kposo"), ("kri", "Krio"), ("kus", "Kusaal"), ("lin", "Lingala"), ("lug", "Luganda"),
    ("luo", "Luo"), ("maw", "Mampruli"), ("men", "Mende"), ("mer", "Meru"), ("pcm", "Naija Pidgin"),
    ("nzi", "Nzema"), ("sna", "Shona"), ("swa", "Swahili"), ("tem", "Temne"), ("twi", "Twi"),
    ("wlx", "Wali"), ("wol", "Wolof"), ("yor", "Yoruba"),
]


def main():
    p = argparse.ArgumentParser(description="List Khaya AI ASR languages.")
    p.add_argument("--model", "-m", help="Model to list languages for, e.g. birim-asr (default: API default)")
    p.add_argument("--models", action="store_true", help="List the ASR models instead (needs a key)")
    p.add_argument("--json", action="store_true", dest="as_json", help="Output raw JSON")
    p.add_argument("--api-key", help="Khaya AI API key (overrides KHAYA_API_KEY)")
    args = p.parse_args()

    key = _khaya.get_api_key(args.api_key, required=False)
    if args.models:
        _khaya.print_models("asr", key)
        return

    params = None if _khaya.is_default_model(args.model) else {"model": args.model}
    snapshot = False
    try:
        data, _ = _khaya.request_json("GET", "/asr/v1/languages", key=key, params=params)
    except _khaya.ApiError as e:
        if e.status != 401:
            sys.exit(str(e))
        snapshot = True
        data = {"languages": [{"code": c, "name": n} for c, n in SNAPSHOT]}

    if args.as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    langs = data.get("languages", [])
    width = max((len(l.get("code", "")) for l in langs), default=4)
    for lang in sorted(langs, key=lambda l: l.get("name", "")):
        print("{}  {}".format(lang.get("code", "").ljust(width), lang.get("name", "")))
    print("\n{} languages supported.".format(len(langs)))
    if snapshot:
        print("(Bundled snapshot from 2026-12-23; set KHAYA_API_KEY to fetch the live list.)")


if __name__ == "__main__":
    main()
