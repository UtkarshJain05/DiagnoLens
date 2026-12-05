import { escapeHtml, renderMarkdown } from './markdown.js';

const SUN_ICON_SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="h-4 w-4"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>';
const MOON_ICON_SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="h-4 w-4"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>';

export function initTheme(dom) {
  const renderIcon = (isDark) => {
    dom.btnThemeToggle.innerHTML = isDark ? SUN_ICON_SVG : MOON_ICON_SVG;
  };

  renderIcon(dom.themeHtml.getAttribute('data-theme') === 'dark');

  dom.btnThemeToggle.addEventListener('click', () => {
    const nextDark = dom.themeHtml.getAttribute('data-theme') !== 'dark';
    if (nextDark) {
      dom.themeHtml.setAttribute('data-theme', 'dark');
    } else {
      dom.themeHtml.removeAttribute('data-theme');
    }
    localStorage.setItem('theme', nextDark ? 'dark' : 'light');
    renderIcon(nextDark);
  });
}

export function renderFilesPreview(dom, uploadedFiles) {
  dom.filesPreviewContainer.innerHTML = uploadedFiles.map(f => `
    <div class="glass-subtle flex items-center gap-2 rounded-xl px-3 py-1.5 text-xs font-medium text-[var(--text-primary)] shadow-sm">
      <i data-lucide="${f.type.startsWith('image/') ? 'image' : 'file-text'}" class="h-3.5 w-3.5 text-teal-500 shrink-0"></i>
      <span class="max-w-[160px] truncate">${escapeHtml(f.name)}</span>
      <button onclick="removeFile('${f.id}')" class="text-[var(--text-muted)] hover:text-rose-500 transition-colors" aria-label="Remove file">
        <i data-lucide="x" class="h-3.5 w-3.5"></i>
      </button>
    </div>
  `).join('');
  window.lucide.createIcons({ nodes: [dom.filesPreviewContainer] });
}

export function renderChatList(dom, chats, activeChatId, editingChatId) {
  const renderItem = (chat, suffix) => {
    const isActive = chat.id === activeChatId;
    const isEditing = editingChatId === chat.id;
    const safeTitle = escapeHtml(chat.title);

    if (isEditing) {
      return `
        <div class="flex items-center gap-2 rounded-xl px-2.5 py-2 text-sm glass-subtle ring-1 ring-teal-500/40">
          <i data-lucide="message-square" class="h-4 w-4 shrink-0 text-teal-500"></i>
          <div class="flex flex-1 items-center gap-1 min-w-0">
            <input
              id="${suffix === 'desktop' ? `edit-input-${chat.id}` : `edit-input-mobile-${chat.id}`}"
              value="${safeTitle}"
              class="flex-1 min-w-0 bg-transparent text-xs font-medium outline-none text-[var(--text-primary)]"
              onclick="event.stopPropagation()"
              onkeydown="handleEditKeydown(event, '${chat.id}')"
            />
            <button onclick="confirmEditChat(event, '${chat.id}')" class="p-0.5 text-teal-500 hover:opacity-80"><i data-lucide="check" class="h-3.5 w-3.5"></i></button>
            <button onclick="cancelEditChat(event)" class="p-0.5 text-[var(--text-muted)] hover:text-[var(--text-primary)]"><i data-lucide="x" class="h-3.5 w-3.5"></i></button>
          </div>
        </div>
      `;
    }

    return `
      <div
        class="group flex items-center gap-2.5 rounded-xl px-2.5 py-2 text-sm cursor-pointer ${
          isActive
            ? "glass-subtle text-[var(--text-primary)] font-semibold shadow-sm border-teal-500/30"
            : "text-[var(--text-secondary)] hover:bg-[var(--glass-surface-subtle)] hover:text-[var(--text-primary)] border border-transparent"
        }"
        onclick="selectChat('${chat.id}')"
      >
        <i data-lucide="message-square" class="h-4 w-4 shrink-0 ${isActive ? 'text-teal-500' : 'text-[var(--text-muted)]'}"></i>
        <span class="flex-1 truncate text-xs">${safeTitle}</span>
        <div class="chat-item-actions hidden group-hover:flex items-center gap-0.5 shrink-0">
          <button onclick="startEditChat(event, '${chat.id}')" class="rounded-lg p-1 hover:bg-[var(--glass-surface-strong)] text-[var(--text-muted)] hover:text-[var(--text-primary)]" title="Rename">
            <i data-lucide="pencil" class="h-3 w-3"></i>
          </button>
          <button onclick="deleteChat(event, '${chat.id}')" class="rounded-lg p-1 hover:bg-[var(--glass-surface-strong)] text-[var(--text-muted)] hover:text-rose-500" title="Delete">
            <i data-lucide="trash-2" class="h-3 w-3"></i>
          </button>
        </div>
      </div>
    `;
  };

  dom.chatListDesktop.innerHTML = chats.map(c => renderItem(c, 'desktop')).join('');
  dom.chatListMobile.innerHTML = chats.map(c => renderItem(c, 'mobile')).join('');
  window.lucide.createIcons({ nodes: [dom.chatListDesktop, dom.chatListMobile] });
}

export const NAME_PROMPT_GREETING =
  "Hello! I'm DiagnoLens, your clinical diagnostic assistant. Before we begin, what is your name?";

export function renderMessages(dom, chat, userName = "") {
  dom.chatTextarea.placeholder = userName
    ? "Describe symptoms, or attach a lab report / diagnostic scan..."
    : "Enter your name to begin...";

  if (chat.messages.length === 0) {
    if (!userName) {
      dom.messagesContainer.innerHTML = `
        <div class="flex min-h-full flex-col items-center px-2 sm:px-4 py-3 sm:py-8">
          <div class="my-auto flex w-full flex-col items-center">
            <div class="lens-hero-ring mb-4 sm:mb-5"><img src="/logo1.png" alt="DiagnoLens" class="relative z-10 h-20 w-20 object-contain drop-shadow-lg" /></div>
            <h1 class="font-display text-2xl sm:text-3xl font-bold tracking-tight brand-gradient-text mb-1">DiagnoLens</h1>
            <p class="text-[11px] font-semibold uppercase tracking-[0.2em] text-[var(--text-muted)] text-center mb-5 sm:mb-8">Clinical Diagnostic Intelligence</p>
            <div class="w-full max-w-xl animate-message flex items-start gap-3">
              <div class="w-8 h-8 rounded-xl glass-subtle p-1 border border-[var(--glass-border)] shrink-0"><img src="/logo1.png" alt="DiagnoLens" class="h-full w-full object-contain" /></div>
              <div class="rounded-2xl rounded-tl-sm px-4 py-3 bubble-ai prose text-left">${escapeHtml(NAME_PROMPT_GREETING)}</div>
            </div>
          </div>
        </div>
      `;
      return;
    }

    dom.messagesContainer.innerHTML = `
      <div class="flex min-h-full flex-col items-center text-center px-2 sm:px-4 py-3 sm:py-8">
        <div class="my-auto flex w-full flex-col items-center">
          <div class="lens-hero-ring mb-4 sm:mb-6"><img src="/logo1.png" alt="DiagnoLens Emblem" class="relative z-10 h-20 w-20 object-contain drop-shadow-lg" /></div>
          <h1 class="font-display text-2xl sm:text-4xl font-bold tracking-tight brand-gradient-text mb-2">Welcome back, ${escapeHtml(userName)}</h1>
          <p class="text-[11px] font-semibold uppercase tracking-[0.2em] text-[var(--text-muted)] mb-4 sm:mb-5">DiagnoLens • Clinical Diagnostic Intelligence</p>
          <h2 class="font-display text-lg sm:text-2xl font-medium text-[var(--text-primary)] mb-5 sm:mb-8 max-w-lg">What medical report or diagnostic scan would you like to examine?</h2>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-3.5 max-w-2xl w-full">
            <button onclick="fastPrompt('Analyze my blood test results')" class="group glass-panel-strong rounded-2xl p-4 text-left transition-transform hover:-translate-y-0.5 hover:border-teal-500/40">
              <div class="flex items-center justify-between mb-2">
                <span class="flex h-8 w-8 items-center justify-center rounded-xl glass-subtle text-teal-500"><i data-lucide="activity" class="h-4 w-4"></i></span>
                <i data-lucide="arrow-up-right" class="h-4 w-4 text-[var(--text-muted)] group-hover:text-teal-500 transition-colors"></i>
              </div>
              <div class="text-sm font-semibold text-[var(--text-primary)]">Analyze my blood test results</div>
              <div class="text-xs text-[var(--text-muted)] mt-0.5">Interpret biomarkers, CBC &amp; metabolic panels</div>
            </button>
            <button onclick="fastPrompt('What does this X-ray show?')" class="group glass-panel-strong rounded-2xl p-4 text-left transition-transform hover:-translate-y-0.5 hover:border-sky-500/40">
              <div class="flex items-center justify-between mb-2">
                <span class="flex h-8 w-8 items-center justify-center rounded-xl glass-subtle text-sky-500"><i data-lucide="scan-line" class="h-4 w-4"></i></span>
                <i data-lucide="arrow-up-right" class="h-4 w-4 text-[var(--text-muted)] group-hover:text-sky-500 transition-colors"></i>
              </div>
              <div class="text-sm font-semibold text-[var(--text-primary)]">What does this X-ray show?</div>
              <div class="text-xs text-[var(--text-muted)] mt-0.5">Structured radiological findings &amp; observations</div>
            </button>
          </div>
        </div>
      </div>
    `;
    window.lucide.createIcons({ nodes: [dom.messagesContainer] });
    return;
  }

  const html = `<div class="mx-auto max-w-4xl space-y-5">` + chat.messages.map(msg => {
    const isUser = msg.role === 'user';
    const filesHtml = (msg.files && msg.files.length > 0)
      ? `<div class="flex flex-wrap gap-2 mb-2 ${isUser ? 'justify-end' : 'justify-start'}">` + msg.files.map(f => `
          <div class="glass-subtle flex items-center gap-2 rounded-xl px-3 py-1.5 text-xs font-medium text-[var(--text-primary)]">
            <i data-lucide="${f.type.startsWith('image/') ? 'image' : 'file-text'}" class="h-3.5 w-3.5 text-teal-500"></i>
            <span class="truncate max-w-[160px]">${escapeHtml(f.name)}</span>
          </div>
        `).join('') + `</div>`
      : '';

    const bodyHtml = (!isUser && !msg.content)
      ? `<div class="lens-pulse" aria-label="Analyzing"><span></span><span></span><span></span></div>`
      : renderMarkdown(msg.content);

    return `
      <div class="animate-message flex ${isUser ? 'justify-end' : 'justify-start'}">
        <div class="flex gap-3 max-w-[92%] sm:max-w-[85%] ${isUser ? 'flex-row-reverse' : ''}">
          <div class="w-8 h-8 rounded-xl flex items-center justify-center shrink-0 text-xs font-display font-bold shadow-sm ${
            isUser ? 'btn-prism text-white' : 'glass-subtle p-1 border border-[var(--glass-border)]'
          }">
            ${isUser ? escapeHtml((userName?.[0] || 'U').toUpperCase()) : '<img src="/logo1.png" alt="DiagnoLens" class="h-full w-full object-contain" />'}
          </div>
          <div class="min-w-0 space-y-1.5">
            ${filesHtml}
            <div class="rounded-2xl px-4 py-3 ${isUser ? 'bubble-user rounded-tr-sm' : 'bubble-ai rounded-tl-sm'}">
              <div id="prose-${msg.id}" class="prose max-w-none">${bodyHtml}</div>
            </div>
          </div>
        </div>
      </div>
    `;
  }).join('') + `</div>`;

  dom.messagesContainer.innerHTML = html;
  window.lucide.createIcons({ nodes: [dom.messagesContainer] });
  dom.messagesContainer.scrollTop = dom.messagesContainer.scrollHeight;
}
