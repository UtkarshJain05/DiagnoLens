import { deleteRemoteSession } from './chatApi.js';
import { createNewChat } from './storage.js';

export function registerChatActions(state) {
  window.removeFile = (id) => {
    state.setUploadedFiles(state.getUploadedFiles().filter(f => f.id !== id));
    state.renderFiles();
    state.checkInputEmpty();
  };

  window.selectChat = (id) => {
    state.setActiveChatId(id);
    state.persist();
    state.refreshList();
    state.refreshMessages();
    state.closeMobileSidebar();
  };

  window.deleteChat = (e, id) => {
    e.stopPropagation();
    let chats = state.getChats();
    const target = chats.find(c => c.id === id);
    deleteRemoteSession(target?.backendId);
    chats = chats.filter(c => c.id !== id);
    if (chats.length === 0) {
      const fresh = createNewChat();
      chats = [fresh];
      state.setActiveChatId(fresh.id);
    } else if (id === state.getActiveChatId()) {
      state.setActiveChatId(chats[0].id);
    }
    state.setChats(chats);
    state.persist();
    state.refreshList();
    state.refreshMessages();
  };

  window.startEditChat = (e, id) => {
    e.stopPropagation();
    state.setEditingChatId(id);
    state.refreshList();
    const input = document.getElementById(`edit-input-${id}`);
    if (input) { input.focus(); input.select(); }
  };

  window.confirmEditChat = (e, id) => {
    if (e) e.stopPropagation();
    const input = document.getElementById(`edit-input-${id}`);
    if (input?.value.trim()) {
      state.setChats(state.getChats().map(c => c.id === id ? { ...c, title: input.value.trim() } : c));
      state.persist();
    }
    state.setEditingChatId(null);
    state.refreshList();
  };

  window.cancelEditChat = (e) => {
    if (e) e.stopPropagation();
    state.setEditingChatId(null);
    state.refreshList();
  };

  window.handleEditKeydown = (e, id) => {
    if (e.key === 'Enter') { e.preventDefault(); window.confirmEditChat(e, id); }
    else if (e.key === 'Escape') { e.preventDefault(); window.cancelEditChat(e); }
  };
}
