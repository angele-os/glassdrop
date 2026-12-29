// page-transitions: on a multi-page site, the thumbnail you click becomes the next page's opening, and goes
// back to its place on return. Cross-document View Transitions: browsers without them simply change page.
// Load it as <script type="module" blocking="render" src="..."> on every page that takes part.
const DEFAULTS = { link: 'a[data-gd-share]', hero: '[data-gd-hero]', name: 'gd-hero' };

const samePage = (a, b) => {
  const clean = (u) => { const url = new URL(u, document.baseURI); return url.origin + url.pathname.replace(/index\.html$/, ''); };
  return clean(a) === clean(b);
};

export function mount(options = {}) {
  const o = { ...DEFAULTS, ...options };
  /** what should travel: the picture of the link that leads to (or comes from) that address, else the page's own opening */
  const traveller = (address) => {
    const link = address && [...document.querySelectorAll(o.link)].find((a) => samePage(a.href, address));
    if (link) return link.querySelector('[data-gd-share-target]') || link;
    return document.querySelector(o.hero);
  };
  const carry = (transition, element) => {
    if (!element) return;
    element.style.viewTransitionName = o.name;
    transition.finished.catch(() => {}).then(() => { element.style.viewTransitionName = ''; });
  };
  const leave = (e) => { if (e.viewTransition && e.activation) carry(e.viewTransition, traveller(e.activation.entry.url)); };
  const arrive = (e) => {
    const from = window.navigation && window.navigation.activation && window.navigation.activation.from;
    if (e.viewTransition) carry(e.viewTransition, traveller(from && from.url));
  };
  window.addEventListener('pageswap', leave);
  window.addEventListener('pagereveal', arrive);
  return { destroy() { window.removeEventListener('pageswap', leave); window.removeEventListener('pagereveal', arrive); } };
}
