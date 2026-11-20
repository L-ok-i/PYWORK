/* ============================================================
   PyWork — Base scripts
   ============================================================ */

// ==================== THEME ====================
(function ensureTheme() {
    if (!document.documentElement.hasAttribute('data-pw-theme')) {
        let saved = 'dark';
        try { saved = localStorage.getItem('pw-theme') || 'dark'; } catch (e) {}
        document.documentElement.setAttribute('data-pw-theme', saved);
    }
    updateThemeColor();
})();

function updateThemeColor() {
    const theme = document.documentElement.getAttribute('data-pw-theme') || 'dark';
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) {
        meta.setAttribute('content', theme === 'light' ? '#f5f2fb' : '#100c16');
    }
}

function toggleTheme() {
    const html = document.documentElement;
    const current = html.getAttribute('data-pw-theme') || 'dark';
    const next = current === 'dark' ? 'light' : 'dark';

    html.setAttribute('data-pw-theme', next);
    try { localStorage.setItem('pw-theme', next); } catch (e) {}
    updateThemeColor();
}

// ==================== DJANGO MESSAGES ====================
document.addEventListener('DOMContentLoaded', () => {
    const messages = document.querySelectorAll('#messages-container .message');

    messages.forEach((message) => {
        let dismissed = false;

        const closeMessage = () => {
            if (dismissed) return;
            dismissed = true;
            message.classList.add('fade-out');
            setTimeout(() => message.remove(), 300);
        };

        message.querySelector('.close')?.addEventListener('click', closeMessage);
        setTimeout(closeMessage, 4000);
    });
});