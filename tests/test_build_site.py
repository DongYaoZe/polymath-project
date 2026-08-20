from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_site import build, load_entries, render_markdown


class BuildSiteTests(unittest.TestCase):
    def test_entries_include_both_collections(self):
        entries = load_entries()
        self.assertIn("notes", {e.collection for e in entries})
        self.assertIn("blog", {e.collection for e in entries})
        self.assertTrue(all(e.title and e.published for e in entries))

    def test_markdown_renderer_escapes_raw_html_and_unsafe_links(self):
        rendered = render_markdown("<script>alert(1)</script> [bad](javascript:alert(1))")
        self.assertIn("&lt;script&gt;", rendered)
        self.assertNotIn("<script>", rendered)
        self.assertNotIn('href="javascript:', rendered)

    def test_build_outputs_site_search_index_and_crosslink(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dist"
            build(out)
            for rel in ["index.html", "graph.html", "library.html", "about.html", "data/learning-graph.json", "data/content-index.json"]:
                self.assertTrue((out / rel).is_file(), rel)
            index = json.loads((out / "data/content-index.json").read_text(encoding="utf-8"))
            note = next(item for item in index if item["collection"] == "notes" and "线性代数" in item["courses"])
            page = out / note["url"] / "index.html"
            self.assertTrue(page.is_file())
            text = page.read_text(encoding="utf-8")
            self.assertIn("../../graph.html?q=线性代数", text)
            self.assertIn("assets/style.css", (out / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
