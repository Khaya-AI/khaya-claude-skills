#!/usr/bin/env python3
"""Transcribe an audio file with the Khaya AI ASR API (POST /asr/v1/transcribe).

Examples:
    python transcribe.py recording.mp3 --language twi
    python transcribe.py talk.wav --language ewe --timestamps word --json -o out.json
    python transcribe.py show.m4a --language twi --key-term "Kwame Nkrumah" --key-term Asantehene
    python transcribe.py clip.wav --language twi --subtitles clip.srt     # SRT/VTT from word timings

Accepted audio: MP3, WAV, FLAC, OGG, M4A; at most 25 MB per request.

Auth: set KHAYA_API_KEY (or pass --api-key). Create a key at https://app.khaya.ai/api-keys
"""
import argparse
import json
import os
import sys

sys.dont_write_bytecode = True  # keep the skill folder clean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _khaya  # noqa: E402

MAX_BYTES = 26214400  # 25 MB
MAX_TERMS = 100
MAX_TERM_CHARS = 64

CONTENT_TYPES = {
    ".mp3": "audio/mpeg", ".mpga": "audio/mpeg", ".mpeg": "audio/mpeg",
    ".wav": "audio/wav", ".wave": "audio/wav",
    ".flac": "audio/flac",
    ".ogg": "audio/ogg", ".oga": "audio/ogg", ".opus": "audio/ogg",
    ".m4a": "audio/mp4", ".mp4": "video/mp4",
}


def load_key_terms(args):
    terms = list(args.key_term or [])
    if args.key_terms_file:
        try:
            with open(args.key_terms_file, "r", encoding="utf-8") as f:
                raw = f.read()
        except OSError as e:
            sys.exit("Error reading --key-terms-file: {}".format(e))
        try:
            data = json.loads(raw)
            if not isinstance(data, list):
                sys.exit("Error: a JSON --key-terms-file must hold a list of strings.")
            terms.extend(str(t) for t in data)
        except ValueError:  # plain text, one term per line
            terms.extend(raw.splitlines())
    cleaned, seen = [], set()
    for t in terms:
        t = t.strip()
        if not t or t in seen:
            continue
        if len(t) > MAX_TERM_CHARS:
            sys.exit("Error: key term longer than {} characters: {}".format(MAX_TERM_CHARS, t))
        seen.add(t)
        cleaned.append(t)
    if len(cleaned) > MAX_TERMS:
        sys.exit("Error: at most {} key terms per request (got {}).".format(MAX_TERMS, len(cleaned)))
    return cleaned


def fmt_time(seconds, sep):
    ms = int(round(max(0.0, float(seconds)) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "{:02d}:{:02d}:{:02d}{}{:03d}".format(h, m, s, sep, ms)


def build_cues(words, max_chars=42, max_secs=6.0, gap=0.8):
    """Group word timings into subtitle cues at pauses, length or duration limits."""
    cues, cur = [], []
    for w in words:
        text = (w.get("word") or w.get("text") or "").strip()
        if not text or w.get("start") is None or w.get("end") is None:
            continue
        if cur:
            line = " ".join(x[0] for x in cur) + " " + text
            if (w["start"] - cur[-1][2] > gap or len(line) > max_chars
                    or w["end"] - cur[0][1] > max_secs or cur[-1][0][-1:] in ".!?"):
                cues.append(cur)
                cur = []
        cur.append((text, float(w["start"]), float(w["end"])))
    if cur:
        cues.append(cur)
    return [(c[0][1], max(c[0][1], c[-1][2]), " ".join(x[0] for x in c)) for c in cues]


def write_subtitles(path, words):
    cues = build_cues(words)
    vtt = path.lower().endswith(".vtt")
    lines = ["WEBVTT", ""] if vtt else []
    for i, (start, end, text) in enumerate(cues, 1):
        if not vtt:
            lines.append(str(i))
        sep = "." if vtt else ","
        lines.append("{} --> {}".format(fmt_time(start, sep), fmt_time(end, sep)))
        lines.extend([text, ""])
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return len(cues)


def main():
    p = argparse.ArgumentParser(description="Transcribe audio via the Khaya AI ASR API.")
    p.add_argument("audio_file", help="Path to an MP3, WAV, FLAC, OGG or M4A file (max 25 MB)")
    p.add_argument("--language", "-l", required=True,
                   help="ISO 639-3 code of the spoken language (e.g. twi, ewe, gaa). "
                        "Run list_languages.py for the full list.")
    p.add_argument("--model", "-m",
                   help="Model name, e.g. birim-asr (default: let the API choose)")
    p.add_argument("--timestamps", "-t", choices=["word", "segment"],
                   help="Include word- or segment-level timings (prefer word; see SKILL.md)")
    p.add_argument("--key-term", action="append", metavar="TERM",
                   help="Name or term likely in the audio, to help recognition (repeatable)")
    p.add_argument("--key-terms-file", metavar="FILE",
                   help="Key terms file: one term per line, or a JSON list")
    p.add_argument("--subtitles", metavar="FILE.srt|FILE.vtt",
                   help="Also write SRT/VTT subtitles built from word timings (implies --timestamps word)")
    p.add_argument("--content-type", help="Override the Content-Type sent (e.g. audio/mpeg)")
    p.add_argument("--json", action="store_true", dest="as_json",
                   help="Output the full JSON response instead of just the text")
    p.add_argument("--output", "-o", help="Write result to this file instead of stdout")
    p.add_argument("--api-key", help="Khaya AI API key (overrides KHAYA_API_KEY)")
    p.add_argument("--timeout", type=int, default=600,
                   help="Request timeout in seconds (default 600; long audio takes time)")
    args = p.parse_args()

    if not os.path.isfile(args.audio_file):
        sys.exit("Error: file not found: {}".format(args.audio_file))
    ext = os.path.splitext(args.audio_file)[1].lower()
    content_type = args.content_type or CONTENT_TYPES.get(ext)
    if not content_type:
        sys.exit("Error: unsupported audio extension '{}'. Supported: MP3, WAV, FLAC, OGG, M4A. "
                 "Convert first, e.g.: ffmpeg -i input{} -ac 1 -ar 16000 output.wav".format(ext, ext))
    size = os.path.getsize(args.audio_file)
    if size == 0:
        sys.exit("Error: {} is empty.".format(args.audio_file))
    if size > MAX_BYTES:
        sys.exit("Error: {} is {:.1f} MB; the API accepts at most 25 MB per request.\n"
                 "Split it into parts and transcribe each, e.g. 10-minute 16 kHz mono WAV parts:\n"
                 "  ffmpeg -i \"{}\" -ac 1 -ar 16000 -f segment -segment_time 600 part_%03d.wav".format(
                     args.audio_file, size / 1048576.0, args.audio_file))

    terms = load_key_terms(args)
    timestamps = args.timestamps
    if args.subtitles:
        timestamps = "word"
    if timestamps == "segment":
        print("Note: segment timestamps currently come back as 0.0; use --timestamps word "
              "(or --subtitles) for usable timings.", file=sys.stderr)

    _khaya.check_output_path(args.output)
    _khaya.check_output_path(args.subtitles)
    key = _khaya.get_api_key(args.api_key)
    params = [("language", args.language)]
    if timestamps:
        params.append(("timestamps", timestamps))
    if args.model and not _khaya.is_default_model(args.model):
        params.append(("model", args.model))
    params.extend(("terms", t) for t in terms)

    with open(args.audio_file, "rb") as f:
        audio = f.read()
    result, _ = _khaya.call_or_exit(_khaya.request_json, "POST", "/asr/v1/transcribe", key=key,
                                    params=params, data=audio, content_type=content_type,
                                    timeout=args.timeout)
    _khaya.print_warnings(result.get("warnings") if isinstance(result, dict) else None)

    if args.subtitles:
        words = ((result.get("timings") or {}).get("words")) or []
        if not words:
            print("Warning: no word timings in the response; subtitles not written.", file=sys.stderr)
        else:
            n = write_subtitles(args.subtitles, words)
            print("Saved {} subtitle cues to {}".format(n, args.subtitles), file=sys.stderr)

    out = json.dumps(result, ensure_ascii=False, indent=2) if args.as_json else result.get("text", "")
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(out)
        print("Saved transcription to {}".format(args.output))
    else:
        print(out)


if __name__ == "__main__":
    main()
