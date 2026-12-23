"""The screen's words, in the language picked in GL's web UI (uci `oui-httpd.main.lang`), as
GL's own screen follows it.

Two tables, one format: an object from each English text to the language's, a string or
plural forms (`{"one": …, "other": …}`), with Apple's format specifiers (`%@`, `%lld`, `%1$@`,
`%%`), as the apps' String Catalogs and the extensions' `locales/` have them.

- **The screen's own**, `locales/<lang>.json` beside this file: `tr("Turn Off %@?", ssid)`.
- **gllinkd's**, from the gllinkd it talks to (`GET /v1/words/<lang>`, gllinkd 0.60.0): what
  gllinkd sends as `words` (`{"key", "args"}`: refusals, alerts, Health issues) is worded with
  `say()`, the same way gllinkd words a push (gllink_core::text). An older gllinkd has no such
  table, and its words stay English.

English is the keys themselves, so a missing word shows in English.
"""

import json
import os
import subprocess
import threading

HERE = os.path.dirname(__file__)
LOCALES = os.path.join(HERE, "locales")
LANGUAGES = ("en", "zh-Hans", "zh-Hant", "ja", "es", "fr")

_lock = threading.Lock()
_lang = "en"
_own = {}
_router = {}
_generation = 0


def language(code):
    """One of the screen's languages for GL's code ("zh-cn", "zh-tw", "ja", "de"…), English for
    any other. The same as gllinkd's `text::language`."""
    lower = (code or "").replace("_", "-").lower()
    if lower.startswith("zh"):
        traditional = "hant" in lower or lower.endswith(("-tw", "-hk", "-mo"))
        return "zh-Hant" if traditional else "zh-Hans"
    first = lower.split("-")[0]
    return first if first in ("ja", "es", "fr") else "en"


def gl_language():
    """The language GL's web UI is in; `GLSCREEN_LANG` overrides it (the lab, previews)."""
    if os.environ.get("GLSCREEN_LANG"):
        return language(os.environ["GLSCREEN_LANG"])
    try:
        out = subprocess.run(["uci", "-q", "get", "oui-httpd.main.lang"], capture_output=True,
                             text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return current()
    return language(out.strip())


def current():
    return _lang


def generation():
    """Changes whenever the words do: what's painted with the old ones is painted again."""
    return _generation


def has_router_words():
    return bool(_router)


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            words = json.load(f)
        return words if isinstance(words, dict) else {}
    except (OSError, ValueError):
        return {}


def use(lang, client=None):
    """Speak `lang`: the screen's own words from its locales, gllinkd's from `client`."""
    global _lang, _own, _router, _generation
    # English is the keys, but for English's plural forms (en.json).
    own = _read(os.path.join(LOCALES, f"{lang}.json"))
    router = {}
    if client is not None:
        try:
            got = client.get(f"/v1/words/{lang}") or {}
            router = got.get("words") or {}
        except Exception:  # an older gllinkd (404), or none yet: English
            router = {}
    with _lock:
        _lang, _own, _router = lang, own, router
        _generation += 1


def plural_form(lang, n):
    """CLDR's category for the languages the screen has."""
    if lang.startswith(("zh", "ja")):
        return "other"
    if lang.startswith("fr"):
        return "one" if n in (0, 1) else "other"
    return "one" if n == 1 else "other"


def _template(table, key, count, lang):
    v = table.get(key)
    if isinstance(v, dict):
        return v.get(plural_form(lang, count or 0)) or v.get("other") or key
    return v if isinstance(v, str) else key


def format(template, args):
    """Fills `%@` and `%lld` (`%d`, `%ld`) in order, `%2$@` by position, `%%` as a percent sign.
    The values are already words."""
    out, nxt, i, n = [], 0, 0, len(template)
    while i < n:
        c = template[i]
        if c != "%":
            out.append(c)
            i += 1
            continue
        i += 1
        if template.startswith("%", i):
            out.append("%")
            i += 1
            continue
        j = i
        while j < n and template[j].isdigit():
            j += 1
        pos = None
        if j > i and template.startswith("$", j):
            pos, i = int(template[i:j]), j + 1
        spec = next((s for s in ("lld", "ld", "d", "@") if template.startswith(s, i)), None)
        if spec is None:
            out.append("%")
            continue
        i += len(spec)
        if pos is not None:
            k = pos - 1
        else:
            k, nxt = nxt, nxt + 1
        out.append(args[k] if 0 <= k < len(args) else "")
    return "".join(out)


def _count(args):
    return next((a for a in args if isinstance(a, int) and not isinstance(a, bool)), None)


def n_(key):
    """Marks a text that's worded where it's shown (a page's title, a label in a table), for
    `tools/strings.py`; it's the English, as it is."""
    return key


def tr(key, *args):
    """The screen's own `key` in its language, with `args` filled (a number picks the plural
    form): `tr("%lld of %lld services running", 3, 4)`."""
    with _lock:
        lang, table = _lang, _own
    template = _template(table, key, _count(args), lang)
    return format(template, [str(a) for a in args])


def say(text, fallback=""):
    """What gllinkd sent as words, `{"key", "args"}`, in the screen's language; `fallback`
    (gllinkd's English beside it) when there are none."""
    if not isinstance(text, dict) or not isinstance(text.get("key"), str):
        return fallback
    with _lock:
        lang, table = _lang, _router
    return _render(text, lang, table)


def _render(text, lang, table):
    raw = text.get("args") or []
    args = []
    for a in raw:
        if isinstance(a, dict):
            args.append(_render(a, lang, table))
        else:
            args.append(str(a))
    key = text["key"]
    cjk = lang.startswith(("zh", "ja"))
    if key == "@list":
        return ("、" if cjk else ", ").join(args)
    if key == "@sentence":
        s = args[0] if args else ""
        if cjk:
            return s + "。"
        return s[:1].upper() + s[1:] + "." if s else ""
    return format(_template(table, key, _count(raw), lang), args)


def rw(key):
    """A text gllinkd sends as its English alone, a key of its catalog (a service's title), in
    the screen's language."""
    return say({"key": key}, key) if key else key


def words_of(obj, field, words_field="words"):
    """`obj[field]` in the screen's language: from `obj[words_field]` where gllinkd sent words
    for it (an alert's `{"title", "body"}`, an issue's text), else as it is."""
    w = obj.get(words_field)
    if isinstance(w, dict) and isinstance(w.get(field), dict):
        return say(w[field], obj.get(field) or "")
    if isinstance(w, dict) and "key" in w:
        return say(w, obj.get(field) or "")
    return obj.get(field) or ""
