// Mobilné menu (pod 900 px) — rovnaké správanie ako navigation.js na bruto.sk.
(() => {
  const button = document.querySelector('.bruto-menu-toggle');
  const menu = document.getElementById('bruto-navigation');
  if (!button || !menu) return;
  const setOpen = open => {
    button.setAttribute('aria-expanded', String(open));
    menu.dataset.open = String(open);
  };
  button.addEventListener('click', () => setOpen(button.getAttribute('aria-expanded') !== 'true'));
  menu.addEventListener('click', event => { if (event.target.closest('a')) setOpen(false); });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && button.getAttribute('aria-expanded') === 'true') { setOpen(false); button.focus(); }
  });
  document.addEventListener('click', event => { if (!event.target.closest('.bruto-header')) setOpen(false); });
  window.matchMedia('(min-width: 901px)').addEventListener('change', () => setOpen(false));
})();
