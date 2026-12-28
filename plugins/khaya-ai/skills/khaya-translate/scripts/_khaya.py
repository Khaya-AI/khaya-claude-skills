"""Shared helpers for the Khaya AI skill scripts (Python standard library only).

This file is identical in every Khaya skill's scripts/ directory so that each
skill works on its own. Edit all copies together (build_skill_packages.sh
refuses to build if they differ).
"""
import json
import os
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = os.environ.get("KHAYA_BASE_URL", "https://api.khaya.ai").rstrip("/")
KEYS_URL = "https://app.khaya.ai/api-keys"
APP_URL = "https://app.khaya.ai"
DOCS_URL = "https://docs.khaya.ai"
USER_AGENT = "khaya-claude-skills/2.0.0"

RETRY_STATUSES = (429, 500, 502, 503, 504)
MAX_RETRIES = 3
MAX_RETRY_AFTER = 60  # seconds


class ApiError(Exception):
    """An HTTP error from the Khaya API, already formatted for people."""

    def __init__(self, status, code, message):
        Exception.__init__(self, message)
        self.status = status
        self.code = code


def get_api_key(cli_key=None, required=True):
    key = (cli_key or os.environ.get("KHAYA_API_KEY") or "").strip()
    if not key and required:
        sys.exit(
            "Error: no API key found. Set the KHAYA_API_KEY environment variable or pass "
            "--api-key.\nSign up at {} (free Developer plan) and create a key at {}".format(
                APP_URL, KEYS_URL)
        )
    return key or None


def check_output_path(path):
    """Exit before the API call if the output file cannot be written."""
    if not path:
        return
    folder = os.path.dirname(os.path.abspath(path))
    if not os.path.isdir(folder):
        sys.exit("Error: output folder does not exist: {}".format(folder))
    if os.path.isdir(path):
        sys.exit("Error: output path is a folder: {}".format(path))
    target = path if os.path.exists(path) else folder
    if not os.access(target, os.W_OK):
        sys.exit("Error: no permission to write to: {}".format(target))


def is_default_model(name):
    """True when the user asked for the API's own default (send no model field)."""
    return name is None or name.strip().lower() in ("", "standard", "default", "none", "legacy")


def _request_id(headers):
    if headers is None:
        return None
    for name in ("X-Khaya-Request-Id", "X-Request-Id", "X-Correlation-Id"):
        value = headers.get(name)
        if value:
            return value
    return None


def _collect_urls(obj):
    """Return (key, url) pairs for any *url / *link fields in an error body."""
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str) and v.startswith("http") and ("url" in k.lower() or "link" in k.lower()):
                found.append((k, v))
            elif isinstance(v, (dict, list)):
                found.extend(_collect_urls(v))
    elif isinstance(obj, list):
        for item in obj:
            found.extend(_collect_urls(item))
    return found


def parse_error(status, body_bytes):
    """Normalise the API's error shapes to (code, message, details, raw_dict).

    Shapes seen: {"error": {"code", "message", "details"}},
    {"detail": {"error": "CODE", "message", "details", ...}} and {"detail": "CODE"}.
    """
    text = body_bytes.decode("utf-8", "replace") if isinstance(body_bytes, bytes) else (body_bytes or "")
    try:
        data = json.loads(text)
    except ValueError:
        return None, text.strip()[:500], [], None
    code, message, details, raw = None, None, [], data
    if isinstance(data, dict) and isinstance(data.get("error"), dict):
        err = data["error"]
        code, message, details, raw = err.get("code"), err.get("message"), err.get("details"), err
    elif isinstance(data, dict) and "detail" in data:
        det = data["detail"]
        if isinstance(det, str):
            code = det
        elif isinstance(det, dict):
            code = det.get("error") or det.get("code")
            message, details, raw = det.get("message"), det.get("details"), det
        elif isinstance(det, list):  # framework-style validation list
            code = "VALIDATION_FAILED"
            details = [{"code": d.get("type"), "target": ".".join(str(x) for x in d.get("loc", [])),
                        "message": d.get("msg")} for d in det if isinstance(d, dict)]
    elif isinstance(data, str):
        message = data
    return code, message, details or [], raw


def format_error(status, body_bytes, headers=None):
    code, message, details, raw = parse_error(status, body_bytes)
    lines = ["API error {}{}{}".format(
        status, " - " + str(code) if code else "", ": " + message if message else "")]
    for d in details:
        if isinstance(d, dict):
            target = " [{}]".format(d.get("target")) if d.get("target") else ""
            lines.append("  - {}{}: {}".format(d.get("code"), target, d.get("message")))
        else:
            lines.append("  - {}".format(d))

    detail_codes = {d.get("code") for d in details if isinstance(d, dict)}
    hint = None
    if status == 401 or code in ("INVALID_API_KEY", "NOT_AUTHENTICATED"):
        hint = ("Your API key is missing, invalid or revoked. Create a key at {} and set it as "
                "KHAYA_API_KEY.".format(KEYS_URL))
    elif status == 402:
        hint = "Your credit balance is too low for this request. Top up at {} and try again.".format(APP_URL)
    elif status == 403 and code == "SUBSCRIPTION_PAYMENT_REQUIRED":
        hint = "Your subscription needs a payment before the API can be used. See the billing link above or {}.".format(APP_URL)
    elif status == 403 and raw is None:
        hint = ("This 403 did not come from the Khaya API. If you are in a sandbox (e.g. Cowork), "
                "allow api.khaya.ai in its network allowlist.")
    elif status == 413:
        hint = "The request is too large. Split the input into smaller parts and send them one at a time."
    elif status == 415:
        hint = "Unsupported media type. Send MP3, WAV, FLAC, OGG or M4A audio with a matching Content-Type."
    elif status == 429:
        hint = "Rate limit reached and retries ran out. Wait a minute and try again."
    elif "UNSUPPORTED_LANGUAGE_PAIR" in detail_codes:
        hint = "Try the any-to-any model (--model pra-mt) or list languages with list_languages.py."
    elif "INVALID_SPEAKER" in detail_codes:
        hint = "Voices depend on model and language. List them with: python scripts/list_voices.py --language <code>"
    elif "UNSUPPORTED_MODEL" in detail_codes:
        hint = "List available models with the --models option of the list script."
    elif status >= 500:
        hint = "Server error after retries. Try again later; contact subscriptions@khaya.ai if it persists."

    for key, url in _collect_urls(raw):
        lines.append("  {}: {}".format(key, url))
    if hint:
        lines.append(hint)
    rid = _request_id(headers)
    if rid:
        lines.append("Request ID: {}".format(rid))
    return "\n".join(lines), code


def _sleep_for_retry(attempt, headers):
    wait = None
    if headers is not None and headers.get("Retry-After"):
        try:
            wait = float(headers.get("Retry-After"))
        except ValueError:
            wait = None
    if wait is None:
        wait = (2 ** attempt) + random.uniform(0, 0.5)
    time.sleep(max(0.0, min(wait, MAX_RETRY_AFTER)))


def request(method, path, key=None, params=None, json_body=None, data=None,
            content_type=None, timeout=120, accept="application/json"):
    """Send a request to the Khaya API and return (body_bytes, response_headers).

    Retries 429 and 5xx with backoff (honouring Retry-After). Raises ApiError
    with a readable message for any other failure; exits on network errors.
    """
    url = BASE_URL + path
    if params:
        url += "?" + urllib.parse.urlencode(params, doseq=True)
    headers = {"User-Agent": USER_AGENT, "Accept": accept}
    if key:
        headers["Authorization"] = "Bearer " + key
    if json_body is not None:
        data = json.dumps(json_body, ensure_ascii=False).encode("utf-8")
        content_type = "application/json"
    if content_type:
        headers["Content-Type"] = content_type

    attempt = 0
    while True:
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read(), resp.headers
        except urllib.error.HTTPError as e:
            body = e.read()
            if e.code in RETRY_STATUSES and attempt < MAX_RETRIES:
                attempt += 1
                print("Got HTTP {}; retrying ({}/{})...".format(e.code, attempt, MAX_RETRIES), file=sys.stderr)
                _sleep_for_retry(attempt, e.headers)
                continue
            message, code = format_error(e.code, body, e.headers)
            raise ApiError(e.code, code, message)
        except urllib.error.URLError as e:
            sys.exit("Network error reaching {}: {}\nIf you are in a sandbox (e.g. Cowork), allow "
                     "api.khaya.ai in its network allowlist.".format(BASE_URL, e.reason))
        except (TimeoutError, OSError) as e:  # socket timeout while reading
            sys.exit("Network error talking to {}: {} (try a larger --timeout)".format(BASE_URL, e))


def request_json(method, path, **kwargs):
    body, headers = request(method, path, **kwargs)
    try:
        return json.loads(body.decode("utf-8")), headers
    except ValueError:
        sys.exit("Unexpected non-JSON response from {}{}: {}".format(
            BASE_URL, path, body[:300].decode("utf-8", "replace")))


def call_or_exit(fn, *args, **kwargs):
    """Run fn and turn an ApiError into a clean exit (no traceback)."""
    try:
        return fn(*args, **kwargs)
    except ApiError as e:
        sys.exit(str(e))


def print_models(service, key):
    """Print the models available to this key for a service (translate, tts, asr)."""
    if not key:
        sys.exit("Listing models needs an API key (set KHAYA_API_KEY). Create one at {}".format(KEYS_URL))
    data, _ = call_or_exit(request_json, "GET", "/{}/v1/models".format(service), key=key)
    models = data.get("models", []) if isinstance(data, dict) else data
    default = data.get("default") if isinstance(data, dict) else None
    for m in models:
        name = m.get("name") if isinstance(m, dict) else m
        print("{}{}".format(name, "  (API default)" if name == default else ""))
    if default is None:
        print("(no API default model: requests without a model field use the standard models)")


def print_warnings(warnings):
    for w in warnings or []:
        if isinstance(w, dict):
            w = w.get("message") or w.get("code") or json.dumps(w, ensure_ascii=False)
        print("Warning: {}".format(w), file=sys.stderr)
