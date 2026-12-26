"""Inject per-lesson first slice image into front matter seo.images.

Fixes global params.seo.cover pointing every BlogPosting JSON-LD image to
lesson 47's PNG. Idempotent: rerunning updates existing seo.images block.
"""
import glob
import os
import re
import sys

ROOT = "content/posts"
IMG = re.compile(r"!\[[^\]]*\]\((/[^)\s]+\.(?:webp|png|jpe?g))")
PREFERRED = re.compile(r"!\[[^\]]*\]\((/images/lessons/[^)\s]+\.webp)\)")
BLOCK = re.compile(r"\nseo:\n  images:\n    - \"[^\"]+\"", re.M)

apply = "--apply" in sys.argv
changed = 0
missing = []
for fp in sorted(glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True)):
    txt = open(fp, encoding="utf-8").read()
    if not txt.startswith("---\n"):
        missing.append((fp, "no-front-matter"))
        continue
    end = txt.find("\n---\n", 4)
    if end < 0:
        missing.append((fp, "no-end-marker"))
        continue
    fm, body = txt[4:end], txt[end + 5:]
    m = PREFERRED.search(body) or IMG.search(body)
    if not m:
        missing.append((fp, "no-image"))
        continue
    first = m.group(1)
    if "-sm.webp" in first:
        missing.append((fp, "only-small-image"))
        continue
    new_fm = BLOCK.sub("", fm).rstrip("\n") + '\nseo:\n  images:\n    - "%s"' % first
    if new_fm == fm:
        continue
    changed += 1
    if apply:
        with open(fp, "w", encoding="utf-8", newline="") as f:
            f.write("---\n" + new_fm + "\n---\n" + body)
    if changed <= 5:
        print(os.path.basename(fp), "->", first)

print("CHANGED", changed, "MISSING", len(missing), "apply=", apply)
for fp, why in missing[:20]:
    print("  MISS", fp, why)
