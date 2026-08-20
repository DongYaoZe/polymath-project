#!/usr/bin/env python3
"""Create the only curriculum-shaped artifact allowed in the public site.

The input is a private/legacy graph export kept OUTSIDE the repository after
migration. Output is a deliberately lossy learning graph: display title,
coarse learning area, and derived prerequisite edges only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

AREA_MAP = {
    "人文学科": "人文",
    "理学": "数理",
    "工学与信息": "工程与计算",
    "地球与环境": "地球与环境",
    "社会科学": "社会科学",
    "经济与管理": "经济与管理",
    "医学": "生命与健康",
    "通修": "通识与其他",
    "其他": "通识与其他",
}

TITLE_AREA_KEYWORDS = [
    ("工程与计算", ("计算机", "编程", "程序设计", "算法", "数据结构", "人工智能", "机器学习", "软件", "网络安全", "数据库", "芯片", "电路", "自动化")),
    ("数理", ("数学", "代数", "微积分", "几何", "拓扑", "概率", "统计", "方程", "数学分析", "物理", "力学", "量子", "电磁", "光学", "热学", "天文")),
    ("生命与健康", ("生物", "医学", "药学", "解剖", "生理", "病理", "临床", "遗传", "免疫", "细胞", "生态学")),
    ("地球与环境", ("地理", "地质", "环境", "气象", "海洋", "地球", "水文")),
    ("经济与管理", ("经济", "金融", "会计", "管理", "营销", "财政", "商务", "保险")),
    ("社会科学", ("社会学", "政治", "法律", "法学", "心理", "教育", "传播", "新闻", "公共政策", "国际关系")),
    ("人文", ("文学", "语言", "哲学", "历史", "艺术", "考古", "宗教", "翻译", "写作", "文化")),
]


def classify_area(title: str, source_area: str) -> str:
    for area, keywords in TITLE_AREA_KEYWORDS:
        if any(keyword in title for keyword in keywords):
            return area
    return AREA_MAP.get(source_area.strip(), "通识与其他")


def stable_id(title: str) -> str:
    digest = hashlib.sha256(("polymath-public-v1\0" + title.strip()).encode("utf-8")).hexdigest()
    return "c_" + digest[:12]


def derive(source: dict) -> dict:
    raw_nodes = source.get("nodes")
    raw_deps = source.get("dependencies", {})
    if not isinstance(raw_nodes, list) or not isinstance(raw_deps, dict):
        raise ValueError("expected legacy graph with 'nodes' list and 'dependencies' mapping")

    by_title: dict[str, dict] = {}
    for item in raw_nodes:
        if not isinstance(item, dict):
            continue
        title = str(item.get("课程名") or "").strip()
        if not title:
            continue
        source_area = str(item.get("学科大类") or "")
        area = classify_area(title, source_area)
        by_title.setdefault(title, {"id": stable_id(title), "title": title, "area": area})

    edges: set[tuple[str, str]] = set()
    for course_title, prereqs in raw_deps.items():
        if course_title not in by_title or not isinstance(prereqs, list):
            continue
        target = by_title[course_title]["id"]
        for prereq_title in prereqs:
            if prereq_title in by_title and prereq_title != course_title:
                edges.add((by_title[prereq_title]["id"], target))

    nodes = sorted(by_title.values(), key=lambda n: (n["area"], n["title"], n["id"]))
    edge_rows = [[a, b] for a, b in sorted(edges)]
    return {
        "schema_version": 1,
        "description": "Lossy public learning graph. It is not an official curriculum export.",
        "nodes": nodes,
        "edges": edge_rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, help="Private legacy course_graph.json path; keep it outside this repo")
    parser.add_argument("--output", default="data/public/learning_graph.json")
    args = parser.parse_args()

    source_path = Path(args.source).resolve()
    repo_root = Path(__file__).resolve().parents[1]
    try:
        source_path.relative_to(repo_root)
    except ValueError:
        pass
    else:
        raise SystemExit("Refusing source inside repository. Move the private/legacy source outside the repo first.")

    data = json.loads(source_path.read_text(encoding="utf-8"))
    public = derive(data)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(public, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"wrote {len(public['nodes'])} nodes and {len(public['edges'])} edges to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
