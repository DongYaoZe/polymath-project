#!/usr/bin/env python3
"""Create a Markdown note/blog stub using the repository front-matter contract."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def slugify(text: str) -> str:
    ascii_slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if ascii_slug:
        return ascii_slug
    return "entry-" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:10]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("collection", choices=["notes", "blog"])
    parser.add_argument("title")
    parser.add_argument("--slug")
    args = parser.parse_args()
    slug = args.slug or slugify(args.title)
    path = ROOT / "content" / args.collection / f"{slug}.md"
    if path.exists():
        raise SystemExit(f"refusing to overwrite {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded_title = json.dumps(args.title, ensure_ascii=False)
    text = f"""+++
title = {encoded_title}
published = "{date.today().isoformat()}"
summary = ""
tags = []
courses = []
draft = true
+++

# {args.title}

Write here.
"""
    path.write_text(text, encoding="utf-8")
    print(path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
