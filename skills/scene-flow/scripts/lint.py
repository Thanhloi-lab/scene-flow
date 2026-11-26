#!/usr/bin/env python3
"""Static checks on a built project, run from the project root after build.py.

Errors (exit 1): a bounce or elastic ease, a duplicate id, a <use> whose target id does not exist.
Warnings: a raw hex color outside a <mask> in parts/scenes.part or parts/timeline.js, and a
font-size under 40px written in parts/scenes.part.
Safe zones, overlap, overflow and rendered text size are checked by `npm run check`.
"""
import io
import os
import re
import sys

MIN_FONT = 40
html = io.open("index.html", encoding="utf-8").read()
markup = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", html, flags=re.S | re.I)
inline = "\n".join(re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, flags=re.S | re.I))
errors, warnings = [], []

for m in re.finditer(r"[\"'](bounce|elastic)\.(in|out|inOut)\b", inline):
    errors.append("banned ease %s.%s (motion-doctrine)" % m.groups())
ids = re.findall(r"\sid=\"([^\"]+)\"", markup)
seen = set()
for i in ids:
    if i in seen:
        errors.append("duplicate id %s" % i)
    seen.add(i)
for ref in sorted(set(re.findall(r"<use\b[^>]*?\b(?:xlink:)?href=\"#([^\"]+)\"", markup))):
    if ref not in seen:
        errors.append("<use> target #%s does not exist" % ref)

for part in ("parts/scenes.part", "parts/timeline.js"):
    if not os.path.exists(part):
        continue
    text = io.open(part, encoding="utf-8").read()
    text = re.sub(r"<mask\b.*?</mask>", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)   # mask luminance, not a color
    for n, line in enumerate(text.split("\n"), 1):
        for m in re.finditer(r"(?<!href=\")(?<![\w&])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b", line):
            warnings.append("%s:%d raw color %s; use a theme variable" % (part, n, m.group(0)))
        if part.endswith(".part"):
            for m in re.finditer(r"font-size\s*:\s*([\d.]+)px", line):
                if float(m.group(1)) < MIN_FONT:
                    warnings.append("%s:%d font-size %spx is under %dpx" % (part, n, m.group(1), MIN_FONT))

for kind in ("raw color", "font-size"):
    hits = [w for w in warnings if kind in w]
    for w in hits[:5]:
        print("  lint warning: " + w)
    if len(hits) > 5:
        print("  lint warning: ... %d more %s warnings" % (len(hits) - 5, kind))
for e in errors:
    print("  lint error: " + e)
print("  lint: %d error(s), %d warning(s)" % (len(errors), len(warnings)))
sys.exit(1 if errors else 0)
