#!/usr/bin/env python3
"""Translate text with the Khaya AI Translation API (POST /translate/v1/translate).

Examples:
    python translate.py "Hello, how are you?" --from eng --to twi
    python translate.py "Mema wo akye" --from twi --to ewe          # African-to-African, pra-mt
    python translate.py --input letter.txt --from twi --to eng --output letter_en.txt
    python translate.py "Good morning" --lang eng-gaa
    python translate.py "Pay with MTN MoMo" --from eng --to twi --keep "MTN MoMo"
    python translate.py "Hi" --from eng --to twi --model standard   # older English-pair models

The default model is pra-mt (any-to-any between ~42 languages). Text longer than
--chunk-size characters (default 5000) is split on paragraph and sentence
boundaries and translated in chunks; the API accepts at most 50,000 characters.

Auth: set KHAYA_API_KEY (or pass --api-key). Create a key at https://app.khaya.ai/api-keys
"""
import argparse
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # keep the skill folder clean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _khaya  # noqa: E402

DEFAULT_MODEL = "pra-mt"
DEFAULT_CHUNK = 5000
API_MAX_CHARS = 50000
SENTENCE_RE = re.compile(r"(?<=[.!?\u2026\u3002\uff01\uff1f\u061f])\s+")


def split_long(paragraph, limit):
    """Split one paragraph into pieces <= limit: sentences first, then words, then hard cuts."""
    pieces, current = [], ""
    for sentence in SENTENCE_RE.split(paragraph):
        while len(sentence) > limit:
            cut = sentence.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            if current:
                pieces.append(current)
                current = ""
            pieces.append(sentence[:cut])
            sentence = sentence[cut:].lstrip()
        if not sentence:
            continue
        candidate = current + " " + sentence if current else sentence
        if len(candidate) <= limit:
            current = candidate
        else:
            pieces.append(current)
            current = sentence
    if current:
        pieces.append(current)
    return pieces


def chunk_text(text, limit):
    """Return [(chunk, separator_after)] with each chunk <= limit characters.

    Whole paragraphs are packed together where they fit, so line breaks are
    kept; separators at chunk boundaries are restored when joining.
    """
    if len(text) <= limit:
        return [(text, "")]
    parts = re.split(r"(\n+)", text)  # paragraph, sep, paragraph, sep, ...
    units = []  # (piece, separator_after)
    for i in range(0, len(parts), 2):
        para = parts[i]
        sep = parts[i + 1] if i + 1 < len(parts) else ""
        if not para.strip():
            if units:
                units[-1] = (units[-1][0], units[-1][1] + sep)
            continue
        if len(para) <= limit:
            units.append((para, sep))
        else:
            sub = split_long(para, limit)
            units.extend((s, " ") for s in sub[:-1])
            units.append((sub[-1], sep))
    chunks, current, current_sep = [], "", ""
    for piece, sep in units:
        candidate = current + current_sep + piece if current else piece
        if current and len(candidate) > limit:
            chunks.append((current, current_sep))
            current = piece
        else:
            current = candidate
        current_sep = sep
    if current:
        chunks.append((current, current_sep))
    return chunks


def parse_pair(value):
    if value.count("-") != 1:
        sys.exit("Error: --lang must look like SRC-TGT, e.g. eng-twi or twi-ewe.")
    return value.split("-")


def split_mapping(items, flag):
    out = {}
    for item in items or []:
        if "=" not in item:
            sys.exit("Error: {} expects SOURCE=TARGET, got: {}".format(flag, item))
        src, tgt = item.split("=", 1)
        if not src.strip() or not tgt.strip():
            sys.exit("Error: {} expects non-empty SOURCE=TARGET, got: {}".format(flag, item))
        out[src.strip()] = tgt.strip()
    return out


def build_custom_terms(args):
    terms = {"phrases": {}, "glossary": {}, "keep": []}
    if args.terms_file:
        try:
            with open(args.terms_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError) as e:
            sys.exit("Error reading --terms-file {}: {}".format(args.terms_file, e))
        if not isinstance(data, dict):
            sys.exit("Error: --terms-file must hold a JSON object with phrases/glossary/keep.")
        unknown = set(data) - set(terms)
        if unknown:
            sys.exit("Error: unknown key(s) in --terms-file: {} (use phrases, glossary, keep)".format(
                ", ".join(sorted(unknown))))
        terms["phrases"].update(data.get("phrases") or {})
        terms["glossary"].update(data.get("glossary") or {})
        terms["keep"].extend(data.get("keep") or [])
    terms["phrases"].update(split_mapping(args.phrase, "--phrase"))
    terms["glossary"].update(split_mapping(args.glossary, "--glossary"))
    terms["keep"].extend(t.strip() for t in (args.keep or []) if t.strip())
    seen = set()
    terms["keep"] = [t for t in terms["keep"] if not (t in seen or seen.add(t))]
    return {k: v for k, v in terms.items() if v}


def translate_chunk(text, src, tgt, model, custom_terms, key, timeout):
    payload = {"text": text, "source_language": src, "target_language": tgt}
    if model:
        payload["model"] = model
    if custom_terms:
        payload["custom_terms"] = custom_terms
    data, _ = _khaya.call_or_exit(_khaya.request_json, "POST", "/translate/v1/translate",
                                  key=key, json_body=payload, timeout=timeout)
    if isinstance(data, str):  # legacy response form: the translation as a JSON string
        return data, []
    if isinstance(data, dict) and isinstance(data.get("text"), str):
        return data["text"], data.get("warnings") or []
    sys.exit("Unexpected response shape: {}".format(json.dumps(data, ensure_ascii=False)[:500]))


def main():
    p = argparse.ArgumentParser(description="Translate text via the Khaya AI Translation API.")
    p.add_argument("text", nargs="?", help="Text to translate (or use --input)")
    p.add_argument("--input", "-i", help="Read the text to translate from this file")
    p.add_argument("--from", dest="src", metavar="CODE", help="Source language ISO 639-3 code (e.g. eng)")
    p.add_argument("--to", dest="tgt", metavar="CODE", help="Target language ISO 639-3 code (e.g. twi)")
    p.add_argument("--lang", help="Explicit source-target pair, e.g. eng-twi (alternative to --from/--to)")
    p.add_argument("--model", "-m", default=DEFAULT_MODEL,
                   help="Model name (default pra-mt). Use 'standard' to send no model field "
                        "(older models that only pair with English)")
    p.add_argument("--keep", action="append", metavar="TERM",
                   help="Leave this term untranslated (repeatable; best effort)")
    p.add_argument("--glossary", action="append", metavar="SRC=TGT",
                   help="Fixed translation for a word or phrase inside sentences (repeatable; best effort)")
    p.add_argument("--phrase", action="append", metavar="SRC=TGT",
                   help="Fixed translation used when the whole input equals SRC exactly (repeatable)")
    p.add_argument("--terms-file", metavar="JSON",
                   help='JSON file: {"phrases": {...}, "glossary": {...}, "keep": [...]}')
    p.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK,
                   help="Max characters per request (default 5000, API max 50000)")
    p.add_argument("--json", action="store_true", dest="as_json",
                   help="Output JSON with text, languages, model and warnings")
    p.add_argument("--output", "-o", help="Write the translation to this file instead of stdout")
    p.add_argument("--api-key", help="Khaya AI API key (overrides KHAYA_API_KEY)")
    p.add_argument("--timeout", type=int, default=120, help="Per-request timeout in seconds (default 120)")
    args = p.parse_args()

    if args.lang:
        src, tgt = parse_pair(args.lang)
    elif args.src and args.tgt:
        src, tgt = args.src, args.tgt
    else:
        p.error("specify --from and --to (or --lang eng-twi)")
    if not 1 <= args.chunk_size <= API_MAX_CHARS:
        p.error("--chunk-size must be between 1 and {}".format(API_MAX_CHARS))

    if args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            text = f.read().strip()
    elif args.text is not None:
        text = args.text.strip()
    else:
        p.error("provide TEXT as an argument or use --input")
    if not text:
        sys.exit("Error: the input text is empty.")

    model = None if _khaya.is_default_model(args.model) else args.model
    custom_terms = build_custom_terms(args)
    if custom_terms and model != "pra-mt":
        sys.exit("Error: custom terms (--keep/--glossary/--phrase/--terms-file) need --model pra-mt.")

    _khaya.check_output_path(args.output)
    key = _khaya.get_api_key(args.api_key)

    chunks = chunk_text(text, args.chunk_size)
    if len(chunks) > 1:
        print("Input is {} characters; translating in {} chunks...".format(len(text), len(chunks)),
              file=sys.stderr)
    out_parts, warnings = [], []
    for chunk, sep in chunks:
        translated, warn = translate_chunk(chunk, src, tgt, model, custom_terms, key, args.timeout)
        out_parts.append(translated + sep)
        warnings.extend(w for w in warn if w not in warnings)
    translated = "".join(out_parts).strip()
    _khaya.print_warnings(warnings)

    if custom_terms:
        expected = list(custom_terms.get("keep", [])) + list(custom_terms.get("glossary", {}).values())
        missing = [t for t in expected if t not in translated]
        if missing:
            print("Note: these required terms are not in the output (custom terms are best effort): "
                  + "; ".join(missing), file=sys.stderr)

    if args.as_json:
        result = json.dumps({"text": translated, "source_language": src, "target_language": tgt,
                             "model": model or "standard", "warnings": warnings},
                            ensure_ascii=False, indent=2)
    else:
        result = translated

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(result)
        print("Saved translation to {}".format(args.output))
    else:
        print(result)


if __name__ == "__main__":
    main()
