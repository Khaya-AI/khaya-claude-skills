#!/usr/bin/env python3
"""List the languages supported by the Khaya AI Translation API.

    python list_languages.py                   # pra-mt (any-to-any) languages
    python list_languages.py --model standard  # older models that pair with English only
    python list_languages.py --models          # models available to your key (needs a key)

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

# Snapshot taken 2026-12-23 from GET /translate/v1/languages.
SNAPSHOT = {
    "pra-mt": {
        "ada": "Dangme", "arb": "Arabic", "atw": "Akuapem Twi", "bwu": "Buli", "cmn": "Chinese",
        "dag": "Dagbani", "deu": "German", "dga": "Dagaare", "eng": "English", "ewe": "Ewe",
        "fat": "Fante", "fra": "French", "gaa": "Ga", "gjn": "Gonja", "gpe": "Ghanaian Pidgin",
        "gur": "Gurune", "hau": "Hausa", "ibo": "Igbo", "kik": "Kikuyu", "kin": "Kinyarwanda",
        "kri": "Krio", "kus": "Kusaal", "lin": "Lingala", "luo": "Luo", "lxn": "Konkomba (Likoonli)",
        "maw": "Mampruli", "men": "Mende", "mer": "Kimeru", "nzi": "Nzema", "pcm": "Nigerian Pidgin",
        "por": "Portuguese", "rus": "Russian", "sna": "Shona", "spa": "Spanish", "swa": "Swahili",
        "tem": "Temne", "twi": "Twi", "wlx": "Wali", "wol": "Wolof", "xon": "Konkomba (Likpakpaanl)",
        "xsm": "Kasem", "yor": "Yoruba",
    },
    "standard": {
        "eng": "English", "twi": "Twi", "ewe": "Ewe", "gaa": "Ga", "fat": "Fante", "yor": "Yoruba",
        "dag": "Dagbani", "kik": "Kikuyu", "gur": "Gurune", "luo": "Luo", "mer": "Kimeru", "kus": "Kusaal",
    },
}


def main():
    p = argparse.ArgumentParser(description="List Khaya AI Translation languages.")
    p.add_argument("--model", "-m", default="pra-mt",
                   help="Model to list languages for (default pra-mt; 'standard' for the English-pair models)")
    p.add_argument("--models", action="store_true", help="List the translation models instead (needs a key)")
    p.add_argument("--json", action="store_true", dest="as_json", help="Output raw JSON")
    p.add_argument("--api-key", help="Khaya AI API key (overrides KHAYA_API_KEY)")
    args = p.parse_args()

    key = _khaya.get_api_key(args.api_key, required=False)
    if args.models:
        _khaya.print_models("translate", key)
        return

    standard = _khaya.is_default_model(args.model)
    params = None if standard else {"model": args.model}
    source = "live"
    try:
        data, _ = _khaya.request_json("GET", "/translate/v1/languages", key=key, params=params)
    except _khaya.ApiError as e:
        snap = SNAPSHOT.get("standard" if standard else args.model)
        if e.status != 401 or snap is None:
            sys.exit(str(e))
        data, source = {"languages": snap}, "snapshot"

    if args.as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    langs = data.get("languages", {})
    for code in sorted(langs, key=lambda c: langs[c]):
        print("{}  {}".format(code.ljust(4), langs[code]))
    print("\n{} languages for model {}.".format(len(langs), "standard" if standard else args.model))
    if standard:
        print("The standard models only pair with English (eng-twi, twi-eng, ...).")
    else:
        print("Any-to-any: any listed language can be translated into any other (e.g. --from twi --to ewe).")
    if source == "snapshot":
        print("(Bundled snapshot from 2026-12-23; set KHAYA_API_KEY to fetch the live list.)")


if __name__ == "__main__":
    main()
