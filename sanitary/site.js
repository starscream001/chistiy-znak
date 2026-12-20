const menu = document.querySelector('button');
const nav = document.querySelector('nav');
function toggle(open) {
  nav.classList.toggle('open', open);
  menu.setAttribute('aria-expanded', String(open));
}
menu.addEventListener('click', () => toggle(!nav.classList.contains('open')));
document.addEventListener('click', e => { if (!menu.contains(e.target)) toggle(false); });
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && nav.classList.contains('open')) {
    toggle(false);
    menu.focus();
  }
});

const filters = document.querySelectorAll('[data-filter]');
for (const filter of filters) filter.onclick = () => {
  filters.forEach(item => item.setAttribute('aria-pressed', String(item === filter)));
  document.querySelectorAll('[data-for]').forEach(tile => {
    tile.hidden = !tile.dataset.for.includes(filter.dataset.filter);
  });
};


// Keep a shortcut within reach once the first call button has scrolled away.
const dock = document.querySelector('.dock');
if (dock && 'IntersectionObserver' in window) {
  dock.hidden = true;
  new IntersectionObserver(([entry]) => {
    dock.hidden = entry.boundingClientRect.bottom > 0;
  }).observe(document.querySelector('.copy, .split > div'));
}
