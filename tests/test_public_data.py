from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRAPH = ROOT / "data" / "public" / "learning_graph.json"


class PublicDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = json.loads(GRAPH.read_text(encoding="utf-8"))

    def test_top_level_schema_is_allowlisted(self):
        self.assertEqual(set(self.graph), {"schema_version", "description", "nodes", "edges"})
        self.assertEqual(self.graph["schema_version"], 1)

    def test_node_fields_are_minimal(self):
        self.assertGreater(len(self.graph["nodes"]), 100)
        for node in self.graph["nodes"]:
            self.assertEqual(set(node), {"id", "title", "area"})
            self.assertRegex(node["id"], r"^c_[0-9a-f]{12}$")
            self.assertTrue(node["title"].strip())
            self.assertTrue(node["area"].strip())

    def test_edges_reference_derived_ids(self):
        ids = {n["id"] for n in self.graph["nodes"]}
        for edge in self.graph["edges"]:
            self.assertEqual(len(edge), 2)
            self.assertIn(edge[0], ids)
            self.assertIn(edge[1], ids)
            self.assertNotEqual(edge[0], edge[1])

    def test_legacy_private_exports_are_absent_from_worktree(self):
        self.assertFalse((ROOT / "course_tree.json").exists())
        self.assertFalse((ROOT / "course_graph.json").exists())
        self.assertFalse((ROOT / "progress").exists())
        self.assertFalse(any("培养方案" in p.name and p.suffix.lower() == ".json" for p in ROOT.iterdir()))

    def test_sample_course_crosslink_exists(self):
        titles = {n["title"] for n in self.graph["nodes"]}
        self.assertIn("线性代数", titles)


if __name__ == "__main__":
    unittest.main()
