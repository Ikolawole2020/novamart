// Dark/light theme hook (kept simple; design is already dark-first)
(function () {
    const key = 'novamart-theme';
    const root = document.documentElement;

    function setTheme(t) {
        if (t === 'light') {
            root.style.setProperty('--bg0', '#f7f9ff');
            root.style.setProperty('--bg1', '#eef2ff');
            root.style.setProperty('--text', '#0b1220');
            root.style.setProperty('--muted', 'rgba(11,18,32,.68)');
            root.style.setProperty('--muted2', 'rgba(11,18,32,.52)');
        } else {
            root.style.setProperty('--bg0', '#070a12');
            root.style.setProperty('--bg1', '#0b1220');
            root.style.setProperty('--text', '#e8eefc');
            root.style.setProperty('--muted', 'rgba(232,238,252,.68)');
            root.style.setProperty('--muted2', 'rgba(232,238,252,.52)');
        }
    }

    const t = localStorage.getItem(key) || 'dark';
    setTheme(t);

    // Optional: toggle if there is a button (not included by default in templates)
    window.setTheme = function (newTheme) {
        localStorage.setItem(key, newTheme);
        setTheme(newTheme);
    }
})();

