const STORAGE_KEY = "diagnolens_chats_v1";
const ACTIVE_CHAT_KEY = "diagnolens_active_chat_v1";
const USER_NAME_KEY = "diagnolens_user_name_v1";

function resolveApiBase() {
  const metaBase = document.querySelector('meta[name="api-base"]')?.getAttribute('content')?.trim();
  if (metaBase) return metaBase.replace(/\/+$/, '');
  if (window.DIAGNOLENS_API_BASE) return String(window.DIAGNOLENS_API_BASE).replace(/\/+$/, '');

  const isLocal = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';
  return isLocal && window.location.port !== '8000' ? 'http://127.0.0.1:8000' : '';
}

export const API_BASE = resolveApiBase();

export const generateId = () => Math.random().toString(36).slice(2, 11);

export const createNewChat = () => ({
  id: generateId(),
  title: "New Chat",
  messages: [],
  createdAt: new Date().toISOString(),
  updatedAt: new Date().toISOString(),
});

function parseStoredChats(json) {
  try {
    const data = JSON.parse(json);
    if (!Array.isArray(data) || data.length === 0) return [createNewChat()];
    return data;
  } catch (_) {
    return [createNewChat()];
  }
}

export function loadChats() {
  const stored = localStorage.getItem(STORAGE_KEY);
  return stored ? parseStoredChats(stored) : [createNewChat()];
}

export function loadActiveChatId(chats) {
  const savedActive = localStorage.getItem(ACTIVE_CHAT_KEY);
  if (savedActive && chats.some(c => c.id === savedActive)) return savedActive;
  return chats[0].id;
}

export function saveChatState(chats, activeChatId) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(chats));
  localStorage.setItem(ACTIVE_CHAT_KEY, activeChatId);
}

export function loadUserName() {
  return localStorage.getItem(USER_NAME_KEY) || "";
}

export function saveUserName(name) {
  if (name) localStorage.setItem(USER_NAME_KEY, name);
}
