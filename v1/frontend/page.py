from __future__ import annotations


def render_search_page() -> str:
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Phase 1 Search</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f5f1e8;
      --panel: #ffffff;
      --text: #17202a;
      --muted: #5f6b7a;
      --accent: #1f6feb;
      --border: #d8dde6;
    }
    body {
      margin: 0;
      font-family: Arial, sans-serif;
      background: linear-gradient(180deg, #f4efe3 0%, #eef3f9 100%);
      color: var(--text);
    }
    .wrap {
      max-width: 960px;
      margin: 0 auto;
      padding: 40px 20px 80px;
    }
    .hero {
      display: grid;
      gap: 12px;
      margin-bottom: 24px;
    }
    .title {
      font-size: 40px;
      font-weight: 800;
      letter-spacing: -0.04em;
      margin: 0;
    }
    .subtitle {
      margin: 0;
      color: var(--muted);
      font-size: 16px;
      line-height: 1.5;
    }
    .searchbar {
      display: flex;
      gap: 10px;
      margin: 28px 0;
    }
    input {
      flex: 1;
      padding: 16px 18px;
      font-size: 16px;
      border: 1px solid var(--border);
      border-radius: 14px;
      background: var(--panel);
    }
    button {
      padding: 16px 22px;
      border: 0;
      border-radius: 14px;
      background: var(--accent);
      color: white;
      font-weight: 700;
      cursor: pointer;
    }
    .results {
      display: grid;
      gap: 14px;
    }
    .card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 18px;
      padding: 18px;
      box-shadow: 0 10px 30px rgba(18, 34, 68, 0.04);
    }
    .card h3 {
      margin: 0 0 8px;
      font-size: 18px;
    }
    .snippet {
      margin: 0;
      color: var(--text);
      line-height: 1.6;
    }
    .meta {
      margin-top: 10px;
      color: var(--muted);
      font-size: 13px;
    }
    .state {
      color: var(--muted);
      padding: 16px 0;
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <h1 class="title">On-Call SOP Search</h1>
      <p class="subtitle">Keyword search over the phase-1 SOP corpus. Search by terms like OOM, CDN, 故障, or literal symbols such as &amp;.</p>
    </div>
    <form id="search-form" class="searchbar">
      <input id="query" type="text" placeholder="Search SOP documents..." autocomplete="off" />
      <button type="submit">Search</button>
    </form>
    <div id="status" class="state">Enter a keyword to begin.</div>
    <div id="results" class="results"></div>
  </div>
  <script>
    const form = document.getElementById('search-form');
    const query = document.getElementById('query');
    const status = document.getElementById('status');
    const results = document.getElementById('results');

    async function runSearch(q) {
      status.textContent = 'Searching...';
      results.innerHTML = '';
      try {
        const response = await fetch(`/v1/search?q=${encodeURIComponent(q)}`);
        const data = await response.json();
        if (!response.ok) {
          throw new Error(data.error || 'Search failed');
        }
        if (!data.results.length) {
          status.textContent = 'No results found.';
          return;
        }
        status.textContent = `${data.results.length} result(s) found.`;
        results.innerHTML = data.results.map((item) => `
          <article class="card">
            <h3>${escapeHtml(item.title)}</h3>
            <p class="snippet">${escapeHtml(item.snippet)}</p>
            <div class="meta">ID: ${escapeHtml(item.id)} | Score: ${item.score}</div>
          </article>
        `).join('');
      } catch (err) {
        status.textContent = err.message;
      }
    }

    function escapeHtml(value) {
      return value
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;')
        .replaceAll("'", '&#39;');
    }

    form.addEventListener('submit', (event) => {
      event.preventDefault();
      const q = query.value.trim();
      if (!q) {
        status.textContent = 'Enter a keyword to begin.';
        results.innerHTML = '';
        return;
      }
      runSearch(q);
    });
  </script>
</body>
</html>"""
