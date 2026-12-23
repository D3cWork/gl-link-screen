#!/usr/bin/env python3
"""The screen's words: every `tr("…")` and `n_("…")` in glscreen/, against each language's
glscreen/locales/<lang>.json.

  tools/strings.py            what's missing or unused in each language; exit 1 if anything is
  tools/strings.py --keys     every key, one per line, for translating
  tools/strings.py --audit    string literals that look like words but aren't marked

A translation keeps its key's format specifiers (%@, %lld, %1$@…), in any order. English is
the keys themselves; en.json holds only English's plural forms ("%lld bytes").
"""

import ast
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "glscreen")
LOCALES = os.path.join(SRC, "locales")
LANGUAGES = ("zh-Hans", "zh-Hant", "ja", "es", "fr")
SPEC = re.compile(r"%(?:\d+\$)?(?:lld|ld|d|@)")


def sources():
    for d, _, files in os.walk(SRC):
        for f in sorted(files):
            if f.endswith(".py"):
                yield os.path.join(d, f)


def keys():
    """{key: [where]} for every literal marked with tr() or n_()."""
    out = {}
    for path in sources():
        tree = ast.parse(open(path, encoding="utf-8").read(), path)
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id in ("tr", "n_") and node.args
                    and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                out.setdefault(node.args[0].value, []).append(
                    f"{os.path.relpath(path, ROOT)}:{node.lineno}")
    return out


def specs(s):
    return sorted(re.sub(r"\d+\$", "", m) for m in SPEC.findall(s))


def audit():
    """Literals with a capital and a space or a full stop, outside tr()/n_(), docstrings and
    dict keys: candidates for words that aren't marked."""
    for path in sources():
        if path.endswith("words.py"):
            continue
        tree = ast.parse(open(path, encoding="utf-8").read(), path)
        marked = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("tr", "n_", "print"):
                for a in ast.walk(node):
                    marked.add(id(a))
            if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Module)) and ast.get_docstring(node):
                marked.add(id(node.body[0].value))
            if isinstance(node, ast.Dict):
                for k in node.keys:
                    if k is not None:
                        marked.add(id(k))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in marked:
                v = node.value
                if re.search(r"[A-Z][a-z]+", v) and (" " in v or v.endswith((".", "…", "?"))) \
                        and not v.startswith(("/", "%", "http")):
                    print(f"{os.path.relpath(path, ROOT)}:{node.lineno}: {v!r}")


def main():
    if "--audit" in sys.argv:
        audit()
        return 0
    used = keys()
    if "--keys" in sys.argv:
        for k in sorted(used):
            print(json.dumps(k, ensure_ascii=False))
        return 0
    bad = 0
    for lang in LANGUAGES:
        path = os.path.join(LOCALES, f"{lang}.json")
        try:
            table = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"{lang}: {e}")
            bad += 1
            continue
        missing = [k for k in used if k not in table]
        unused = [k for k in table if k not in used]
        en = json.load(open(os.path.join(LOCALES, "en.json"), encoding="utf-8"))
        unused += [k for k in en if k not in used and lang == LANGUAGES[0]]
        for k in missing:
            print(f"{lang}: missing {k!r} ({used[k][0]})")
        for k in unused:
            print(f"{lang}: unused {k!r}")
        for k, v in table.items():
            for form in (v.values() if isinstance(v, dict) else [v]):
                if specs(form) != specs(k):
                    print(f"{lang}: {k!r} → {form!r}: the specifiers differ")
                    bad += 1
        bad += len(missing) + len(unused)
    if not bad:
        print(f"{len(used)} strings, translated in every language.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
