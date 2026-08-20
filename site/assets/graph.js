(() => {
  "use strict";
  const search = document.getElementById("course-search");
  const area = document.getElementById("area-filter");
  const results = document.getElementById("course-results");
  const detail = document.getElementById("course-detail");
  const stats = document.getElementById("graph-stats");
  const svg = document.getElementById("network");
  const STORAGE_KEY = "polymath_progress_v2";
  let graph = null;
  let content = [];
  let nodesById = new Map();
  let incoming = new Map();
  let outgoing = new Map();
  let selected = null;
  let progress = {};

  try { progress = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}"); } catch (_) { progress = {}; }

  function saveProgress() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(progress));
    renderStats();
    renderResults();
  }

  function statusLabel(id) {
    return { learning: "学习中", learned: "已学", skipped: "暂不学" }[progress[id]] || "未学";
  }

  function renderStats() {
    if (!graph) return;
    const counts = { learning: 0, learned: 0, skipped: 0 };
    Object.values(progress).forEach(v => { if (v in counts) counts[v] += 1; });
    stats.textContent = `${graph.nodes.length} 个公开节点 · 已学 ${counts.learned} · 学习中 ${counts.learning}`;
  }

  function make(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined) el.textContent = text;
    return el;
  }

  function filteredNodes() {
    const q = search.value.trim().toLocaleLowerCase();
    const a = area.value;
    return graph.nodes.filter(n => (!a || n.area === a) && (!q || n.title.toLocaleLowerCase().includes(q)));
  }

  function renderResults() {
    if (!graph) return;
    results.replaceChildren();
    const filtered = filteredNodes();
    filtered.slice(0, 120).forEach(node => {
      const button = make("button", "course-item" + (node.id === selected ? " active" : ""));
      button.type = "button";
      button.dataset.id = node.id;
      button.append(make("span", "", node.title), make("small", "", `${node.area} · ${statusLabel(node.id)}`));
      button.addEventListener("click", () => selectCourse(node.id, true));
      results.append(button);
    });
    if (!filtered.length) results.append(make("p", "muted", "没有匹配课程。"));
    if (filtered.length > 120) results.append(make("p", "muted", `仅显示前 120 项，共 ${filtered.length} 项。继续输入可缩小范围。`));
  }

  function setUrlFor(node) {
    const url = new URL(window.location.href);
    url.searchParams.set("q", node.title);
    history.replaceState(null, "", url);
  }

  function relationPills(ids) {
    const box = make("div", "link-list");
    ids.slice(0, 28).forEach(id => {
      const n = nodesById.get(id);
      if (!n) return;
      const b = make("button", "pill clickable", n.title);
      b.type = "button";
      b.addEventListener("click", () => selectCourse(id, true));
      box.append(b);
    });
    if (!box.children.length) box.append(make("span", "muted", "暂无派生关系"));
    return box;
  }

  function linkedContent(title) {
    return content.filter(item => Array.isArray(item.courses) && item.courses.includes(title));
  }

  function renderDetail(node) {
    detail.replaceChildren();
    detail.append(make("div", "eyebrow", node.area), make("h2", "", node.title));

    const statusRow = make("div", "detail-row");
    statusRow.append(make("strong", "", "本机学习状态"));
    const controls = make("div", "link-list");
    [["", "未学"], ["learning", "学习中"], ["learned", "已学"], ["skipped", "暂不学"]].forEach(([value, label]) => {
      const b = make("button", "pill clickable" + ((progress[node.id] || "") === value ? " active" : ""), label);
      b.type = "button";
      b.addEventListener("click", () => {
        if (value) progress[node.id] = value; else delete progress[node.id];
        saveProgress(); renderDetail(node);
      });
      controls.append(b);
    });
    statusRow.append(controls); detail.append(statusRow);

    const pre = make("div", "detail-row"); pre.append(make("strong", "", "前置关系"), relationPills(Array.from(incoming.get(node.id) || []))); detail.append(pre);
    const post = make("div", "detail-row"); post.append(make("strong", "", "后续关系"), relationPills(Array.from(outgoing.get(node.id) || []))); detail.append(post);

    const linked = linkedContent(node.title);
    const notes = make("div", "detail-row"); notes.append(make("strong", "", "关联 Blog / Notes"));
    const links = make("div", "link-list");
    linked.forEach(item => {
      const a = make("a", "pill clickable", `${item.collection === "notes" ? "笔记" : "Blog"} · ${item.title}`);
      a.href = item.url;
      links.append(a);
    });
    if (!linked.length) links.append(make("span", "muted", "还没有已发布的关联内容。"));
    notes.append(links); detail.append(notes);

    const notice = make("p", "muted", "这里不展示课程号、学分、学时、专业归属或原始培养方案来源。关系是面向学习导航的派生视图。" );
    detail.append(notice);
  }

  function svgEl(tag, attrs = {}) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, String(v)));
    return el;
  }

  function renderNetwork(focusId) {
    svg.replaceChildren();
    const prereqs = Array.from(incoming.get(focusId) || []).slice(0, 16);
    const dependents = Array.from(outgoing.get(focusId) || []).slice(0, 20);
    const neighborhood = [focusId, ...prereqs, ...dependents];
    const visible = new Set(neighborhood);
    const width = 900, height = 560, cx = width / 2, cy = height / 2;
    const positions = new Map([[focusId, [cx, cy]]]);

    prereqs.forEach((id, i) => {
      const angle = Math.PI * (0.58 + 0.84 * ((i + 0.5) / Math.max(prereqs.length, 1)));
      positions.set(id, [cx + Math.cos(angle) * 300, cy + Math.sin(angle) * 205]);
    });
    dependents.forEach((id, i) => {
      const angle = Math.PI * (-0.42 + 0.84 * ((i + 0.5) / Math.max(dependents.length, 1)));
      positions.set(id, [cx + Math.cos(angle) * 300, cy + Math.sin(angle) * 205]);
    });

    graph.edges.forEach(([from, to]) => {
      if (!visible.has(from) || !visible.has(to) || !positions.has(from) || !positions.has(to)) return;
      const [x1, y1] = positions.get(from), [x2, y2] = positions.get(to);
      svg.append(svgEl("line", { x1, y1, x2, y2, class: "net-edge" + (to === focusId ? " incoming" : "") }));
    });

    neighborhood.forEach(id => {
      const node = nodesById.get(id); if (!node) return;
      const [x, y] = positions.get(id);
      const group = svgEl("g", { class: "net-node" + (id === focusId ? " focus" : ""), tabindex: 0, role: "button", "aria-label": node.title });
      group.append(svgEl("circle", { cx: x, cy: y, r: id === focusId ? 17 : 11 }));
      const text = svgEl("text", { x: x + 16, y: y + 4 });
      text.textContent = node.title.length > 16 ? node.title.slice(0, 15) + "…" : node.title;
      group.append(text);
      group.addEventListener("click", () => selectCourse(id, true));
      group.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); selectCourse(id, true); } });
      svg.append(group);
    });
  }

  function selectCourse(id, updateUrl) {
    const node = nodesById.get(id); if (!node) return;
    selected = id;
    if (updateUrl) setUrlFor(node);
    renderResults(); renderDetail(node); renderNetwork(id);
  }

  function indexGraph(data) {
    nodesById = new Map(data.nodes.map(n => [n.id, n]));
    incoming = new Map(data.nodes.map(n => [n.id, new Set()]));
    outgoing = new Map(data.nodes.map(n => [n.id, new Set()]));
    data.edges.forEach(([from, to]) => {
      if (!nodesById.has(from) || !nodesById.has(to)) return;
      outgoing.get(from).add(to); incoming.get(to).add(from);
    });
  }

  Promise.all([
    fetch("data/learning-graph.json").then(r => { if (!r.ok) throw new Error(`graph HTTP ${r.status}`); return r.json(); }),
    fetch("data/content-index.json").then(r => { if (!r.ok) throw new Error(`content HTTP ${r.status}`); return r.json(); })
  ]).then(([g, c]) => {
    graph = g; content = c; indexGraph(g);
    Array.from(new Set(g.nodes.map(n => n.area))).sort((a,b) => a.localeCompare(b, "zh-CN")).forEach(value => {
      const option = make("option", "", value); option.value = value; area.append(option);
    });
    search.addEventListener("input", renderResults); area.addEventListener("change", renderResults);
    renderStats(); renderResults();
    const q = new URLSearchParams(location.search).get("q");
    const initial = q && g.nodes.find(n => n.title === q) || q && g.nodes.find(n => n.title.includes(q)) || g.nodes[0];
    if (q) search.value = q;
    if (initial) selectCourse(initial.id, false);
  }).catch(err => {
    results.replaceChildren(make("div", "error-box", `图谱加载失败：${err.message}`));
  });
})();
