function buildSidebarInner(variant) {
  const isMobile = variant === 'mobile';
  return `
    <div class="flex items-center justify-between px-4 ${isMobile ? 'py-3.5' : 'pt-4 pb-3'} border-b border-[var(--glass-border-outer)]">
      <div class="flex items-center gap-2.5 min-w-0">
        <div class="relative flex ${isMobile ? 'h-8 w-8' : 'h-9 w-9'} shrink-0 items-center justify-center rounded-xl glass-subtle p-1 shadow-sm">
          <img src="/logo1.png" alt="DiagnoLens" class="h-full w-full object-contain" />
        </div>
        <div class="min-w-0">
          <div class="font-display text-base font-bold tracking-tight brand-gradient-text leading-tight">DiagnoLens</div>
          ${isMobile ? '' : '<div class="text-[10px] font-medium uppercase tracking-[0.14em] text-[var(--text-muted)]">Medical AI</div>'}
        </div>
      </div>
      ${isMobile ? `
        <button id="btn-close-sidebar" class="flex h-8 w-8 items-center justify-center rounded-lg glass-subtle text-[var(--text-muted)] hover:text-[var(--text-primary)]" aria-label="Close sidebar">
          <i data-lucide="panel-left-close" class="h-4 w-4"></i>
        </button>` : ''}
    </div>

    <div class="p-3">
      <button id="btn-new-chat-${variant}" class="btn-prism flex w-full items-center justify-center gap-2 rounded-xl px-3.5 py-2.5 text-sm font-semibold">
        <i data-lucide="plus" class="h-4 w-4"></i>
        <span>New Consultation</span>
      </button>
    </div>

    <div class="px-3 pb-3 border-b border-[var(--glass-border-outer)]">
      <p class="px-1.5 mb-2 text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--text-muted)]">Analysis Configuration</p>
      <div class="space-y-3 rounded-xl glass-subtle p-3">
        <div>
          <label for="select-depth-${variant}" class="block text-[11px] font-medium text-[var(--text-secondary)] mb-1.5">Depth</label>
          <select id="select-depth-${variant}" class="w-full text-xs rounded-lg px-2.5 py-2 bg-[var(--glass-surface-strong)] text-[var(--text-primary)] border border-[var(--glass-border-outer)] focus:outline-none focus:ring-2 focus:ring-teal-500/40 cursor-pointer">
            <option value="Basic">Basic (Short)</option>
            <option value="Detailed" selected>Detailed (Standard)</option>
            <option value="Comprehensive">Comprehensive (with Search)</option>
          </select>
        </div>
        <div class="flex items-center justify-between gap-2">
          <label for="toggle-diff-${variant}" class="text-xs font-medium text-[var(--text-secondary)] cursor-pointer select-none">Other Possible Diagnoses</label>
          <label class="lens-switch">
            <input type="checkbox" id="toggle-diff-${variant}" checked />
            <span class="lens-switch-track"></span>
          </label>
        </div>
        <div class="flex items-center justify-between gap-2">
          <label for="toggle-patient-${variant}" class="text-xs font-medium text-[var(--text-secondary)] cursor-pointer select-none">Patient Friendly</label>
          <label class="lens-switch">
            <input type="checkbox" id="toggle-patient-${variant}" />
            <span class="lens-switch-track"></span>
          </label>
        </div>
      </div>
    </div>

    <div class="flex-1 min-h-0 overflow-y-auto scrollbar-thin px-3 py-3">
      <p class="mb-2 px-1.5 text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--text-muted)]">History</p>
      <div id="chat-list-${variant}" class="space-y-1"></div>
    </div>
  `;
}

export function getDomRefs() {
  return {
    themeHtml: document.documentElement,
    btnThemeToggle: document.getElementById('btn-theme-toggle'),
    btnToggleSidebar: document.getElementById('btn-toggle-sidebar'),
    desktopSidebar: document.getElementById('desktop-sidebar'),
    mobileSidebarContainer: document.getElementById('mobile-sidebar-container'),
    mobileSidebarBackdrop: document.getElementById('mobile-sidebar-backdrop'),
    btnCloseSidebar: document.getElementById('btn-close-sidebar'),
    btnNewChatDesktop: document.getElementById('btn-new-chat-desktop'),
    btnNewChatMobile: document.getElementById('btn-new-chat-mobile'),
    chatListDesktop: document.getElementById('chat-list-desktop'),
    chatListMobile: document.getElementById('chat-list-mobile'),
    messagesContainer: document.getElementById('messages-container'),
    filesPreviewContainer: document.getElementById('files-preview-container'),
    btnAttach: document.getElementById('btn-attach'),
    fileInput: document.getElementById('file-input'),
    chatTextarea: document.getElementById('chat-textarea'),
    btnSend: document.getElementById('btn-send'),
  };
}

export function mountSidebars() {
  const desktop = document.getElementById('desktop-sidebar');
  const mobile = document.getElementById('mobile-sidebar-panel');
  if (desktop) desktop.innerHTML = buildSidebarInner('desktop');
  if (mobile) mobile.innerHTML = buildSidebarInner('mobile');
}

export function initSidebarControls(dom) {
  let sidebarOpen = true;

  dom.btnToggleSidebar.addEventListener('click', () => {
    if (window.innerWidth >= 1024) {
      if (sidebarOpen) {
        dom.desktopSidebar.style.width = '0px';
        dom.desktopSidebar.style.minWidth = '0px';
        dom.desktopSidebar.style.opacity = '0';
        dom.desktopSidebar.style.marginRight = '-12px';
        dom.desktopSidebar.style.borderWidth = '0px';
      } else {
        dom.desktopSidebar.style.width = '280px';
        dom.desktopSidebar.style.minWidth = '280px';
        dom.desktopSidebar.style.opacity = '1';
        dom.desktopSidebar.style.marginRight = '';
        dom.desktopSidebar.style.borderWidth = '';
      }
      sidebarOpen = !sidebarOpen;
    } else {
      dom.mobileSidebarContainer.classList.remove('hidden');
    }
  });

  const closeMobile = () => dom.mobileSidebarContainer.classList.add('hidden');
  dom.btnCloseSidebar.addEventListener('click', closeMobile);
  dom.mobileSidebarBackdrop.addEventListener('click', closeMobile);

  const pairs = [
    ['select-depth-desktop', 'select-depth-mobile', 'value', 'change'],
    ['toggle-diff-desktop', 'toggle-diff-mobile', 'checked', 'change'],
    ['toggle-patient-desktop', 'toggle-patient-mobile', 'checked', 'change'],
  ];
  for (const [idA, idB, prop, evt] of pairs) {
    const a = document.getElementById(idA);
    const b = document.getElementById(idB);
    if (a && b) {
      a.addEventListener(evt, (e) => { b[prop] = e.target[prop]; });
      b.addEventListener(evt, (e) => { a[prop] = e.target[prop]; });
    }
  }
}
