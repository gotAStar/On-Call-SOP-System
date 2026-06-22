from __future__ import annotations


def render_search_page() -> str:
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Phase 2 Semantic Search</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f4efe7;
      --bg-soft: #eef4f1;
      --panel: rgba(255, 255, 255, 0.92);
      --text: #182327;
      --muted: #5f6d72;
      --accent: #146c5a;
      --accent-soft: #dceee8;
      --border: rgba(20, 108, 90, 0.16);
      --shadow: 0 16px 36px rgba(24, 35, 39, 0.08);
    }

    * {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      color: var(--text);
      background:
        radial-gradient(circle at top right, rgba(20, 108, 90, 0.14), transparent 30%),
        linear-gradient(180deg, var(--bg) 0%, var(--bg-soft) 100%);
      min-height: 100vh;
    }

    .wrap {
      max-width: 980px;
      margin: 0 auto;
      padding: 44px 20px 80px;
    }

    .hero {
      display: grid;
      gap: 14px;
      margin-bottom: 24px;
    }

    .eyebrow {
      display: inline-flex;
      width: fit-content;
      padding: 8px 12px;
      border-radius: 999px;
      background: var(--accent-soft);
      color: var(--accent);
      font-size: 13px;
      font-weight: 700;
      letter-spacing: 0.04em;
      text-transform: uppercase;
    }

    .title {
      margin: 0;
      font-size: clamp(34px, 6vw, 52px);
      line-height: 0.95;
      letter-spacing: -0.05em;
    }

    .subtitle {
      margin: 0;
      max-width: 720px;
      color: var(--muted);
      line-height: 1.7;
      font-size: 16px;
    }

    .panel {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 24px;
      box-shadow: var(--shadow);
      backdrop-filter: blur(10px);
      padding: 20px;
    }

    .searchbar {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 12px;
      margin: 0;
    }

    input {
      width: 100%;
      padding: 17px 18px;
      font-size: 16px;
      border: 1px solid var(--border);
      border-radius: 16px;
      background: #ffffff;
      color: var(--text);
      outline: none;
    }

    input:focus {
      border-color: rgba(20, 108, 90, 0.45);
      box-shadow: 0 0 0 4px rgba(20, 108, 90, 0.1);
    }

    button {
      border: 0;
      border-radius: 16px;
      padding: 17px 22px;
      background: linear-gradient(135deg, #146c5a 0%, #0f8a5d 100%);
      color: #fff;
      font-size: 15px;
      font-weight: 700;
      cursor: pointer;
    }

    button:hover {
      filter: brightness(1.03);
    }

    .chips {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 16px;
    }

    .chip {
      border: 1px solid var(--border);
      background: #fff;
      color: var(--text);
      border-radius: 999px;
      padding: 9px 12px;
      font-size: 13px;
      cursor: pointer;
    }

    .status {
      margin: 18px 2px 0;
      color: var(--muted);
      min-height: 22px;
    }

    .results {
      display: grid;
      gap: 14px;
      margin-top: 20px;
    }

    .card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 18px 18px 16px;
      box-shadow: 0 10px 24px rgba(24, 35, 39, 0.05);
      animation: rise 180ms ease-out;
    }

    .card-head {
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 10px;
    }

    .card h3 {
      margin: 0;
      font-size: 19px;
    }

    .score {
      color: var(--accent);
      font-weight: 700;
      font-size: 13px;
      white-space: nowrap;
    }

    .snippet {
      margin: 0;
      line-height: 1.68;
    }

    .meta {
      margin-top: 12px;
      color: var(--muted);
      font-size: 13px;
    }

    @keyframes rise {
      from {
        opacity: 0;
        transform: translateY(6px);
      }
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }

    @media (max-width: 720px) {
      .searchbar {
        grid-template-columns: 1fr;
      }

      button {
        width: 100%;
      }

      .card-head {
        flex-direction: column;
        align-items: flex-start;
      }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <section class="hero">
      <div class="eyebrow">Phase 2 Semantic Search</div>
      <h1 class="title">让故障描述和 SOP 真正对上号</h1>
      <p class="subtitle">输入自然语言描述，系统会结合关键词检索、向量检索、RRF 融合和交叉编码器重排，返回最相关的 On-Call SOP。</p>
    </section>

    <section class="panel">
      <form id="search-form" class="searchbar">
        <input id="query" type="text" placeholder="例如：服务器挂了 / 黑客攻击 / 机器学习模型出问题" autocomplete="off" />
        <button type="submit">语义搜索</button>
      </form>
      <div class="chips">
        <button type="button" class="chip" data-query="服务器挂了">服务器挂了</button>
        <button type="button" class="chip" data-query="黑客攻击">黑客攻击</button>
        <button type="button" class="chip" data-query="机器学习模型出问题">机器学习模型出问题</button>
      </div>
      <div id="status" class="status">输入一句自然语言描述，系统会返回最相关的 3 份 SOP。</div>
    </section>

    <section id="results" class="results"></section>
  </div>

  <script>
    const form = document.getElementById('search-form');
    const queryInput = document.getElementById('query');
    const status = document.getElementById('status');
    const results = document.getElementById('results');
    const chips = document.querySelectorAll('.chip');

    function escapeHtml(value) {
      return value
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;')
        .replaceAll("'", '&#39;');
    }

    function renderResults(items) {
      results.innerHTML = items.map((item, index) => `
        <article class="card">
          <div class="card-head">
            <h3>${index + 1}. ${escapeHtml(item.title)}</h3>
            <div class="score">Score ${Number(item.score).toFixed(3)}</div>
          </div>
          <p class="snippet">${escapeHtml(item.snippet)}</p>
          <div class="meta">ID: ${escapeHtml(item.id)}</div>
        </article>
      `).join('');
    }

    async function runSearch(query) {
      status.textContent = '检索中，请稍候…首次加载模型可能会更慢一些。';
      results.innerHTML = '';
      try {
        const response = await fetch(`/v2/search?q=${encodeURIComponent(query)}`);
        const payload = await response.json();
        if (!response.ok) {
          throw new Error(payload.error || 'Search failed');
        }
        if (!payload.results.length) {
          status.textContent = '没有找到相关 SOP，请换一种描述方式再试试。';
          return;
        }
        status.textContent = `已返回 ${payload.results.length} 条结果。`;
        renderResults(payload.results);
      } catch (error) {
        status.textContent = error.message || 'Search failed';
      }
    }

    form.addEventListener('submit', (event) => {
      event.preventDefault();
      const query = queryInput.value.trim();
      if (!query) {
        status.textContent = '先输入一句自然语言描述。';
        results.innerHTML = '';
        return;
      }
      runSearch(query);
    });

    chips.forEach((chip) => {
      chip.addEventListener('click', () => {
        const value = chip.getAttribute('data-query') || '';
        queryInput.value = value;
        runSearch(value);
      });
    });
  </script>
</body>
</html>"""
