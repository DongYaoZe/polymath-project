"""
build_merged_graph.py
生成按课程名去重的知识图谱：course_graph.json
- 同名课程合并为一个节点，保留所有课程号
- 依赖关系基于课程名，不会因多ID膨胀
- 用于依赖图视图，清晰展示学科间关系
"""
import json
import re
from collections import defaultdict

INPUT = '南京大学2023-2025本科人才培养方案.json'
OUTPUT = 'course_graph.json'

# 导入 build_tree.py 的分类和依赖定义
from build_tree import CATEGORY_MAP, CROSS_DEPS_BY_NAME, classify, major_base


def build():
    with open(INPUT, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 按课程名聚合
    by_name = {}
    name_majors = defaultdict(set)

    for item in data:
        m = re.match(r'\d+级(.+?)(?:主修)?培养方案', item['方案名称'])
        if not m:
            continue
        major = m.group(1).strip()

        for c in item['课程列表']:
            name = c['课程名']
            if name not in by_name:
                by_name[name] = {
                    '课程名': name,
                    '课程号列表': [],
                    '学分': c['学分'],
                    '课程性质': c['课程性质'],
                    '课程类别': c['课程类别'],
                    '课组名': c['课组名'],
                    '总学时': c['总学时'],
                    '修读学期': c.get('修读学期', ''),
                    '课程标签': c.get('课程标签', ''),
                }
            if c['课程号'] not in by_name[name]['课程号列表']:
                by_name[name]['课程号列表'].append(c['课程号'])
            name_majors[name].add(major)

    # 序列依赖（按课程名检测）
    all_names = set(by_name.keys())
    name_deps = defaultdict(set)

    for name in all_names:
        # （上）→（下）
        m2 = re.match(r'^(.+?)（上）$', name)
        if m2:
            pair = m2.group(1) + '（下）'
            if pair in all_names:
                name_deps[pair].add(name)

        # （一）→（二）...
        for a, b in [('一','二'),('二','三'),('三','四'),('四','五'),('1','2'),('2','3'),('3','4')]:
            m2 = re.match(r'^(.+?)（' + a + r'）$', name)
            if m2:
                pair = m2.group(1) + '（' + b + '）'
                if pair in all_names:
                    name_deps[pair].add(name)

        # I→II, Ⅰ→Ⅱ
        for a, b in [('I','II'),('II','III'),('Ⅰ','Ⅱ'),('Ⅱ','Ⅲ')]:
            if name.endswith(a):
                pair = name[:-len(a)] + b
                if pair in all_names:
                    name_deps[pair].add(name)

        # A→B, B→C
        m2 = re.match(r'^(.+?)\s*A$', name)
        if m2:
            for p in [m2.group(1)+' B', m2.group(1)+'B']:
                if p in all_names:
                    name_deps[p].add(name)
                    break
        m2 = re.match(r'^(.+?)\s*B$', name)
        if m2:
            for p in [m2.group(1)+' C', m2.group(1)+'C']:
                if p in all_names:
                    name_deps[p].add(name)
                    break

    # 手动跨课程依赖
    for course_name, prereqs in CROSS_DEPS_BY_NAME.items():
        if course_name not in all_names:
            continue
        for prereq in prereqs:
            if prereq in all_names:
                name_deps[course_name].add(prereq)

    # 转换为 list
    deps = {k: sorted(v) for k, v in name_deps.items() if v}

    # 学科大类
    def get_category(name):
        for major in name_majors.get(name, []):
            cat = classify(major)
            if cat and cat != '其他':
                return cat
        info = by_name[name]
        if info['课程性质'] == '通修':
            return '通修'
        return '其他'

    # 构建输出节点
    nodes = []
    for name, info in by_name.items():
        cat = get_category(name)
        nodes.append({
            '课程名': name,
            '课程号列表': info['课程号列表'],
            '学分': info['学分'],
            '课程性质': info['课程性质'],
            '课程类别': info['课程类别'],
            '课组名': info['课组名'],
            '总学时': info['总学时'],
            '修读学期': info['修读学期'],
            '课程标签': info['课程标签'],
            '学科大类': cat,
            '所属专业': sorted(name_majors.get(name, [])),
            '前置课程': sorted(deps.get(name, [])),
        })

    # 统计
    dep_count = sum(len(v) for v in deps.values())
    n_with_deps = len(deps)

    output = {
        'nodes': nodes,
        'dependencies': deps,
        'stats': {
            'total_courses': len(nodes),
            'courses_with_deps': n_with_deps,
            'total_dep_edges': dep_count,
        }
    }

    with open(OUTPUT, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Generated {OUTPUT}")
    print(f"  Nodes (by name): {len(nodes)}")
    print(f"  Dependency edges: {dep_count}")
    print(f"  Courses with deps: {n_with_deps}")

    # 按性质统计
    from collections import Counter
    natures = Counter(n['课程性质'] for n in nodes)
    cats = Counter(n['学科大类'] for n in nodes)
    print(f"  By nature: {dict(natures)}")
    print(f"  By category: {dict(cats)}")


if __name__ == '__main__':
    build()
