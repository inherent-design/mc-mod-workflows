"""Check inline local Markdown links without reading outside the repository.

Adapted from inherent-design/reform tools/check_docs.py at 3200a210.
Copyright 2026 inherent.design contributors. Licensed under Apache-2.0.
"""

from pathlib import Path
import os
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
IGNORED = {".git", ".cache", ".venv", "build", "dist", "node_modules", "__pycache__"}
LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def documents(root):
    for directory, children, files in os.walk(root):
        children[:] = sorted(child for child in children if child not in IGNORED)
        for name in sorted(files):
            if name.endswith(".md"):
                yield Path(directory) / name


def anchors(text):
    result, counts = set(), {}
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        if fenced or not re.match(r"^#{1,6} ", line):
            continue
        title = re.sub(r"^#{1,6} +", "", line).strip().rstrip("#").strip()
        slug = "".join(c for c in title.lower() if c.isalnum() or c in " _-")
        slug = slug.replace(" ", "-")
        count = counts.get(slug, 0)
        counts[slug] = count + 1
        result.add(slug if count == 0 else f"{slug}-{count}")
    return result


def check(root):
    root = root.resolve()
    errors, checked = [], 0
    docs = list(documents(root))
    for source in docs:
        if source.is_symlink() or not source.resolve().is_relative_to(root):
            errors.append(f"{source.relative_to(root)}: document must be an ordinary repository file")
            continue
        for match in LINK.finditer(source.read_text(encoding="utf-8")):
            target = match.group(1).strip().strip("<>")
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc:
                continue
            path = (source.parent / unquote(parsed.path)).resolve() if parsed.path else source
            if not path.is_relative_to(root):
                errors.append(f"{source.relative_to(root)}: destination leaves project: {target}")
                continue
            checked += 1
            if not path.exists():
                errors.append(f"{source.relative_to(root)}: missing destination: {target}")
            elif parsed.fragment and path.suffix == ".md":
                if not path.is_file():
                    errors.append(f"{source.relative_to(root)}: heading target is not a file: {target}")
                elif unquote(parsed.fragment) not in anchors(path.read_text(encoding="utf-8")):
                    errors.append(f"{source.relative_to(root)}: missing heading: {target}")
    return errors, len(docs), checked


def main():
    errors, count, checked = check(ROOT)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Documentation: {count} files, {checked} local links checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
