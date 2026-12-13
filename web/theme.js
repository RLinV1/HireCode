'use strict';

(() => {
  const key = 'repo-lab:theme';
  const root = document.documentElement;
  let theme = 'dark';

  function readTheme() {
    try {
      theme = localStorage.getItem(key) === 'light' ? 'light' : 'dark';
    } catch { /* The page can still switch themes without persistence. */ }
  }

  readTheme();
  root.dataset.theme = theme;

  const icons = {
    light: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42m0-14.14-1.42 1.42m-11.3 11.3-1.42 1.42"/>',
    dark: '<path d="M19.9 15.5A8.5 8.5 0 0 1 8.5 4.1 8.5 8.5 0 1 0 19.9 15.5Z"/>'
  };

  document.addEventListener('DOMContentLoaded', () => {
    const button = document.getElementById('theme-toggle');

    function render() {
      root.dataset.theme = theme;
      const next = theme === 'dark' ? 'light' : 'dark';
      const label = `Switch to ${next} mode`;
      button.setAttribute('aria-label', label);
      button.title = label;
      button.innerHTML = `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${icons[next]}</svg>`;
    }

    function refresh() {
      readTheme();
      render();
    }

    render();
    window.addEventListener('pageshow', event => {
      if (event.persisted) refresh();
    });
    window.addEventListener('storage', event => {
      if (event.key === key || event.key === null) refresh();
    });
    button.addEventListener('click', () => {
      theme = theme === 'dark' ? 'light' : 'dark';
      render();
      try {
        localStorage.setItem(key, theme);
      } catch { /* Keep the selected theme on this page. */ }
    });
  });
})();
