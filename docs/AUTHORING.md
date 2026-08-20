# Authoring Blog and Notes

## Collections

- `content/notes/` is for durable course/concept notes.
- `content/blog/` is for dated reflections, project posts and broader writing.

Each file is Markdown with TOML front matter delimited by `+++`.

```markdown
+++
title = "A title"
published = "2026-08-20"
summary = "One sentence used in search and cards."
tags = ["tag-a", "tag-b"]
courses = ["线性代数"]
draft = true
+++

# Heading

Write the article here.
```

## Fields

- `title` — required.
- `published` — required ISO date `YYYY-MM-DD`.
- `summary` — short search/card description.
- `tags` — optional list of strings.
- `courses` — optional list of **display titles** from the public learning graph. Matching titles create bidirectional navigation between the article and graph page.
- `draft` — drafts are excluded from production builds; set to `false` to publish.

## Create a stub

```powershell
python scripts/new_content.py notes "My note title"
python scripts/new_content.py blog "My blog title"
```

## Supported Markdown subset

The dependency-free renderer supports headings, paragraphs, unordered/ordered lists, block quotes, fenced code blocks, inline code, emphasis, strong text and normal links. Raw HTML is escaped. Links using unsafe URL schemes are not emitted as clickable links.

## Publishing workflow

1. Create or edit Markdown under the correct collection.
2. Keep third-party textbook/slides/exam/classmate material out of the repo; write your own notes and link to lawful external sources when needed.
3. Add course display titles to `courses` only when you want graph cross-links.
4. Run `python scripts/build_site.py` and preview `dist/` locally.
5. Run tests and the repository safety checker.
6. Commit the Markdown source. `dist/` remains generated and untracked.

GitHub Actions rebuilds the site from source on `main` and deploys the generated artifact to Pages.
