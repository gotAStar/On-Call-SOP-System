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
        --hover: rgba(15, 118, 110, 0.08);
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
        max-width: 1320px;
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
        grid-template-columns: 0.8fr 1.65fr;
        gap: 18px;
      }
      .history-list,
      .chat-history {
        display: grid;
        gap: 10px;
      }
      .chat-history {
        min-height: 520px;
        align-content: start;
      }
      .composer {
        display: grid;
        gap: 12px;
        margin-top: 16px;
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
      .ghost-button {
        background: transparent;
        border: 1px solid var(--line);
        color: var(--ink);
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
      .message.assistant.streaming {
        border-color: rgba(15, 118, 110, 0.35);
        box-shadow: inset 0 0 0 1px rgba(15, 118, 110, 0.08);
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
      .tool-trace {
        display: grid;
        gap: 8px;
        margin-top: 12px;
        padding-top: 12px;
        border-top: 1px dashed rgba(23, 33, 38, 0.14);
      }
      .trace-title {
        margin: 0;
        font-size: 0.82rem;
        letter-spacing: 0.03em;
        text-transform: uppercase;
        color: var(--muted);
      }
      .trace-item,
      .session-item {
        border-radius: 14px;
        padding: 12px 14px;
        background: rgba(23, 33, 38, 0.04);
        border: 1px solid rgba(23, 33, 38, 0.08);
      }
      .trace-item code {
        font-size: 0.95rem;
      }
      .session-item {
        text-align: left;
        cursor: pointer;
      }
      .session-item.active,
      .session-item:hover {
        background: var(--hover);
        border-color: rgba(15, 118, 110, 0.25);
      }
      .session-title {
        font-weight: 700;
        margin-bottom: 6px;
      }
      .session-preview,
      .sources {
        margin-top: 8px;
        color: var(--muted);
        font-size: 0.92rem;
      }
      .status {
        color: var(--muted);
        font-size: 0.95rem;
      }
      .toolbar {
        display: flex;
        gap: 12px;
        align-items: center;
        justify-content: space-between;
      }
      @media (max-width: 1100px) {
        .layout {
          grid-template-columns: 1fr;
        }
      }
      @media (max-width: 900px) {
        .hero {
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
            输入值班问题后，系统会先定位相关 SOP，再按真实执行顺序展示 <code>readFile(...)</code> 工具调用，
            并把回答与对应轨迹一起保留在聊天记录中。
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
        <aside class="card">
          <div class="toolbar">
            <div class="meta" style="margin:0;">Chat History</div>
            <button id="new-chat" class="ghost-button" type="button">New Chat</button>
          </div>
          <div id="session-list" class="history-list" style="margin-top:14px;">
            <div class="session-item">尚无历史会话。</div>
          </div>
        </aside>

        <div class="card">
          <div id="history" class="chat-history">
            <div class="message">
              <div class="meta">System</div>
              <div class="content">输入 On-Call 问题后，系统会按顺序显示用户消息、工具轨迹和助手回答。</div>
            </div>
          </div>
          <div class="composer">
            <textarea id="message" placeholder="例如：数据库主从延迟超过30秒怎么处理？"></textarea>
            <div style="display:flex; gap:12px; align-items:center; justify-content:space-between;">
              <div id="status" class="status">Ready.</div>
              <button id="send" type="button">Send</button>
            </div>
          </div>
        </div>
      </section>
    </div>

    <script>
      const historyEl = document.getElementById("history");
      const statusEl = document.getElementById("status");
      const inputEl = document.getElementById("message");
      const sendEl = document.getElementById("send");
      const sessionListEl = document.getElementById("session-list");
      const newChatEl = document.getElementById("new-chat");
      let sessionId = "";
      let activeAssistantView = null;

      function escapeHtml(value) {
        return String(value ?? "")
          .replaceAll("&", "&amp;")
          .replaceAll("<", "&lt;")
          .replaceAll(">", "&gt;")
          .replaceAll('"', "&quot;")
          .replaceAll("'", "&#39;");
      }

      function renderEmptyConversation() {
        historyEl.innerHTML = `
          <div class="message">
            <div class="meta">System</div>
            <div class="content">输入 On-Call 问题后，系统会按顺序显示用户消息、工具轨迹和助手回答。</div>
          </div>
        `;
      }

      function buildTraceItem(item) {
        return `
          <div class="trace-item">
            <div class="meta">${escapeHtml(item.type)}</div>
            <code>${escapeHtml(item.tool)}("${escapeHtml(item.input)}")</code>
            ${item.outputPreview ? `<div class="sources">${escapeHtml(item.outputPreview)}</div>` : ""}
          </div>
        `;
      }

      function ensureTraceContainer(messageEl) {
        let traceEl = messageEl.querySelector(".tool-trace");
        if (traceEl) {
          return traceEl;
        }
        traceEl = document.createElement("div");
        traceEl.className = "tool-trace";
        traceEl.innerHTML = '<div class="trace-title">Tool Trace</div>';
        messageEl.appendChild(traceEl);
        return traceEl;
      }

      function appendTraceItem(messageEl, item) {
        const traceEl = ensureTraceContainer(messageEl);
        traceEl.insertAdjacentHTML("beforeend", buildTraceItem(item));
      }

      function createMessage(role, content, sources, metaText) {
        const wrapper = document.createElement("div");
        wrapper.className = `message ${role}`;
        const sourceText = sources && sources.length
          ? `<div class="sources">Sources: ${sources.map((item) => escapeHtml(item.filename)).join(", ")}</div>`
          : "";
        const extraMeta = metaText ? ` 路 ${escapeHtml(metaText)}` : "";
        wrapper.innerHTML = `
          <div class="meta">${role === "user" ? "User" : "Assistant"}${extraMeta}</div>
          <div class="content">${escapeHtml(content)}</div>
          ${sourceText}
        `;
        return wrapper;
      }

      function appendMessage(role, content, sources, metaText, toolTrace) {
        const wrapper = createMessage(role, content, sources, metaText);
        if (role === "assistant" && toolTrace && toolTrace.length) {
          for (const item of toolTrace) {
            appendTraceItem(wrapper, item);
          }
        }
        historyEl.appendChild(wrapper);
        historyEl.scrollTop = historyEl.scrollHeight;
        return wrapper;
      }

      function startStreamingAssistant() {
        const wrapper = createMessage("assistant", "", [], "streaming");
        wrapper.classList.add("streaming");
        historyEl.appendChild(wrapper);
        historyEl.scrollTop = historyEl.scrollHeight;
        activeAssistantView = {
          wrapper,
          metaEl: wrapper.querySelector(".meta"),
          contentEl: wrapper.querySelector(".content"),
          toolTrace: [],
        };
        return activeAssistantView;
      }

      function appendAssistantDelta(delta) {
        if (!activeAssistantView) {
          startStreamingAssistant();
        }
        activeAssistantView.contentEl.textContent += delta || "";
        historyEl.scrollTop = historyEl.scrollHeight;
      }

      function appendActiveToolEvent(item) {
        if (!activeAssistantView) {
          startStreamingAssistant();
        }
        activeAssistantView.toolTrace.push(item);
        appendTraceItem(activeAssistantView.wrapper, item);
        historyEl.scrollTop = historyEl.scrollHeight;
      }

      function completeStreamingAssistant(payload) {
        if (!activeAssistantView) {
          appendMessage(
            "assistant",
            payload.answer || "",
            payload.sources || [],
            `${payload.usedModel || "unknown"} / ${payload.mode || "unknown"}`,
            payload.toolTrace || [],
          );
          return;
        }
        activeAssistantView.wrapper.classList.remove("streaming");
        activeAssistantView.metaEl.textContent = `Assistant 路 ${payload.usedModel} / ${payload.mode}`;
        activeAssistantView.contentEl.textContent = payload.answer || activeAssistantView.contentEl.textContent;

        const sourceText = payload.sources && payload.sources.length
          ? `Sources: ${payload.sources.map((item) => item.filename).join(", ")}`
          : "";
        if (sourceText) {
          let sourcesEl = activeAssistantView.wrapper.querySelector(".sources");
          if (!sourcesEl) {
            sourcesEl = document.createElement("div");
            sourcesEl.className = "sources";
            activeAssistantView.wrapper.appendChild(sourcesEl);
          }
          sourcesEl.textContent = sourceText;
        }
        activeAssistantView = null;
        historyEl.scrollTop = historyEl.scrollHeight;
      }

      function renderConversation(turns) {
        renderEmptyConversation();
        for (const turn of turns || []) {
          appendMessage(turn.role, turn.content, [], "", turn.toolTrace || []);
        }
      }

      function setActiveSession(nextSessionId) {
        sessionId = nextSessionId || "";
        for (const node of sessionListEl.querySelectorAll(".session-item")) {
          if (node.dataset.sessionId === sessionId && sessionId) {
            node.classList.add("active");
          } else {
            node.classList.remove("active");
          }
        }
      }

      async function loadHistoryList() {
        const response = await fetch("/v3/history");
        const payload = await response.json();
        const sessions = payload.sessions || [];
        if (!sessions.length) {
          sessionListEl.innerHTML = '<div class="session-item">尚无历史会话。</div>';
          return;
        }
        sessionListEl.innerHTML = sessions.map((item) => `
          <button class="session-item" type="button" data-session-id="${escapeHtml(item.sessionId)}">
            <div class="session-title">${escapeHtml(item.title || item.sessionId)}</div>
            <div class="session-preview">${escapeHtml(item.preview || "No preview")}</div>
            <div class="sources">Turns: ${escapeHtml(item.turnCount)}</div>
          </button>
        `).join("");
        setActiveSession(sessionId);
        for (const button of sessionListEl.querySelectorAll(".session-item[data-session-id]")) {
          button.addEventListener("click", async () => {
            await loadConversation(button.dataset.sessionId || "");
          });
        }
      }

      async function loadConversation(nextSessionId) {
        if (!nextSessionId) {
          return;
        }
        statusEl.textContent = "Loading history...";
        try {
          const response = await fetch(`/v3/history/${encodeURIComponent(nextSessionId)}`);
          const payload = await response.json();
          if (!response.ok) {
            throw new Error(payload.error || "Failed to load session");
          }
          setActiveSession(payload.sessionId);
          activeAssistantView = null;
          renderConversation(payload.history || []);
          statusEl.textContent = "History loaded.";
        } catch (error) {
          statusEl.textContent = "History load failed.";
          appendMessage("assistant", `Error: ${error.message}`);
        }
      }

      function resetConversation() {
        sessionId = "";
        activeAssistantView = null;
        renderEmptyConversation();
        inputEl.value = "";
        statusEl.textContent = "Ready.";
        setActiveSession("");
      }

      async function readNdjsonStream(response, onEvent) {
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        while (true) {
          const { value, done } = await reader.read();
          if (done) {
            break;
          }
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split("\\n");
          buffer = lines.pop() || "";
          for (const line of lines) {
            const trimmed = line.trim();
            if (!trimmed) {
              continue;
            }
            await onEvent(JSON.parse(trimmed));
          }
        }
        const rest = buffer.trim();
        if (rest) {
          await onEvent(JSON.parse(rest));
        }
      }

      async function sendMessage() {
        const message = inputEl.value.trim();
        if (!message) {
          statusEl.textContent = "Message cannot be empty.";
          return;
        }
        sendEl.disabled = true;
        statusEl.textContent = "Thinking...";
        if (!sessionId) {
          renderEmptyConversation();
        }
        appendMessage("user", message);
        inputEl.value = "";
        startStreamingAssistant();
        try {
          const response = await fetch("/v3/chat/stream", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ sessionId, message }),
          });
          if (!response.ok) {
            const payload = await response.json().catch(() => ({}));
            throw new Error(payload.error || "Request failed");
          }
          await readNdjsonStream(response, async (event) => {
            if (event.type === "turn_started") {
              setActiveSession(event.sessionId || sessionId);
              statusEl.textContent = "Running tools...";
              return;
            }
            if (event.type === "tool_call" || event.type === "tool_result") {
              appendActiveToolEvent(event);
              statusEl.textContent = "Tool activity received.";
              return;
            }
            if (event.type === "assistant_delta") {
              appendAssistantDelta(event.delta || "");
              statusEl.textContent = "Streaming answer...";
              return;
            }
            if (event.type === "turn_completed") {
              setActiveSession(event.sessionId || sessionId);
              completeStreamingAssistant(event);
              statusEl.textContent = `Answered with ${event.usedModel} (${event.mode}).`;
              return;
            }
            if (event.type === "history_snapshot") {
              setActiveSession(event.sessionId || sessionId);
              return;
            }
            if (event.type === "error") {
              throw new Error(event.error || "Request failed");
            }
          });
          await loadHistoryList();
        } catch (error) {
          if (activeAssistantView) {
            activeAssistantView.wrapper.remove();
            activeAssistantView = null;
          }
          appendMessage("assistant", `Error: ${error.message}`);
          statusEl.textContent = "Request failed.";
        } finally {
          sendEl.disabled = false;
        }
      }

      sendEl.addEventListener("click", sendMessage);
      newChatEl.addEventListener("click", resetConversation);
      inputEl.addEventListener("keydown", (event) => {
        if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
          sendMessage();
        }
      });

      loadHistoryList().catch((error) => {
        statusEl.textContent = "History init failed.";
        console.error(error);
      });
    </script>
  </body>
</html>
"""
