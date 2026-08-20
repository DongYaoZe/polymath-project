# Polymath Project

Polymath 是一个可部署的个人学习/知识主页：公开学习图谱负责导航，`content/notes` 和 `content/blog` 保存长期 Markdown 内容，浏览器本地状态只负责个人学习进度。

## 当前架构

- **学习图谱**：`data/public/learning_graph.json` 只包含课程显示名、粗粒度学习领域和派生关系。
- **Notes**：`content/notes/*.md`，适合课程笔记、概念地图和复习入口。
- **Blog**：`content/blog/*.md`，适合阶段复盘、方法总结和跨学科写作。
- **静态构建**：`python scripts/build_site.py`，仅使用 Python 标准库，输出到 `dist/`。
- **部署**：`.github/workflows/pages.yml` 通过 GitHub Pages Actions 部署，不需要仓库密钥。
- **个人进度**：学习状态保存在浏览器 `localStorage`，不会写入公开仓库。

## 本地预览

```powershell
python scripts/build_site.py
python -m http.server 8000 -d dist
```

打开 `http://localhost:8000/`。

## 新建内容

```powershell
python scripts/new_content.py notes "线性代数：矩阵与线性映射"
python scripts/new_content.py blog "本周学习复盘"
```

生成的文件默认 `draft = true`。补全摘要、标签、正文与可选的 `courses` 关联后，将 `draft` 改为 `false`，重新构建即可发布。完整字段说明见 `docs/AUTHORING.md`。

## 数据安全边界

公开仓库**不再保存**原始培养方案、批量课程号/学分/学时/专业归属数据、个人进度导出或来源标识。公开图谱是经过裁剪的派生视图，并不声称能阻止抓取；任何浏览器可见内容都可能被复制。

若需要从私有旧图重新生成公开图谱，源文件必须位于仓库外：

```powershell
python scripts/build_public_graph.py --source D:\private\course_graph.json
```

脚本会拒绝使用仓库内部路径作为私有源。进一步的威胁模型、字段白名单与历史残留说明见 `docs/SECURITY.md`。

## 验证

```powershell
python -m unittest discover -s tests -v
python scripts/check_repo_safety.py
python scripts/build_site.py
```

## 目录

```text
content/                 Markdown 内容源
  blog/
  notes/
data/public/             允许公开的最小派生图
site/                    静态页面与浏览器端代码
scripts/                 构建、迁移、写作与安全检查
tests/                   数据契约与构建测试
docs/                    部署、写作与安全设计
.github/workflows/        GitHub Pages 发布工作流
```

## License

MIT
