from __future__ import annotations


def render_chat_page() -> str:
    return """<!DOCTYPE html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Phase 3 On-Call Assistant</title>
    <style>
      :root {
        --bg: #f7f4ec;
        --panel: #fffdf8;
        --ink: #172126;
        --muted: #5d6b73;
        --accent: #0f766e;
        --accent-2: #d97706;
        --line: #d8d2c4;
      }
      * { box-sizing: border-box; }
      body {
        margin: 0;
        min-height: 100vh;
        background:
          radial-gradient(circle at top left, rgba(217, 119, 6, 0.18), transparent 28%),
          radial-gradient(circle at bottom right, rgba(15, 118, 110, 0.18), transparent 26%),
          var(--bg);
        color: var(--ink);
        font-family: Georgia, "Noto Serif SC", "Source Han Serif SC", serif;
      }
      .shell {
        max-width: 1100px;
        margin: 0 auto;
        padding: 32px 20px 40px;
      }
      .hero {
        display: grid;
        grid-template-columns: 1.2fr 0.8fr;
        gap: 18px;
        margin-bottom: 22px;
      }
      .card {
        background: rgba(255, 253, 248, 0.95);
        border: 1px solid var(--line);
        border-radius: 22px;
        padding: 22px;
        box-shadow: 0 14px 36px rgba(23, 33, 38, 0.08);
      }
      h1 {
        margin: 0 0 10px;
        font-size: clamp(2rem, 4vw, 3rem);
        line-height: 1.05;
      }
      .subtitle {
        margin: 0;
        color: var(--muted);
        font-size: 1.02rem;
        line-height: 1.6;
      }
      .chip {
        display: inline-flex;
        align-items: center;
        padding: 8px 12px;
        border-radius: 999px;
        border: 1px solid rgba(15, 118, 110, 0.2);
        color: var(--accent);
        background: rgba(15, 118, 110, 0.08);
        font-size: 0.92rem;
      }
      .layout {
        display: grid;
        grid-template-columns: 1.5fr 0.9fr;
        gap: 18px;
      }
      .history {
        display: flex;
        flex-direction: column;
        gap: 14px;
        min-height: 520px;
      }
      .composer {
        display: grid;
        gap: 12px;
      }
      textarea {
        width: 100%;
        min-height: 110px;
        resize: vertical;
        border-radius: 16px;
        border: 1px solid var(--line);
        background: #fff;
        padding: 16px;
        font: inherit;
        color: var(--ink);
      }
      button {
        appearance: none;
        border: 0;
        border-radius: 999px;
        padding: 12px 18px;
        background: linear-gradient(135deg, var(--accent), #155e75);
        color: #fff;
        font: inherit;
        font-weight: 700;
        cursor: pointer;
      }
      button:disabled {
        opacity: 0.6;
        cursor: wait;
      }
      .message {
        border-radius: 18px;
        padding: 16px 18px;
        background: #fff;
        border: 1px solid var(--line);
      }
      .message.user {
        background: rgba(15, 118, 110, 0.08);
      }
      .meta {
        font-size: 0.85rem;
        color: var(--muted);
        margin-bottom: 8px;
        letter-spacing: 0.02em;
        text-transform: uppercase;
      }
      .content {
        white-space: pre-wrap;
        line-height: 1.65;
      }
      .trace-list {
        display: grid;
        gap: 10px;
      }
      .trace-item {
        border-radius: 14px;
        padding: 12px 14px;
        background: rgba(23, 33, 38, 0.04);
        border: 1px solid rgba(23, 33, 38, 0.08);
      }
      .trace-item code {
        font-size: 0.95rem;
      }
      .sources {
        margin-top: 12px;
        color: var(--muted);
        font-size: 0.92rem;
      }
      .status {
        color: var(--muted);
        font-size: 0.95rem;
      }
      @media (max-width: 900px) {
        .hero,
        .layout {
          grid-template-columns: 1fr;
        }
      }
    </style>
  </head>
  <body>
    <div class="shell">
      <section class="hero">
        <div class="card">
          <div class="chip">Phase 3 / On-Call Agent</div>
          <h1>Grounded SOP Assistant</h1>
          <p class="subtitle">
            输入值班问题，系统会先定位相关 SOP，再展示 <code>readFile(...)</code> 工具调用过程，
            最后返回基于文档证据的处置流程。
          </p>
        </div>
        <div class="card">
          <div class="meta">Validation Hints</div>
          <div class="content">试试这些问题：
1. 数据库主从延迟超过30秒怎么处理？
2. 服务 OOM 了怎么办？
3. P0 故障的响应流程是什么？
4. 怀疑有人入侵了系统
5. 推荐结果质量下降了</div>
        </div>
      </section>

      <section class="layout">
        <div class="card">
          <div id="history" class="history">
            <div class="message">
              <div class="meta">System</div>
              <div class="content">输入 On-Call 问题后，系统会返回回答、工具轨迹和来源文件。</div>
            </div>
          </div>
          <div class="composer">
            <textarea id="message" placeholder="例如：数据库主从延迟超过30秒怎么处理？"></textarea>
            <div style="display:flex; gap:12px; align-items:center; justify-content:space-between;">
              <div id="status" class="status">Ready.</div>
              <button id="send">Send</button>
            </div>
          </div>
        </div>

        <aside class="card">
          <div class="meta">Latest Tool Trace</div>
          <div id="trace" class="trace-list">
            <div class="trace-item">尚未执行工具调用。</div>
          </div>
        </aside>
      </section>
    </div>

    <script>
      const historyEl = document.getElementById("history");
      const traceEl = document.getElementById("trace");
      const statusEl = document.getElementById("status");
      const inputEl = document.getElementById("message");
      const sendEl = document.getElementById("send");
      let sessionId = "";

      function escapeHtml(value) {
        return value
          .replaceAll("&", "&amp;")
          .replaceAll("<", "&lt;")
          .replaceAll(">", "&gt;")
          .replaceAll('"', "&quot;")
          .replaceAll("'", "&#39;");
      }

      function appendMessage(role, content, sources, metaText) {
        const wrapper = document.createElement("div");
        wrapper.className = `message ${role}`;
        const sourceText = sources && sources.length
          ? `<div class="sources">Sources: ${sources.map((item) => escapeHtml(item.filename)).join(", ")}</div>`
          : "";
        const extraMeta = metaText ? ` · ${escapeHtml(metaText)}` : "";
        wrapper.innerHTML = `
          <div class="meta">${role === "user" ? "User" : "Assistant"}${extraMeta}</div>
          <div class="content">${escapeHtml(content)}</div>
          ${sourceText}
        `;
        historyEl.appendChild(wrapper);
        historyEl.scrollTop = historyEl.scrollHeight;
      }

      function renderTrace(items) {
        if (!items || !items.length) {
          traceEl.innerHTML = '<div class="trace-item">尚未执行工具调用。</div>';
          return;
        }
        traceEl.innerHTML = items.map((item) => `
          <div class="trace-item">
            <div class="meta">${escapeHtml(item.type)}</div>
            <code>${escapeHtml(item.tool)}("${escapeHtml(item.input)}")</code>
            ${item.output_preview ? `<div class="sources">${escapeHtml(item.output_preview)}</div>` : ""}
          </div>
        `).join("");
      }

      async function sendMessage() {
        const message = inputEl.value.trim();
        if (!message) {
          statusEl.textContent = "Message cannot be empty.";
          return;
        }
        sendEl.disabled = true;
        statusEl.textContent = "Thinking...";
        appendMessage("user", message);
        inputEl.value = "";
        try {
          const response = await fetch("/v3/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ sessionId, message }),
          });
          const payload = await response.json();
          if (!response.ok) {
            throw new Error(payload.error || "Request failed");
          }
          sessionId = payload.sessionId;
          appendMessage("assistant", payload.answer, payload.sources, `${payload.usedModel} / ${payload.mode}`);
          renderTrace(payload.toolTrace);
          statusEl.textContent = `Answered with ${payload.usedModel} (${payload.mode}).`;
        } catch (error) {
          appendMessage("assistant", `Error: ${error.message}`);
          statusEl.textContent = "Request failed.";
        } finally {
          sendEl.disabled = false;
        }
      }

      sendEl.addEventListener("click", sendMessage);
      inputEl.addEventListener("keydown", (event) => {
        if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
          sendMessage();
        }
      });
    </script>
  </body>
</html>
"""
