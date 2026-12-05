import { registerChatActions } from './js/chatActions.js';
import { fetchProfile, sendChatTurn } from './js/chatApi.js';
import { getDomRefs, initSidebarControls, mountSidebars } from './js/sidebar.js';
import {
  createNewChat,
  generateId,
  loadActiveChatId,
  loadChats,
  loadUserName,
  saveChatState,
  saveUserName,
} from './js/storage.js';
import {
  initTheme,
  NAME_PROMPT_GREETING,
  renderChatList,
  renderFilesPreview,
  renderMessages,
} from './js/ui.js';

let chats = loadChats();
let activeChatId = loadActiveChatId(chats);
let userName = loadUserName();
let uploadedFiles = [];
let isGenerating = false;
let editingChatId = null;
let dom = {};

const getActiveChat = () => chats.find(c => c.id === activeChatId) || chats[0];
const persist = () => saveChatState(chats, activeChatId);
const refreshList = () => renderChatList(dom, chats, activeChatId, editingChatId);
const refreshMessages = () => renderMessages(dom, getActiveChat(), userName);

function checkInputEmpty() {
  dom.btnSend.disabled = isGenerating || (!dom.chatTextarea.value.trim() && uploadedFiles.length === 0);
}

function handleNewChat() {
  const chat = createNewChat();
  chats = [chat, ...chats];
  activeChatId = chat.id;
  persist();
  refreshList();
  refreshMessages();
}

function init() {
  mountSidebars();
  dom = getDomRefs();
  initTheme(dom);
  initSidebarControls(dom);

  registerChatActions({
    getChats: () => chats,
    setChats: (v) => { chats = v; },
    getActiveChatId: () => activeChatId,
    setActiveChatId: (v) => { activeChatId = v; },
    getUploadedFiles: () => uploadedFiles,
    setUploadedFiles: (v) => { uploadedFiles = v; },
    setEditingChatId: (v) => { editingChatId = v; },
    renderFiles: () => renderFilesPreview(dom, uploadedFiles),
    checkInputEmpty,
    persist,
    refreshList,
    refreshMessages,
    closeMobileSidebar: () => dom.mobileSidebarContainer.classList.add('hidden'),
  });

  window.fastPrompt = (prompt) => {
    dom.chatTextarea.value = prompt;
    handleSend();
  };

  dom.chatTextarea.addEventListener('input', () => {
    dom.chatTextarea.style.height = 'auto';
    dom.chatTextarea.style.height = Math.min(dom.chatTextarea.scrollHeight, 160) + 'px';
    checkInputEmpty();
  });
  dom.chatTextarea.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
  });

  dom.btnAttach.addEventListener('click', () => dom.fileInput.click());
  dom.fileInput.addEventListener('change', (e) => {
    const files = Array.from(e.target.files);
    if (!files.length) return;
    uploadedFiles = [...uploadedFiles, ...files.map(f => ({
      id: generateId(), name: f.name, type: f.type, size: f.size, file: f,
    }))];
    dom.fileInput.value = '';
    renderFilesPreview(dom, uploadedFiles);
    checkInputEmpty();
  });

  dom.btnNewChatDesktop.addEventListener('click', handleNewChat);
  dom.btnNewChatMobile.addEventListener('click', () => {
    handleNewChat();
    dom.mobileSidebarContainer.classList.add('hidden');
  });
  dom.btnSend.addEventListener('click', handleSend);

  refreshList();
  refreshMessages();
  checkInputEmpty();
  window.lucide.createIcons();

  fetchProfile().then((remoteName) => {
    if (remoteName && remoteName !== userName) {
      userName = remoteName;
      saveUserName(remoteName);
      refreshMessages();
    }
  });
}

async function handleSend() {
  const content = dom.chatTextarea.value.trim();
  const currentFiles = [...uploadedFiles];
  if (!content && currentFiles.length === 0) return;

  isGenerating = true;
  checkInputEmpty();
  dom.chatTextarea.value = '';
  dom.chatTextarea.style.height = 'auto';
  uploadedFiles = [];
  renderFilesPreview(dom, uploadedFiles);

  const chatIdx = chats.findIndex(c => c.id === activeChatId);
  if (chatIdx === -1) {
    isGenerating = false;
    checkInputEmpty();
    return;
  }

  if (chats[chatIdx].messages.length === 0 && !userName) {
    chats[chatIdx].messages.push({
      id: generateId(), role: "assistant", content: NAME_PROMPT_GREETING, timestamp: new Date().toISOString(),
    });
  }

  const aiMsgId = generateId();
  chats[chatIdx].messages.push({
    id: generateId(),
    role: "user",
    content,
    files: currentFiles.map(f => ({ id: f.id, name: f.name, type: f.type, size: f.size })),
    timestamp: new Date().toISOString(),
  });
  if (chats[chatIdx].title === "New Chat") {
    chats[chatIdx].title = (content || currentFiles[0]?.name || "New Chat").slice(0, 40);
  }
  chats[chatIdx].messages.push({
    id: aiMsgId, role: "assistant", content: "", timestamp: new Date().toISOString(),
  });
  persist();
  refreshList();
  refreshMessages();

  try {
    await sendChatTurn({
      chat: chats[chatIdx],
      content,
      file: currentFiles[0]?.file,
      aiMsgId,
      messagesContainer: dom.messagesContainer,
      onSessionId: (bId) => { chats[chatIdx].backendId = bId; },
      onUserName: (name) => { userName = name; saveUserName(name); },
      onChunk: (fullResponse) => {
        const msgIdx = chats[chatIdx].messages.findIndex(m => m.id === aiMsgId);
        if (msgIdx !== -1) chats[chatIdx].messages[msgIdx].content = fullResponse;
      },
    });
  } catch (error) {
    const msgIdx = chats[chatIdx].messages.findIndex(m => m.id === aiMsgId);
    if (msgIdx !== -1) chats[chatIdx].messages[msgIdx].content = `Error: ${error.message}`;
  } finally {
    isGenerating = false;
    checkInputEmpty();
    persist();
    refreshMessages();
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}
