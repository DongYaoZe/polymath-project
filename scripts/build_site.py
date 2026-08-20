#!/usr/bin/env python3
"""Build the Polymath static site with Python's standard library only."""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import tomllib
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
SITE = ROOT / "site"
PUBLIC_GRAPH = ROOT / "data" / "public" / "learning_graph.json"


@dataclass(frozen=True)
class Entry:
    collection: str
    slug: str
    title: str
    published: str
    summary: str
    tags: tuple[str, ...]
    courses: tuple[str, ...]
    body: str

    @property
    def url(self) -> str:
        return f"{self.collection}/{self.slug}/"


def parse_frontmatter(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("+++\n"):
        raise ValueError(f"{path}: expected TOML front matter delimited by +++")
    end = text.find("\n+++\n", 4)
    if end < 0:
        raise ValueError(f"{path}: missing closing +++ front matter delimiter")
    meta = tomllib.loads(text[4:end])
    return meta, text[end + 5 :]


def as_date(value: object) -> str:
    if isinstance(value, (date, datetime)):
        return value.isoformat()[:10]
    return str(value or "").strip()


def load_entries(include_drafts: bool = False) -> list[Entry]:
    entries: list[Entry] = []
    for collection in ("notes", "blog"):
        folder = CONTENT / collection
        for path in sorted(folder.glob("*.md")):
            meta, body = parse_frontmatter(path)
            if bool(meta.get("draft", False)) and not include_drafts:
                continue
            title = str(meta.get("title") or "").strip()
            if not title:
                raise ValueError(f"{path}: title is required")
            published = as_date(meta.get("published"))
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", published):
                raise ValueError(f"{path}: published must be YYYY-MM-DD")
            tags = tuple(str(x).strip() for x in meta.get("tags", []) if str(x).strip())
            courses = tuple(str(x).strip() for x in meta.get("courses", []) if str(x).strip())
            entries.append(Entry(collection, path.stem, title, published, str(meta.get("summary") or "").strip(), tags, courses, body.strip()))
    return sorted(entries, key=lambda e: (e.published, e.title), reverse=True)


def safe_href(raw: str) -> str | None:
    raw = raw.strip()
    parsed = urlparse(raw)
    if parsed.scheme and parsed.scheme not in {"http", "https", "mailto"}:
        return None
    if raw.startswith("//"):
        return None
    return raw


def inline_md(text: str) -> str:
    escaped = html.escape(text, quote=False)

    def link_repl(match: re.Match[str]) -> str:
        label = match.group(1)
        href = html.unescape(match.group(2))
        safe = safe_href(href)
        if safe is None:
            return label
        attrs = ' rel="noopener noreferrer"' if safe.startswith(("http://", "https://")) else ""
        return f'<a href="{html.escape(safe, quote=True)}"{attrs}>{label}</a>'

    escaped = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link_repl, escaped)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", escaped)
    return escaped


def render_markdown(text: str) -> str:
    lines = text.splitlines()
    out: list[str] = []
    paragraph: list[str] = []
    list_kind: str | None = None
    in_code = False
    code_lines: list[str] = []

    def flush_paragraph() -> None:
        nonlocal paragraph
        if paragraph:
            out.append("<p>" + inline_md(" ".join(x.strip() for x in paragraph)) + "</p>")
            paragraph = []

    def close_list() -> None:
        nonlocal list_kind
        if list_kind:
            out.append(f"</{list_kind}>")
            list_kind = None

    for raw in lines + [""]:
        if raw.startswith("```"):
            flush_paragraph(); close_list()
            if in_code:
                out.append("<pre><code>" + html.escape("\n".join(code_lines)) + "</code></pre>")
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_lines.append(raw)
            continue
        if not raw.strip():
            flush_paragraph(); close_list(); continue
        heading = re.match(r"^(#{1,4})\s+(.+)$", raw)
        if heading:
            flush_paragraph(); close_list()
            level = len(heading.group(1))
            out.append(f"<h{level}>{inline_md(heading.group(2))}</h{level}>")
            continue
        bullet = re.match(r"^\s*[-*]\s+(.+)$", raw)
        numbered = re.match(r"^\s*\d+[.)]\s+(.+)$", raw)
        if bullet or numbered:
            flush_paragraph()
            wanted = "ul" if bullet else "ol"
            if list_kind != wanted:
                close_list(); out.append(f"<{wanted}>"); list_kind = wanted
            out.append("<li>" + inline_md((bullet or numbered).group(1)) + "</li>")
            continue
        quote = re.match(r"^>\s?(.*)$", raw)
        if quote:
            flush_paragraph(); close_list()
            out.append("<blockquote>" + inline_md(quote.group(1)) + "</blockquote>")
            continue
        paragraph.append(raw)
    return "\n".join(out)


def page_shell(title: str, body: str, prefix: str = "", description: str = "Polymath learning graph and notes") -> str:
    esc_title = html.escape(title)
    esc_desc = html.escape(description, quote=True)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="description" content="{esc_desc}">
  <meta name="color-scheme" content="dark light">
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'">
  <title>{esc_title} · Polymath</title>
  <link rel="stylesheet" href="{prefix}assets/style.css">
</head>
<body>
  <header class="site-header">
    <a class="brand" href="{prefix}index.html">Polymath</a>
    <nav aria-label="主导航">
      <a href="{prefix}graph.html">学习图谱</a>
      <a href="{prefix}library.html">Blog / Notes</a>
      <a href="{prefix}about.html">关于与隐私</a>
    </nav>
  </header>
  <main>{body}</main>
  <footer>Polymath · 公开站点只发布经过最小化的派生学习图，不发布原始培养方案。</footer>
</body>
</html>
"""


def card(entry: Entry, prefix: str = "") -> str:
    tags = " ".join(f'<span class="tag">#{html.escape(t)}</span>' for t in entry.tags)
    label = "笔记" if entry.collection == "notes" else "Blog"
    return f"""<article class="content-card">
  <div class="eyebrow">{label} · {entry.published}</div>
  <h3><a href="{prefix}{entry.url}">{html.escape(entry.title)}</a></h3>
  <p>{html.escape(entry.summary)}</p>
  <div class="tags">{tags}</div>
</article>"""


def build(out_dir: Path, include_drafts: bool = False) -> None:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    shutil.copytree(SITE / "assets", out_dir / "assets")
    (out_dir / "data").mkdir()
    shutil.copy2(PUBLIC_GRAPH, out_dir / "data" / "learning-graph.json")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    entries = load_entries(include_drafts=include_drafts)
    index = [{"collection": e.collection, "slug": e.slug, "title": e.title, "published": e.published, "summary": e.summary, "tags": list(e.tags), "courses": list(e.courses), "url": e.url} for e in entries]
    (out_dir / "data" / "content-index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

    for name in ("index.html", "graph.html", "library.html", "about.html"):
        shutil.copy2(SITE / name, out_dir / name)

    for entry in entries:
        dest = out_dir / entry.collection / entry.slug
        dest.mkdir(parents=True, exist_ok=True)
        tags = " ".join(f'<a class="tag" href="../../library.html?tag={html.escape(t, quote=True)}">#{html.escape(t)}</a>' for t in entry.tags)
        course_links = ""
        if entry.courses:
            course_links = '<div class="course-links"><strong>关联课程</strong> ' + " ".join(f'<a href="../../graph.html?q={html.escape(c, quote=True)}">{html.escape(c)}</a>' for c in entry.courses) + "</div>"
        body = f"""<article class="article prose">
  <div class="eyebrow">{"笔记" if entry.collection == "notes" else "Blog"} · {entry.published}</div>
  <h1>{html.escape(entry.title)}</h1>
  <p class="lead">{html.escape(entry.summary)}</p>
  <div class="tags">{tags}</div>
  {course_links}
  {render_markdown(entry.body)}
</article>"""
        (dest / "index.html").write_text(page_shell(entry.title, body, "../../", entry.summary), encoding="utf-8")

    feed = "\n".join(card(e) for e in entries[:12])
    (out_dir / "recent.html").write_text(page_shell("最近内容", f'<section class="page-head"><h1>最近内容</h1></section><section class="card-grid">{feed}</section>'), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=str(ROOT / "dist"))
    parser.add_argument("--include-drafts", action="store_true")
    args = parser.parse_args()
    build(Path(args.output), include_drafts=args.include_drafts)
    print(f"built site -> {Path(args.output)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
