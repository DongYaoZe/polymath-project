(() => {
  "use strict";
  const search = document.getElementById("content-search");
  const results = document.getElementById("content-results");
  const tags = document.getElementById("tag-filter");
  const collectionButtons = Array.from(document.querySelectorAll("[data-collection]"));
  let items = [];
  let collection = "";
  let activeTag = new URLSearchParams(location.search).get("tag") || "";

  function make(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined) el.textContent = text;
    return el;
  }

  function haystack(item) {
    return [item.title, item.summary, ...(item.tags || []), ...(item.courses || [])].join(" ").toLocaleLowerCase();
  }

  function renderTags() {
    tags.replaceChildren();
    const counts = new Map();
    items.forEach(item => (item.tags || []).forEach(tag => counts.set(tag, (counts.get(tag) || 0) + 1)));
    Array.from(counts.entries()).sort((a,b) => b[1] - a[1] || a[0].localeCompare(b[0], "zh-CN")).slice(0, 30).forEach(([tag, count]) => {
      const button = make("button", tag === activeTag ? "active" : "", `#${tag} ${count}`);
      button.type = "button";
      button.addEventListener("click", () => {
        activeTag = activeTag === tag ? "" : tag;
        const url = new URL(location.href);
        if (activeTag) url.searchParams.set("tag", activeTag); else url.searchParams.delete("tag");
        history.replaceState(null, "", url);
        renderTags(); renderResults();
      });
      tags.append(button);
    });
  }

  function renderResults() {
    results.replaceChildren();
    const q = search.value.trim().toLocaleLowerCase();
    const filtered = items.filter(item => (!collection || item.collection === collection) && (!activeTag || (item.tags || []).includes(activeTag)) && (!q || haystack(item).includes(q)));
    filtered.forEach(item => {
      const article = make("article", "content-card");
      article.append(make("div", "eyebrow", `${item.collection === "notes" ? "笔记" : "Blog"} · ${item.published}`));
      const h = make("h3"); const a = make("a", "", item.title); a.href = item.url; h.append(a); article.append(h);
      article.append(make("p", "", item.summary || "暂无摘要"));
      const tagBox = make("div", "tags");
      (item.tags || []).forEach(tag => tagBox.append(make("span", "tag", `#${tag}`)));
      article.append(tagBox);
      if ((item.courses || []).length) {
        const courseBox = make("div", "link-list");
        item.courses.slice(0, 6).forEach(course => {
          const link = make("a", "pill", course); link.href = `graph.html?q=${encodeURIComponent(course)}`; courseBox.append(link);
        });
        article.append(courseBox);
      }
      results.append(article);
    });
    if (!filtered.length) results.append(make("p", "muted", "没有匹配的已发布内容。"));
  }

  collectionButtons.forEach(button => button.addEventListener("click", () => {
    collection = button.dataset.collection || "";
    collectionButtons.forEach(b => b.classList.toggle("active", b === button));
    renderResults();
  }));
  search.addEventListener("input", renderResults);

  fetch("data/content-index.json").then(r => {
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  }).then(data => { items = data; renderTags(); renderResults(); }).catch(err => {
    results.replaceChildren(make("div", "error-box", `内容索引加载失败：${err.message}`));
  });
})();
