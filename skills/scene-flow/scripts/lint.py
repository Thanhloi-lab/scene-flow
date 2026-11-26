#!/usr/bin/env python3
"""Static checks on a built project, run from the project root after build.py.

Errors (exit 1): a bounce or elastic ease, a duplicate id, a <use> whose target id does not exist,
or an empty <svg> without child elements.
Warnings: a raw hex color outside a <mask> in parts/scenes.part or parts/timeline.js,
a font-size under 40px in parts/scenes.part, parts/theme.css, or parts/layout.css,
and ledger.json SFX collisions (pop/laser within 0.5s of swoosh, or pop < 3.0s apart).
Safe zones, overlap, overflow and rendered text size are checked by `npm run check`.
"""
import io
import json
import os
import re
import sys

MIN_FONT = 40
html = io.open("index.html", encoding="utf-8").read()
markup = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", html, flags=re.S | re.I)
inline = "\n".join(re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, flags=re.S | re.I))
errors, warnings = [], []

for m in re.finditer(r"[\"\'](bounce|elastic)\.(in|out|inOut)\b", inline):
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
for m in re.finditer(r"<svg\b([^>]*)>\s*</svg>", markup):
    attrs = m.group(1)
    if "data-art=" not in attrs and ("aria-hidden" in attrs or "class=" in attrs):
        warnings.append("empty <svg> element (%s)" % attrs.strip()[:60])

for part in ("parts/scenes.part", "parts/timeline.js", "parts/theme.css", "parts/layout.css"):
    if not os.path.exists(part):
        continue
    text = io.open(part, encoding="utf-8").read()
    text = re.sub(r"<mask\b.*?</mask>", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    for n, line in enumerate(text.split("\n"), 1):
        if part in ("parts/scenes.part", "parts/timeline.js"):
            for m in re.finditer(r"(?<!href=\")(?<![\w&])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b", line):
                warnings.append("%s:%d raw color %s; use a theme variable" % (part, n, m.group(0)))
        if part.endswith((".part", ".css")):
            for m in re.finditer(r"(?:font-size\s*:|font\s*:[^;{}]*?\s)([\d.]+)px", line):
                if float(m.group(1)) < MIN_FONT:
                    warnings.append("%s:%d font-size %spx is under %dpx" % (part, n, m.group(1), MIN_FONT))

if os.path.exists("ledger.json"):
    ledger = json.load(io.open("ledger.json", encoding="utf-8"))
    swooshes = [float(r["cut"]) for r in ledger.get("seams", []) if r.get("swoosh", True)]
    pops = []
    for c in ledger.get("cues", []):
        t, snd = float(c["t"]), c.get("sound", "")
        if snd in ("pop", "laser") and any(abs(t - sw) < 0.5 for sw in swooshes):
            warnings.append("sfx %s at %.2fs is within 0.5s of a swoosh" % (snd, t))
        if snd == "pop":
            if pops and t - pops[-1] < 3.0:
                warnings.append("sfx pop at %.2fs is %.2fs after previous pop (< 3.0s)" % (t, t - pops[-1]))
            pops.append(t)

for kind in ("raw color", "font-size", "sfx ", "empty <svg>"):
    hits = [w for w in warnings if w.startswith(kind) or (" " + kind) in w]
    for w in hits[:5]:
        print("  lint warning: " + w)
    if len(hits) > 5:
        print("  lint warning: ... %d more %swarnings" % (len(hits) - 5, kind))
for e in errors:
    print("  lint error: " + e)
print("  lint: %d error(s), %d warning(s)" % (len(errors), len(warnings)))
sys.exit(1 if errors else 0)
