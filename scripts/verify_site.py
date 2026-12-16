#!/usr/bin/env python3
"""Integrity and smoke checks for the site.

Run from anywhere:

    python3 scripts/verify_site.py

Checks, in order:

1. Every local href/src/srcset target in every .html file across the repo
   root and mission-planner-website/ exists on disk. External URLs
   (http/https/mailto/data), bare fragments and empty placeholders such as
   id="lightbox-img" are skipped.
2. DOMAIN.md's relative-path rule: no root-absolute src="/, href="/,
   srcset="/, content="/ in HTML and no url(/ in CSS.
3. assets/promise-grace-research-cv.pdf exists, is non-empty and starts
   with %PDF-.
4. search-index.json parses as non-empty JSON.
5. Every .js file across root and mission-planner-website/ passes
   node --check (skipped with a note when node is not on PATH).

Prints a pass/fail summary and exits non-zero on any defect.
"""

import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCAN_DIRS = [ROOT, os.path.join(ROOT, "mission-planner-website")]

ATTR_RE = re.compile(r'\b(src|href|srcset|content)\s*=\s*(["\'])(.*?)\2', re.S)
SKIP_PREFIXES = ("http://", "https://", "mailto:", "tel:", "data:", "javascript:")
ABS_PATTERNS = [
    (re.compile(r'\bsrc\s*=\s*(["\'])/'), 'src="/'),
    (re.compile(r'\bhref\s*=\s*(["\'])/'), 'href="/'),
    (re.compile(r'\bsrcset\s*=\s*(["\'])/'), 'srcset="/'),
    (re.compile(r'\bcontent\s*=\s*(["\'])/'), 'content="/'),
]
CSS_ABS_RE = re.compile(r'url\(\s*(["\']?)/')

failures = []
counts = {"html": 0, "links": 0, "css": 0, "js": 0, "js_skipped": 0}


def fail(msg):
    failures.append(msg)
    print(f"FAIL  {msg}")


def rel(path):
    return os.path.relpath(path, ROOT)


def iter_files(ext):
    seen = set()
    for base in SCAN_DIRS:
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            if name.endswith(ext):
                path = os.path.join(base, name)
                if os.path.isfile(path) and path not in seen:
                    seen.add(path)
                    yield path


def html_files():
    return iter_files(".html")


def css_files():
    return iter_files(".css")


def js_files():
    return iter_files(".js")


PATHLIKE_RE = re.compile(
    r'\.(jpe?g|png|webp|gif|svg|pdf|ico|css|js|json|mp3|wav|txt|xml|html?)$',
    re.I)


def is_local(value):
    v = value.strip()
    if not v:
        return False
    if v.startswith(SKIP_PREFIXES):
        return False
    if v.startswith("#"):
        return False
    return True


def looks_like_path(value):
    # meta content= carries prose (viewport, descriptions, og:type) as well as
    # occasional URL values such as og:image. Only values that plausibly point
    # at a file should be checked for existence.
    v = value.strip()
    return " " not in v and ("/" in v or bool(PATHLIKE_RE.search(v)))


def check_target(html_path, attr, raw):
    # Strip query and fragment before resolving on disk.
    target = raw.split("#", 1)[0].split("?", 1)[0]
    if not target:
        return
    resolved = os.path.normpath(os.path.join(os.path.dirname(html_path), target))
    counts["links"] += 1
    if not os.path.exists(resolved):
        fail(f"{rel(html_path)}: {attr} target missing on disk: {raw}")


def check_html():
    for path in html_files():
        counts["html"] += 1
        text = open(path, encoding="utf-8").read()

        for pattern, label in ABS_PATTERNS:
            for m in pattern.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                fail(f"{rel(path)}:{line}: root-absolute {label} violates "
                     "DOMAIN.md relative-path rule")

        for m in ATTR_RE.finditer(text):
            attr, _quote, value = m.groups()
            if attr == "content" and not looks_like_path(value):
                continue
            if attr == "srcset":
                for entry in value.split(","):
                    candidate = entry.strip().split()
                    if candidate and is_local(candidate[0]):
                        check_target(path, attr, candidate[0])
            elif is_local(value):
                check_target(path, attr, value)


def check_css():
    for path in css_files():
        counts["css"] += 1
        text = open(path, encoding="utf-8").read()
        for m in CSS_ABS_RE.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            fail(f"{rel(path)}:{line}: url(/...) violates DOMAIN.md "
                 "relative-path rule")


def check_cv():
    pdf = os.path.join(ROOT, "assets", "promise-grace-research-cv.pdf")
    if not os.path.exists(pdf):
        fail("assets/promise-grace-research-cv.pdf is missing")
        return
    with open(pdf, "rb") as fh:
        head = fh.read(5)
    if os.path.getsize(pdf) == 0:
        fail("assets/promise-grace-research-cv.pdf is empty")
    elif not head.startswith(b"%PDF-"):
        fail("assets/promise-grace-research-cv.pdf does not start with %PDF-")


def check_search_index():
    path = os.path.join(ROOT, "search-index.json")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"search-index.json does not parse: {exc}")
        return 0
    if not data:
        fail("search-index.json is empty")
        return 0
    return len(data)


def check_js():
    node = shutil.which("node")
    files = list(js_files())
    if node is None:
        counts["js_skipped"] = len(files)
        print(f"note: node not on PATH, skipped --check on {len(files)} js files")
        return
    for path in files:
        counts["js"] += 1
        proc = subprocess.run([node, "--check", path],
                              capture_output=True, text=True)
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip().splitlines()
            fail(f"{rel(path)}: node --check failed: "
                 f"{detail[-1] if detail else 'syntax error'}")


def main():
    check_html()
    check_css()
    check_cv()
    index_entries = check_search_index()
    check_js()

    print()
    print("=" * 56)
    print(f"html files scanned : {counts['html']}")
    print(f"local links/assets : {counts['links']} checked")
    print(f"css files scanned  : {counts['css']}")
    if counts["js_skipped"]:
        print(f"js files checked   : {counts['js']} ({counts['js_skipped']} skipped; node not on PATH)")
    else:
        print(f"js files checked   : {counts['js']} (all passed node --check)")
    print(f"search index       : {index_entries} entries")
    print("=" * 56)

    if failures:
        print(f"RESULT: FAIL ({len(failures)} defect(s))")
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
