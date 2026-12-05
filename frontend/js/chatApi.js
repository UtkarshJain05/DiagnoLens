import { renderMarkdown } from './markdown.js';
import { API_BASE } from './storage.js';

export function deleteRemoteSession(backendId) {
  if (!backendId) return;
  fetch(`${API_BASE}/api/sessions/${backendId}`, { method: "DELETE" }).catch(() => {});
}

export async function fetchProfile() {
  try {
    const res = await fetch(`${API_BASE}/api/profile`);
    if (!res.ok) return "";
    const data = await res.json();
    return data.name || "";
  } catch (_) {
    return "";
  }
}

export async function sendChatTurn({
  chat,
  content,
  file,
  aiMsgId,
  messagesContainer,
  onSessionId,
  onUserName,
  onChunk,
}) {
  let uploadedContext = "";
  let uploadedContextId = "";
  let uploadedContentType = "";

  if (file) {
    const formData = new FormData();
    formData.append("file", file);
    const uploadRes = await fetch(`${API_BASE}/api/upload`, { method: "POST", body: formData });
    if (!uploadRes.ok) {
      const err = await uploadRes.json().catch(() => ({}));
      throw new Error(err.detail || "File upload failed");
    }
    const uploadData = await uploadRes.json();
    uploadedContextId = uploadData.context_id || "";
    uploadedContext = uploadedContextId ? "" : (uploadData.context || "");
    uploadedContentType = uploadData.content_type;
  }

  const chatRes = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message: content,
      session_id: chat.backendId || null,
      context: uploadedContext || undefined,
      context_id: uploadedContextId || undefined,
      content_type: uploadedContentType || undefined,
      analysis_depth: document.getElementById('select-depth-desktop')?.value || 'Detailed',
      include_differential: document.getElementById('toggle-diff-desktop')?.checked ?? true,
      patient_friendly: document.getElementById('toggle-patient-desktop')?.checked ?? false,
    }),
  });

  if (!chatRes.ok || !chatRes.body) throw new Error("Failed to get response");

  const reader = chatRes.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let fullResponse = "";
  let flushTimer = null;

  const flushStreamToDom = () => {
    flushTimer = null;
    const proseEl = document.getElementById(`prose-${aiMsgId}`);
    if (proseEl) {
      proseEl.innerHTML = renderMarkdown(fullResponse);
      messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }
  };

  const scheduleFlush = () => {
    if (flushTimer !== null) return;
    flushTimer = setTimeout(() => requestAnimationFrame(flushStreamToDom), 50);
  };

  const processLine = (line) => {
    if (!line.trimStart().startsWith("data: ")) return;
    const data = line.slice(line.indexOf("data: ") + 6);
    if (data.startsWith("SESSION_ID:")) {
      const bId = parseInt(data.split(":")[1], 10);
      if (!Number.isNaN(bId)) onSessionId(bId);
      return;
    }
    if (data.startsWith("USER_NAME:")) {
      const name = data.slice(10).trim();
      if (name) onUserName?.(name);
      return;
    }
    if (data.trim() === "[DONE]") return;

    fullResponse += data.replace(/\r/g, "\n");
    onChunk(fullResponse);
    scheduleFlush();
  };

  while (true) {
    const { done, value } = await reader.read();
    if (done) {
      if (buffer.trim()) processLine(buffer);
      break;
    }
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop();
    for (const line of lines) processLine(line);
  }
  if (flushTimer !== null) clearTimeout(flushTimer);
  flushStreamToDom();
}
