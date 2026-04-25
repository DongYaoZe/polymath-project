import json
import re
from collections import defaultdict

INPUT = '南京大学2023-2025本科人才培养方案.json'
OUTPUT = 'course_tree.json'

CATEGORY_MAP = {
    '人文学科': [
        '汉语言文学', '戏剧影视文学', '汉语国际教育',
        '历史学', '考古学',
        '哲学',
        '英语', '俄语', '德语', '法语', '日语', '西班牙语', '朝鲜语',
        '马克思主义理论',
        '编辑出版学',
    ],
    '社会科学': [
        '法学', '政治学与行政学', '国际政治',
        '社会学', '社会工作', '劳动与社会保障',
        '行政管理',
        '新闻学', '广告学', '广播电视学', '新闻传播学类',
        '应用心理学',
    ],
    '经济与管理': [
        '经济学', '国际经济与贸易', '财政学', '金融学', '金融工程',
        '保险学', '统计学', '数字经济',
        '工商管理', '会计学', '财务管理', '市场营销', '电子商务', '工业工程',
        '信息管理与信息系统', '图书馆学', '档案学',
    ],
    '理学': [
        '数学与应用数学', '信息与计算科学', '数学类', '数理科学类',
        '数学生物交叉实验班', '生物数学交叉实验班',
        '物理学', '物理学类', '应用物理学', '声学',
        '化学', '应用化学', '材料化学', '材料物理',
        '天文学', '天文学类', '空间科学与技术', '行星科学',
        '生物科学', '生物科学类', '生物技术', '生态学',
    ],
    '工学与信息': [
        '计算机科学与技术', '软件工程', '人工智能', '智能科学与技术',
        '电子信息科学与技术', '电子信息类',
        '微电子科学与工程', '集成电路设计与集成系统',
        '通信工程', '自动化',
        '光电信息科学与工程',
        '新能源科学与工程', '生物医学工程',
        '建筑学', '建筑类', '城乡规划', '工科试验班',
    ],
    '地球与环境': [
        '地理科学', '地理科学类', '地理信息科学',
        '人文地理与城乡规划', '自然地理与资源环境',
        '大气科学', '大气科学类', '应用气象学',
        '地质学', '地质学类', '地质工程', '地下水科学与工程',
        '地球物理学', '海洋科学',
        '水文与水资源工程',
        '环境科学', '环境工程', '环境科学与工程类',
    ],
    '医学': [
        '临床医学', '口腔医学', '基础医学',
    ],
}

# 书院 → 学院 → 专业（base name）映射
ACADEMY_MAP = {
    '秉文书院': {
        '文学院': ['汉语言文学', '戏剧影视文学'],
        '历史学院': ['历史学', '考古学'],
        '哲学学院': ['哲学'],
        '新闻传播学院': ['新闻学', '广告学', '广播电视学', '新闻传播学类'],
        '外国语学院': ['英语', '俄语', '德语', '法语', '日语', '西班牙语', '朝鲜语'],
        '海外教育学院': ['汉语国际教育'],
        '马克思主义学院': ['马克思主义理论'],
    },
    '行知书院': {
        '法学院': ['法学'],
        '商学院-经济学院': ['经济学', '国际经济与贸易', '财政学', '金融学', '金融工程', '保险学'],
        '商学院-管理学院': ['工商管理', '会计学', '财务管理', '市场营销', '电子商务'],
        '政府管理学院': ['政治学与行政学', '行政管理', '劳动与社会保障'],
        '国际关系学院': ['国际政治'],
        '信息管理学院': ['信息管理与信息系统', '图书馆学', '档案学', '编辑出版学'],
        '社会学院': ['社会学', '社会工作', '应用心理学'],
    },
    '有训书院': {
        '数学学院': ['数学与应用数学', '信息与计算科学', '统计学', '数学类', '数理科学类',
                   '数学生物交叉实验班', '生物数学交叉实验班'],
        '物理学院': ['物理学', '物理学类', '应用物理学', '声学'],
        '天文与空间科学学院': ['天文学', '天文学类', '空间科学与技术', '行星科学'],
        '大气科学学院': ['大气科学', '大气科学类', '应用气象学'],
        '南赫学院': [],
    },
    '安邦书院': {
        '化学化工学院': ['化学', '应用化学'],
        '生命科学学院': ['生物科学', '生物科学类', '生物技术', '生态学'],
        '地球科学与工程学院': ['地质学', '地质学类', '地质工程', '地下水科学与工程',
                        '地球物理学', '水文与水资源工程'],
        '地理与海洋科学学院': ['地理科学', '地理科学类', '地理信息科学',
                         '人文地理与城乡规划', '自然地理与资源环境', '海洋科学'],
        '环境学院': ['环境科学', '环境工程', '环境科学与工程类'],
        '医学院': ['临床医学', '口腔医学', '基础医学'],
    },
    '毓琇书院': {
        '电子科学与工程学院': ['电子信息科学与技术', '电子信息类', '微电子科学与工程', '通信工程'],
        '现代工程与应用科学学院': ['材料物理', '材料化学', '光电信息科学与工程',
                            '新能源科学与工程', '生物医学工程'],
        '工程管理学院': ['工业工程', '自动化'],
        '建筑与城市规划学院': ['建筑学', '建筑类', '城乡规划', '工科试验班'],
    },
    '开甲书院': {
        '计算机学院': ['计算机科学与技术'],
        '软件学院': ['软件工程'],
        '人工智能学院': ['人工智能'],
    },
    '健雄书院': {
        '智能科学与技术学院': ['智能科学与技术'],
        '集成电路学院': ['集成电路设计与集成系统'],
        '数字经济与管理学院': ['数字经济'],
    },
}

# 反向索引: base_major -> (书院, 学院)
_MAJOR_TO_COLLEGE = {}
for academy, colleges in ACADEMY_MAP.items():
    for college, majors in colleges.items():
        for m in majors:
            _MAJOR_TO_COLLEGE[m] = (academy, college)

# 大类招生试验班 和 特殊专业的映射
_SPECIAL_MAJOR_MAP = {
    '*人文科学试验班': ('秉文书院', '人文科学试验班'),
    '*人文艺术传播类': ('秉文书院', '人文艺术传播类'),
    '*社会科学试验班': ('行知书院', '社会科学试验班'),
    '*经济管理试验班': ('行知书院', '经济管理试验班'),
    '*数理科学类': ('有训书院', '数理科学大类'),
    '*化学与生命科学类': ('安邦书院', '化学与生命科学大类'),
    '*地球科学与资源环境类': ('安邦书院', '地球科学与资源环境大类'),
    '*技术科学试验班': ('健雄书院', '技术科学试验班'),
    '*工科试验班': ('毓琇书院', '工科试验班'),
    '社会科学试验班': ('行知书院', '社会科学试验班'),
    '新闻传播学类': ('秉文书院', '新闻传播学院'),
}

def locate_major(major_name):
    """返回 (书院, 学院) 或 None"""
    if major_name in _SPECIAL_MAJOR_MAP:
        return _SPECIAL_MAJOR_MAP[major_name]
    if major_name == '数学与应用数学（智能科学）（强基计划）':
        return ('开甲书院', '人工智能学院')
    if major_name == '数学（拔尖计划）':
        return ('有训书院', '数学学院')
    if '自动化专业' in major_name:
        return ('健雄书院', '机器人与自动化学院')
    if '信息管理' in major_name and '新闻' in major_name:
        return ('行知书院', '信息管理学院')
    base = major_base(major_name)
    if base in _MAJOR_TO_COLLEGE:
        return _MAJOR_TO_COLLEGE[base]
    if '理强' in major_name:
        return ('有训书院', '匡亚明学院')
    if '计算机与金融' in major_name:
        return ('开甲书院', '计算机学院')
    if '金融工程' in major_name:
        return ('行知书院', '商学院-经济学院')
    if '测试专业' in major_name:
        return None
    return None

def major_base(name):
    name = re.sub(r'（[^）]*）', '', name).strip()
    name = re.sub(r'\([^)]*\)', '', name).strip()
    name = re.sub(r'（.*', '', name).strip()
    return name

def classify(major_name):
    base = major_base(major_name)
    for cat, members in CATEGORY_MAP.items():
        if base in members:
            return cat
    if major_name.startswith('*'):
        tag = major_name[1:]
        mapping = {
            '人文科学试验班': '人文学科',
            '人文艺术传播类': '人文学科',
            '社会科学试验班': '社会科学',
            '经济管理试验班': '经济与管理',
            '数理科学类': '理学',
            '化学与生命科学类': '理学',
            '技术科学试验班': '工学与信息',
            '工科试验班': '工学与信息',
            '地球科学与资源环境类': '地球与环境',
        }
        return mapping.get(tag, '其他')
    if '理强' in major_name:
        return '理学'
    if '计算机与金融' in major_name:
        return '工学与信息'
    if '测试专业' in major_name:
        return None
    return '其他'


def detect_sequence_deps(courses):
    name_to_ids = defaultdict(list)
    for c in courses.values():
        name_to_ids[c['课程名']].append(c['课程号'])

    deps = {}
    all_names = set(name_to_ids.keys())

    for name in all_names:
        targets_and_sources = []

        m = re.match(r'^(.+?)（上）$', name)
        if m:
            pair = m.group(1) + '（下）'
            if pair in all_names:
                targets_and_sources.append((pair, name))

        for a_suf, b_suf in [('一', '二'), ('二', '三'), ('三', '四'), ('四', '五'),
                              ('1', '2'), ('2', '3'), ('3', '4')]:
            m = re.match(r'^(.+?)（' + a_suf + r'）$', name)
            if m:
                pair = m.group(1) + '（' + b_suf + '）'
                if pair in all_names:
                    targets_and_sources.append((pair, name))

        for a_suf, b_suf in [('I', 'II'), ('II', 'III'), ('Ⅰ', 'Ⅱ'), ('Ⅱ', 'Ⅲ')]:
            if name.endswith(a_suf):
                pair = name[:-len(a_suf)] + b_suf
                if pair in all_names:
                    targets_and_sources.append((pair, name))

        m = re.match(r'^(.+?)\s*A$', name)
        if m:
            for p in [m.group(1) + ' B', m.group(1) + 'B']:
                if p in all_names:
                    targets_and_sources.append((p, name))
                    break

        m = re.match(r'^(.+?)\s*B$', name)
        if m:
            for p in [m.group(1) + ' C', m.group(1) + 'C']:
                if p in all_names:
                    targets_and_sources.append((p, name))
                    break

        for target_name, source_name in targets_and_sources:
            for tid in name_to_ids[target_name]:
                for sid in name_to_ids[source_name]:
                    deps.setdefault(tid, set()).add(sid)

    return {k: list(v) for k, v in deps.items()}


CROSS_DEPS_BY_NAME = {
    # ================================================================
    # 数学 — 分析方向
    # ================================================================
    '微积分II(第一层次)': ['微积分I(第一层次)'],
    '微积分II(第二层次)': ['微积分I(第二层次)'],
    '微积分II': ['微积分I'],
    '微积分II与线性代数(第二层次)': ['微积分I(第二层次)'],
    '数学分析（二）': ['数学分析（一）'],
    '高等代数（二）': ['高等代数（一）'],

    # 数分/高代后续
    '常微分方程': ['数学分析', '微积分II(第一层次)', '微积分II'],
    '复变函数': ['数学分析', '微积分II(第一层次)'],
    '实变函数': ['数学分析', '高等代数'],
    '实变函数与泛函分析': ['数学分析', '高等代数'],
    '泛函分析': ['实变函数', '数学分析', '高等代数'],
    '近世代数': ['高等代数'],
    '微分几何': ['数学分析', '高等代数'],
    '拓扑学': ['数学分析', '高等代数', '近世代数'],
    '偏微分方程': ['常微分方程', '数学分析', '实变函数'],

    # 概率统计方向
    '概率论基础': ['数学分析', '微积分II(第一层次)', '微积分II'],
    '概率论与数理统计': ['微积分II(第一层次)', '微积分II'],
    '数理统计': ['概率论基础'],
    '概率论与随机过程': ['概率论与数理统计'],

    # 计算数学方向
    '数值分析': ['微积分II(第一层次)', '线性代数(第一层次)', '高等代数', '数学分析'],
    '数值代数': ['高等代数', '数值分析'],
    '数值最优化': ['数值分析', '高等代数'],
    '偏微分方程数值解法': ['偏微分方程', '数值分析'],

    # 应用数学
    '数学物理方法': ['常微分方程', '复变函数', '微积分II(第一层次)', '微积分II'],
    '数学物理方法导论': ['微积分II(第一层次)', '常微分方程'],
    '运筹学基础': ['微积分II(第一层次)', '线性代数(第一层次)', '高等代数'],
    '最优化方法导论': ['微积分II(第一层次)', '线性代数(第一层次)', '高等代数'],
    '信息论基础': ['概率论基础', '概率论与数理统计'],
    '近代应用数学': ['数学分析', '高等代数'],

    # 离散数学 / 信息计算方向
    '计算方法': ['数值分析'],
    '数据结构与算法分析': ['程序设计与算法语言', '程序设计基础'],
    '机器学习：数学理论与应用': ['概率论基础', '概率论与数理统计', '高等代数'],
    '统计机器学习': ['概率论基础', '概率论与数理统计', '数值分析'],
    '生物数学建模': ['常微分方程', '概率论基础'],
    '图论与算法': ['离散数学'],

    # ================================================================
    # 物理 — 基础力学→电磁→光/热→近代→四大力学
    # ================================================================
    # 一级基础链
    '电磁学': ['力学'],
    '热学': ['力学'],
    '光学': ['电磁学'],
    '近代物理': ['电磁学', '光学'],
    '原子物理': ['电磁学'],
    '原子核物理': ['量子力学'],

    # 大学物理（工科/跨学科版）
    '大学物理（上）': ['微积分I(第一层次)', '微积分I(第二层次)', '微积分I'],
    '大学物理（下）': ['大学物理（上）', '微积分II(第一层次)'],
    '大学物理导论': ['微积分I(第一层次)'],
    '普通物理（上）': ['微积分I(第一层次)'],
    '普通物理（下）': ['普通物理（上）'],
    '普通物理（力学）': ['微积分I(第一层次)'],
    '普通物理（热学）': ['普通物理（力学）'],
    '普通物理（电磁学）': ['普通物理（力学）', '微积分II(第一层次)'],
    '普通物理（光学）': ['普通物理（电磁学）'],

    # 实验链
    '大学物理实验（二）': ['大学物理实验（一）'],
    '大学物理实验（三）': ['大学物理实验（二）'],
    '近代物理实验（一）': ['大学物理实验（三）', '近代物理'],
    '近代物理实验（二）': ['近代物理实验（一）'],

    # 四大力学
    '理论力学': ['力学', '微积分II(第一层次)', '微积分II', '数学分析'],
    '理论力学导论': ['力学', '微积分II(第一层次)'],
    '理论力学与热力学统计物理': ['力学', '微积分II(第一层次)', '热学'],
    '电动力学': ['电磁学', '数学物理方法'],
    '电动力学导论': ['电磁学', '数学物理方法导论'],
    '量子力学': ['电磁学', '数学物理方法', '理论力学'],
    '量子力学导论': ['电磁学', '数学物理方法导论'],
    '统计物理': ['热学', '量子力学'],
    '统计物理导论': ['热学', '概率论与数理统计'],
    '计算物理导论': ['力学', '程序设计基础', 'C程序设计（层次Ⅰ）', '智能程序设计（Python语言）'],

    # 凝聚态/核物理
    '固体物理': ['量子力学', '统计物理'],
    '固体物理导论': ['量子力学导论'],
    '半导体物理学': ['量子力学', '固体物理'],
    '半导体物理与器件': ['量子力学', '固体物理'],
    '材料科学与工程基础': ['大学化学', '普通物理（电磁学）', '普通物理（热学）'],
    '材料物理（一）': ['量子力学', '固体物理'],
    '材料物理（二）': ['材料物理（一）'],
    '磁性物理与材料': ['固体物理'],

    # 声学方向
    '声学基础': ['理论力学', '数学物理方法', '电磁学'],
    '流体力学': ['理论力学', '数学物理方法'],
    '超声学': ['声学基础'],
    '音频声学': ['声学基础'],
    '声学测量': ['声学基础'],
    '声学测量实验': ['声学测量'],

    # 光学/电子
    '光电子学': ['电磁学', '量子力学'],
    '信号与系统': ['微积分II(第一层次)', '微积分II', '电路分析基础', '电路分析'],
    '数字信号处理': ['信号与系统'],
    '模拟电路': ['电路分析基础', '电路分析'],
    '模拟电路与实践': ['电路分析'],
    '模拟集成电路设计': ['模拟电路与实践'],
    '数字电路与实践': ['模拟电路与实践'],
    '数字集成电路设计': ['数字电路与实践'],
    '集成电路器件': ['半导体物理学'],
    '集成电路制造技术与实践': ['半导体物理学'],
    '大规模集成电路设计方法': ['数字集成电路设计'],
    '电子电路基础': ['电磁学', '微积分II(第一层次)'],

    # 天文方向
    '普通天文学（上）': ['力学', '电磁学'],
    '普通天文学（下）': ['普通天文学（上）'],
    '普通天文学实习': ['普通天文学（上）'],
    '实测天体物理': ['普通天文学（下）', '电磁学'],
    '实测天体物理实验': ['实测天体物理'],
    '天体力学基础': ['理论力学', '数学物理方法'],
    '现代天体力学导论': ['天体力学基础'],
    '航天器轨道力学': ['天体力学基础', '理论力学'],
    '理论天体物理': ['量子力学', '统计物理', '电动力学'],
    '星系宇宙学导论': ['量子力学', '统计物理'],
    '日球物理导论': ['电动力学', '流体力学'],
    '致密星物理': ['理论天体物理', '量子力学'],
    '行星科学导论': ['普通天文学（下）', '理论力学'],
    '球面天文': ['普通天文学（上）'],
    '大学天文学': ['力学', '电磁学'],

    # 地球物理交叉
    '地球科学力学基础': ['微积分II(第一层次)', '力学'],
    '地球物理基础': ['普通物理（下）', '数学物理方法'],
    '地震学': ['地球物理基础', '数学物理方法'],

    # ================================================================
    # 化学链
    # ================================================================
    '大学化学 B': ['大学化学 A'],
    '大学化学B：无机及分析': ['大学化学A：化学原理'],
    '有机化学 A': ['大学化学 A', '大学化学A：化学原理'],
    '有机化学 B': ['有机化学 A'],
    '有机化学基础': ['大学化学', '大学化学 A'],
    '有机化学（一）': ['大学化学 A'],
    '物理化学 A': ['大学化学 A', '微积分II(第一层次)', '微积分II'],
    '物理化学 B': ['物理化学 A'],
    '仪器分析': ['大学化学 A', '大学化学A：化学原理'],
    '有机化学实验 A': ['化学实验基础'],
    '仪器分析实验': ['化学实验基础'],
    '物理化学实验 A': ['化学实验基础'],

    # ================================================================
    # 计算机链
    # ================================================================
    '数据结构': ['程序设计基础', 'C程序设计（层次Ⅰ）'],
    '算法设计与分析': ['数据结构', '离散数学'],
    '操作系统': ['数据结构', '数字逻辑与计算机组成'],
    '操作系统导论': ['数据结构与算法分析'],
    '数据库概论': ['数据结构'],
    '数据库原理与应用': ['数据结构'],
    '编译原理': ['数据结构', '形式语言与自动机'],
    '计算机体系结构': ['数字逻辑与计算机组成', '操作系统'],
    '计算机网络': ['数据结构', '操作系统'],
    '人工智能': ['数据结构', '概率论与数理统计'],
    '人工智能导论': ['数据结构与算法分析', '概率论与数理统计'],
    '离散数学Ⅰ': ['微积分I(第一层次)'],
    '形式语言与自动机': ['离散数学', '离散数学Ⅰ'],
    '数字逻辑与计算机组成': ['程序设计基础', 'C程序设计（层次Ⅰ）'],
    '数字逻辑与计算机组成实验': ['数字逻辑与计算机组成'],
    '智能计算系统': ['数据结构', '人工智能'],
    '密码学原理': ['离散数学', '概率论与数理统计'],
    '计算机系统基础': ['程序设计基础'],
    '数字系统设计基础': ['程序设计基础'],
    '人工智能程序设计': ['程序设计基础'],
    '机器学习导论': ['概率论与数理统计', '数据结构与算法分析'],
    '高级机器学习': ['机器学习导论'],
    '知识表示与处理': ['人工智能导论'],
    '矩阵计算': ['高等代数', '数值分析'],
    '数理逻辑': ['离散数学'],
    '数据结构与算法分析': ['程序设计基础', '程序设计与算法语言'],

    # ================================================================
    # 经济链
    # ================================================================
    '中级微观经济学': ['微观经济学'],
    '中级宏观经济学': ['宏观经济学'],
    '国际金融': ['宏观经济学'],
    '国际贸易': ['微观经济学'],
    '产业经济学': ['微观经济学'],
    '发展经济学': ['宏观经济学', '微观经济学'],
    '计量经济学': ['概率论与数理统计', '微观经济学'],
    '大数据经济学': ['计量经济学'],

    # ================================================================
    # 法学链
    # ================================================================
    '刑法学(分论)': ['刑法学（总论一）'],
    '刑法学（总论二）': ['刑法学（总论一）'],
    '民法学（债法）': ['民法学(物权法)'],
    '刑事诉讼法学': ['刑法学（总论一）'],
    '民事诉讼法学': ['民法学(物权法)'],

    # ================================================================
    # 生物链
    # ================================================================
    '细胞生物学': ['普通生物学（上）', '普通生物学（下）', '大学生物学'],
    '分子生物学': ['生物化学', '生物化学和分子生物学'],
    '生物化学': ['有机化学 A', '有机化学基础', '普通生物学（上）', '大学生物学'],
    '生物化学和分子生物学': ['有机化学基础', '大学生物学'],
    '遗传学': ['细胞生物学'],
    '生态学基础': ['普通生物学（上）', '大学生物学'],
    '生理学': ['细胞生物学'],
    '发育生物学': ['细胞生物学', '遗传学'],
    '进化生物学': ['遗传学'],
    '微生物学': ['细胞生物学', '生物化学和分子生物学'],
    '多组学解码生命': ['生物化学和分子生物学'],
    '神经科学导论': ['生理学', '细胞生物学'],
    '生物物理学': ['量子力学', '生物化学'],

    # ================================================================
    # 医学链
    # ================================================================
    '人体解剖学': ['普通生物学（上）'],
    '组织胚胎学': ['人体解剖学'],
    '病理学': ['生理学', '组织胚胎学'],
    '药理学': ['生理学', '生物化学'],
    '病理生理学': ['病理学', '生理学'],
    '内科学': ['病理学', '病理生理学', '药理学', '临床技能学A'],
    '外科学': ['病理学', '人体解剖学', '临床技能学A'],
    '儿科学': ['内科学'],
    '妇产科学': ['内科学', '外科学'],
    '神经病学': ['人体解剖学', '内科学'],
    '精神病学': ['神经病学'],
    '临床技能学B': ['临床技能学A'],
    '医学免疫学': ['生物化学', '细胞生物学'],
    '医学遗传学': ['生物化学', '细胞生物学'],

    # ================================================================
    # 地学链
    # ================================================================
    '构造地质学': ['普通地质学'],
    '矿物学': ['普通地质学'],
    '地球物质：矿物学基础': ['普通地质学'],
    '地球物质：岩石学基础': ['地球物质：矿物学基础'],
    '岩石学': ['矿物学'],
    '地层学': ['普通地质学'],
    '地质认识实习': ['普通地质学'],
    '地质技能综合实习': ['构造地质学', '地球物质：岩石学基础'],
    '天气学原理': ['大气物理学', '流体力学'],
    '动力气象学': ['大气物理学', '数学物理方法'],

    # ================================================================
    # 电子/通信链
    # ================================================================
    '通信原理': ['信号与系统', '概率论与数理统计'],
    '模拟电子线路': ['电路分析基础'],
    '数字电子线路': ['模拟电子线路'],

    # ================================================================
    # 思政链
    # ================================================================
    '毛泽东思想和中国特色社会主义理论体系概论（理论部分）': ['中国近现代史纲要', '思想道德与法治'],
    '毛泽东思想和中国特色社会主义理论体系概论（实践部分）': ['毛泽东思想和中国特色社会主义理论体系概论（理论部分）'],
    '习近平新时代中国特色社会主义思想概论（理论部分）': ['毛泽东思想和中国特色社会主义理论体系概论（理论部分）'],
    '习近平新时代中国特色社会主义思想概论（实践部分）': ['习近平新时代中国特色社会主义思想概论（理论部分）'],
    '马克思主义基本原理': ['思想道德与法治'],
}


def resolve_cross_deps(courses):
    name_to_ids = defaultdict(list)
    for c in courses.values():
        name_to_ids[c['课程名']].append(c['课程号'])

    deps = {}
    for course_name, prereqs in CROSS_DEPS_BY_NAME.items():
        if course_name not in name_to_ids:
            continue
        for cid in name_to_ids[course_name]:
            for prereq in prereqs:
                if prereq in name_to_ids:
                    for pid in name_to_ids[prereq]:
                        deps.setdefault(cid, set()).add(pid)

    return {k: list(v) for k, v in deps.items()}


def build():
    with open(INPUT, 'r', encoding='utf-8') as f:
        data = json.load(f)

    all_unique = {}
    course_majors = defaultdict(set)

    for item in data:
        m = re.match(r'\d+级(.+?)(?:主修)?培养方案', item['方案名称'])
        if not m:
            continue
        major = m.group(1).strip()

        for c in item['课程列表']:
            cid = c['课程号']
            if cid not in all_unique:
                all_unique[cid] = {
                    '课程号': cid,
                    '课程名': c['课程名'],
                    '学分': c['学分'],
                    '课程性质': c['课程性质'],
                    '课程类别': c['课程类别'],
                    '课组名': c['课组名'],
                    '总学时': c['总学时'],
                    '周学时': c['周学时'],
                    '实践学时': c.get('实践学时', '0'),
                    '实验学时': c.get('实验学时', '0'),
                    '修读学期': c.get('修读学期', ''),
                    '课程标签': c.get('课程标签', ''),
                }
            course_majors[cid].add(major)

    seq_deps = detect_sequence_deps(all_unique)
    cross_deps = resolve_cross_deps(all_unique)

    all_deps = {}
    for cid, prereqs in seq_deps.items():
        all_deps.setdefault(cid, set()).update(prereqs)
    for cid, prereqs in cross_deps.items():
        all_deps.setdefault(cid, set()).update(prereqs)
    # Remove self-deps and convert to list
    for cid in list(all_deps.keys()):
        all_deps[cid] = list(all_deps[cid] - {cid})
        if not all_deps[cid]:
            del all_deps[cid]

    # === Build tree ===
    tongxiu_courses = defaultdict(list)
    other_courses = {}
    # Per-plan structure: plan_key -> {year, major, courses_by_type}
    plan_data = {}

    # Collect per-plan data preserving year and full major name
    # 这些课程不放在各专业培养方案里，单独放到"其他课程"
    OTHER_COURSE_PATTERNS = ['形势与政策', '体育', '军事理论', '军事技能', '体质健康测试']

    def is_other_course(name):
        for pat in OTHER_COURSE_PATTERNS:
            if pat in name:
                return True
        return False

    for item in data:
        m2 = re.match(r'(\d+)级(.+?)(?:主修)?培养方案', item['方案名称'])
        if not m2:
            continue
        year = m2.group(1)
        major = m2.group(1 + 1).strip()
        plan_key = f"{year}级{major}"
        courses_by_type = defaultdict(list)
        for c in item['课程列表']:
            cid = c['课程号']
            if cid not in all_unique:
                continue
            cu = all_unique[cid]
            if is_other_course(cu['课程名']):
                other_courses[cid] = cu
                continue
            courses_by_type[cu['课程类别'] or cu['课程性质']].append(cu)
        if courses_by_type:
            plan_data[plan_key] = {'year': year, 'major': major, 'courses_by_type': courses_by_type}

    def make_course_node(c):
        return {
            'name': c['课程名'],
            '_type': 'course',
            **c,
            '所属专业': sorted(course_majors[c['课程号']]),
            '前置课程': all_deps.get(c['课程号'], []),
        }

    root = {'name': '南京大学本科课程', 'children': [], '_type': 'root'}

    # "其他课程"节点（形势与政策/体育/军事理论等）
    if other_courses:
        other_node = {'name': '其他课程', 'children': [], '_type': 'category'}
        for c in sorted(other_courses.values(), key=lambda x: (x.get('修读学期', ''), x['课程名'])):
            other_node['children'].append(make_course_node(c))
        root['children'].append(other_node)

    # Organize plans by 书院 -> 学院 -> major_full_name -> year
    # Structure: academy_plans[academy][college][major][year] = plan_data
    academy_plans = defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))
    unplaced = defaultdict(dict)  # major -> year -> plan_data (无法定位的专业)

    for plan_key, pd in plan_data.items():
        loc = locate_major(pd['major'])
        if loc:
            academy, college = loc
            academy_plans[academy][college][pd['major']][pd['year']] = pd
        else:
            unplaced[pd['major']][pd['year']] = pd

    type_order = ['通修课程', '学科基础课程', '专业核心课程', '专业选修课程', '跨专业选修课程', '毕业论文/设计', '通识课程', '通修']
    academy_order = ['秉文书院', '行知书院', '有训书院', '安邦书院', '毓琇书院', '开甲书院', '健雄书院']
    year_order = ['2026', '2025', '2024', '2023', '2022']

    def build_major_years(major_name, years_data):
        major_node = {'name': major_name, 'children': [], '_type': 'major'}
        for year in year_order:
            if year not in years_data:
                continue
            pd = years_data[year]
            seen_in_plan = set()
            year_node = {'name': f'{year}级', 'children': [], '_type': 'year'}
            for ct in type_order:
                if ct not in pd['courses_by_type']:
                    continue
                type_node = {'name': ct, 'children': [], '_type': 'course_type'}
                for c in sorted(pd['courses_by_type'][ct], key=lambda x: (x.get('修读学期', ''), x['课程名'])):
                    if c['课程号'] not in seen_in_plan:
                        seen_in_plan.add(c['课程号'])
                        type_node['children'].append(make_course_node(c))
                if type_node['children']:
                    year_node['children'].append(type_node)
            for ct, courses in pd['courses_by_type'].items():
                if ct in type_order:
                    continue
                type_node = {'name': ct or '其他', 'children': [], '_type': 'course_type'}
                for c in sorted(courses, key=lambda x: (x.get('修读学期', ''), x['课程名'])):
                    if c['课程号'] not in seen_in_plan:
                        seen_in_plan.add(c['课程号'])
                        type_node['children'].append(make_course_node(c))
                if type_node['children']:
                    year_node['children'].append(type_node)
            if year_node['children']:
                major_node['children'].append(year_node)
        return major_node

    for academy in academy_order:
        academy_node = {'name': academy, 'children': [], '_type': 'category'}
        colleges = academy_plans.get(academy, {})
        for college in sorted(colleges.keys()):
            college_majors = colleges[college]
            college_node = {'name': college, 'children': [], '_type': 'college'}
            for major_name in sorted(college_majors.keys()):
                mn = build_major_years(major_name, college_majors[major_name])
                if mn['children']:
                    college_node['children'].append(mn)
            if college_node['children']:
                academy_node['children'].append(college_node)
        if academy_node['children']:
            root['children'].append(academy_node)

    # 未归类的专业（如测试专业）不显示

    # === Flat course list for force graph ===
    flat_courses = []
    for cid, c in all_unique.items():
        cat = None
        for major in course_majors[cid]:
            cat = classify(major)
            if cat and cat != '其他':
                break
        if not cat or cat == '其他':
            if c['课程性质'] == '通修':
                cat = '通修'
            else:
                cat = '其他'
        flat_courses.append({
            '课程号': cid,
            '课程名': c['课程名'],
            '学分': c['学分'],
            '课程性质': c['课程性质'],
            '课程类别': c['课程类别'],
            '课组名': c['课组名'],
            '总学时': c['总学时'],
            '修读学期': c.get('修读学期', ''),
            '学科大类': cat,
            '所属专业': sorted(course_majors[cid]),
        })

    output = {
        'tree': root,
        'dependencies': all_deps,
        'courses': flat_courses,
        'stats': {
            'total_courses': len(all_unique),
            'total_majors': len(set(m for ms in course_majors.values() for m in ms)),
            'total_deps': sum(len(v) for v in all_deps.values()),
        }
    }

    with open(OUTPUT, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Generated {OUTPUT}")
    print(f"  Total courses: {len(all_unique)}")
    print(f"  Dependencies: {sum(len(v) for v in all_deps.values())}")
    n_tongxiu = sum(1 for c in all_unique.values() if c['课程性质'] == '通修')
    n_core = sum(1 for c in all_unique.values() if c['课程性质'] == '核心')
    n_platform = sum(1 for c in all_unique.values() if c['课程性质'] == '平台')
    n_elective = sum(1 for c in all_unique.values() if c['课程性质'] == '选修')
    print(f"  通修: {n_tongxiu}, 平台: {n_platform}, 核心: {n_core}, 选修: {n_elective}")
    print(f"  Categories: {len(root['children'])}")
    for child in root['children']:
        print(f"    {child['name']}: {count_courses(child)} courses")


def count_courses(node):
    if node.get('_type') == 'course':
        return 1
    return sum(count_courses(c) for c in node.get('children', []))


if __name__ == '__main__':
    build()
