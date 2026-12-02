'use strict';

const search = document.querySelector('#system-search');
const filters = Array.from(document.querySelectorAll('[data-filter]'));
const groups = Array.from(document.querySelectorAll('.system-group'));
const count = document.querySelector('.count');
const empty = document.querySelector('.empty');
const directoryLayout = document.querySelector('.directory');
const extensionResults = document.querySelector('.extension-results');
const extensionPreview = document.querySelector('.extension-preview');
const extensionResultsLink = document.querySelector('.extension-results-link');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

if (/\bFirefox\//.test(navigator.userAgent)) {
  document.querySelectorAll('[data-firefox-url]').forEach(card => {
    card.href = card.dataset.firefoxUrl;
    card.target = '_blank';
    card.rel = 'noopener';
  });
}

let entranceAnimations = [];
let directoryMotion;

function stopDirectoryMotion() {
  if (!directoryMotion) return;
  directoryMotion.onfinish = null;
  directoryMotion.cancel();
  directoryMotion = null;
  directoryLayout.classList.remove('directory-expanding');
}

function animateDirectory(previousHeight) {
  if (reducedMotion.matches || typeof directoryLayout.animate !== 'function') return;

  const directoryBounds = directoryLayout.getBoundingClientRect();
  const footerHeight = document.querySelector('.site-footer').getBoundingClientRect().height;
  const viewportFloor = document.documentElement.clientHeight
    - (directoryBounds.top + window.scrollY) - footerHeight;
  const startHeight = Math.max(previousHeight, viewportFloor);
  const nextHeight = Math.max(directoryBounds.height, viewportFloor);
  if (Math.abs(nextHeight - startHeight) < 1) return;

  directoryLayout.classList.add('directory-expanding');
  directoryMotion = directoryLayout.animate([
    { height: startHeight + 'px' },
    { height: nextHeight + 'px' },
  ], { duration: 500, easing: 'cubic-bezier(0.4, 0, 0.2, 1)' });
  directoryMotion.onfinish = stopDirectoryMotion;
}

function stopCardEntrance() {
  entranceAnimations.forEach(animation => animation.cancel());
  entranceAnimations = [];
}

function animateVisibleCards() {
  if (reducedMotion.matches || typeof Element.prototype.animate !== 'function') return;

  const cards = document.querySelectorAll('.system-group:not([hidden]) .card:not([hidden])');
  entranceAnimations = Array.from(cards, (card, index) => card.animate([
    { opacity: 0, transform: 'translateY(12px)' },
    { opacity: 1, transform: 'translateY(0)' },
  ], {
    duration: 240,
    delay: Math.min(index, 7) * 24,
    easing: 'ease-out',
    fill: 'backwards',
  }));
}

reducedMotion.addEventListener('change', () => {
  stopCardEntrance();
  stopDirectoryMotion();
});
window.addEventListener('resize', stopDirectoryMotion);

let category = 'mv';
let previousCategory = category;
let searching = false;

function normalize(text) {
  return text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim();
}

const directory = groups.map(group => ({
  group,
  cards: Array.from(group.querySelectorAll('.card'), card => ({
    card,
    keywords: normalize(group.id + ' ' + card.textContent),
  })),
}));

const extensions = (window.portalExtensions || []).map(([name, group, number]) => ({
  name,
  group,
  number,
  keywords: normalize(name + ' ' + group + ' ' + number),
}));

function showExtensionResults(terms) {
  const byNumber = terms.length === 1 && /^\d+$/.test(terms[0]);
  const matches = terms.length === 0 ? [] : extensions.filter(({ number, keywords }) =>
    byNumber ? number.startsWith(terms[0]) : terms.every(term => keywords.includes(term))
  );
  extensionResults.hidden = matches.length === 0;
  extensionPreview.textContent = '';
  matches.slice(0, 6).forEach(({ name, group, number }) => {
    const row = document.createElement('li');
    const label = document.createElement('span');
    const detail = document.createElement('small');
    const extension = document.createElement('strong');
    label.textContent = name;
    detail.textContent = group;
    extension.textContent = number;
    label.appendChild(detail);
    row.append(label, extension);
    extensionPreview.appendChild(row);
  });
  const hasDirectoryMatches = matches.some(({ number }) => number.length > 1);
  extensionResultsLink.href = hasDirectoryMatches
    ? 'ramais.html?q=' + encodeURIComponent(search.value.trim())
    : 'ramais.html';
  return matches.length;
}

function render() {
  stopCardEntrance();
  stopDirectoryMotion();
  const terms = normalize(search.value).split(/\s+/).filter(Boolean);
  let visible = 0;

  directory.forEach(({ group, cards }) => {
    const inCategory = category === 'all' || category === group.id;
    let matches = 0;
    cards.forEach(({ card, keywords }) => {
      const show = inCategory && terms.every(term => keywords.includes(term));
      card.hidden = !show;
      if (show) matches += 1;
    });
    group.querySelectorAll('.sector-category').forEach(section => {
      section.hidden = !section.querySelector('.card:not([hidden])');
    });
    group.hidden = matches === 0;
    visible += matches;
  });

  filters.forEach(button => {
    button.setAttribute('aria-pressed', String(button.dataset.filter === category));
  });
  const extensionCount = showExtensionResults(terms);
  const systemsLabel = visible === 1 ? '1 sistema' : visible + ' sistemas';
  const extensionsLabel = extensionCount === 1 ? '1 ramal' : extensionCount + ' ramais';
  count.textContent = extensionCount ? systemsLabel + ' · ' + extensionsLabel : systemsLabel;
  empty.hidden = visible !== 0 || extensionCount !== 0;
}

search.addEventListener('input', () => {
  const hasQuery = normalize(search.value) !== '';
  if (hasQuery && !searching) {
    previousCategory = category;
    category = 'all';
  }
  if (!hasQuery && searching) category = previousCategory;
  searching = hasQuery;
  render();
});

filters.forEach(button => {
  button.addEventListener('click', () => {
    const nextCategory = button.dataset.filter;
    if (searching) previousCategory = nextCategory;
    if (nextCategory === category) return;
    const previousHeight = directoryLayout.getBoundingClientRect().height;
    category = nextCategory;
    render();
    animateDirectory(previousHeight);
    animateVisibleCards();
  });
});

render();
document.querySelector('.search').hidden = false;
document.querySelector('.toolbar').hidden = false;

async function loadSectorShortcuts() {
  const pilot = new URLSearchParams(window.location.search).get('piloto');
  const localPreview = window.location.protocol === 'file:' && pilot === 'ti';
  if (!localPreview && window.location.hostname !== 'portal.example.test') return;
  const endpoints = {
    atalhos: '/_nsp/atalhos',
    ti: '/_nsp/atalhos?setor=ti',
  };
  const endpoint = pilot === null ? '/_nsp/atalhos-auto' : endpoints[pilot];
  if (typeof endpoint !== 'string') return;

  let shortcuts;
  try {
    if (localPreview) {
      await new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = 'deploy/previa-ti.js';
        script.onload = resolve;
        script.onerror = reject;
        document.head.appendChild(script);
      });
      shortcuts = window.portalSectorPreview;
    } else {
      if (endpoint === '/_nsp/atalhos-auto' && window.portalIdentityRequest) {
        const data = await window.portalIdentityRequest;
        shortcuts = data && data.shortcuts;
      } else {
        const response = await fetch(endpoint, { credentials: 'same-origin', cache: 'no-store' });
        if (!response.ok) return;
        ({ shortcuts } = await response.json());
      }
    }
    if (!Array.isArray(shortcuts)) return;
  } catch {
    return;
  }

  const sector = directory.find(({ group }) => group.id === 'sector');
  const grid = sector.group.querySelector('.card-grid');
  const categoryGrids = new Map();
  shortcuts.forEach(({ title, description, url, section, category: categoryName, categoryColor, icon }) => {
    if (!/^https?:\/\//i.test(url) || typeof title !== 'string') return;

    const card = document.createElement('a');
    card.className = 'card';
    card.href = url;
    card.target = '_blank';
    card.rel = 'noopener';
    // pfSense rejects cross-site Referer headers on its administrative UI.
    if (['192.0.2.1', '192.0.2.2'].indexOf(new URL(url).hostname) !== -1) {
      card.rel = 'noopener noreferrer';
      card.referrerPolicy = 'no-referrer';
    }
    const label = document.createElement('span');
    label.className = 'card-copy';
    const heading = document.createElement('strong');
    heading.textContent = title;
    const detail = document.createElement('span');
    detail.className = 'description';
    detail.textContent = description;
    label.append(heading, detail);
    card.appendChild(label);
    if (typeof icon === 'string' && /^nsp-icons\/ti-[a-z0-9-]+\.(?:png|svg)$/.test(icon)) {
      card.classList.add('card-with-icon');
      const image = document.createElement('img');
      image.className = 'nsp-mark';
      image.src = icon;
      image.alt = '';
      image.width = 128;
      image.height = 128;
      card.appendChild(image);
    }
    let destination = grid;
    if (typeof categoryName === 'string' && categoryName) {
      if (!categoryGrids.has(categoryName)) {
        const categorySection = document.createElement('section');
        categorySection.className = 'sector-category';
        const heading = document.createElement('h3');
        heading.id = 'sector-category-' + categoryGrids.size;
        heading.textContent = categoryName;
        categorySection.setAttribute('aria-labelledby', heading.id);
        if (/^#[0-9a-f]{6}$/i.test(categoryColor)) {
          categorySection.style.setProperty('--sector-accent', categoryColor);
        }
        const categoryGrid = document.createElement('div');
        categoryGrid.className = 'card-grid';
        categorySection.append(heading, categoryGrid);
        grid.appendChild(categorySection);
        categoryGrids.set(categoryName, categoryGrid);
      }
      destination = categoryGrids.get(categoryName);
    }
    if (section === 'Central da TI') {
      sector.group.querySelector('h2').textContent = section;
      sector.group.querySelector('h2').classList.add('sr-only');
    }
    destination.appendChild(card);
    sector.cards.push({ card, keywords: normalize('setor ' + title + ' ' + description + ' ' + (categoryName || '')) });
  });

  if (!sector.cards.length) return;
  document.querySelector('[data-filter="sector"]').hidden = false;
  document.querySelector('.filters').classList.add('filters-with-sector');
  if (localPreview) category = 'sector';
  render();
}

loadSectorShortcuts();


const mvBrowserDialog = document.querySelector('.mv-browser-dialog');
if (mvBrowserDialog && typeof mvBrowserDialog.showModal === 'function') {
  const title = mvBrowserDialog.querySelector('#mv-browser-title');
  const choices = mvBrowserDialog.querySelectorAll('[data-mv-browser]');
  let opener;
  let dialogMotion;
  let closing = false;

  function closeBrowserDialog() {
    if (closing || !mvBrowserDialog.open) return;
    if (!dialogMotion || reducedMotion.matches) {
      mvBrowserDialog.close();
      return;
    }

    closing = true;
    mvBrowserDialog.classList.add('is-closing');
    const currentStyle = getComputedStyle(mvBrowserDialog);
    const currentTransform = currentStyle.transform;
    const currentOpacity = currentStyle.opacity;
    dialogMotion.cancel();
    const from = mvBrowserDialog.getBoundingClientRect();
    const to = opener.getBoundingClientRect();
    dialogMotion = mvBrowserDialog.animate([
      { transform: currentTransform, opacity: currentOpacity },
      { transform: 'translate(' + (to.left - from.left) + 'px, ' + (to.top - from.top)
        + 'px) scale(' + to.width / from.width + ')', opacity: 0 },
    ], { duration: 280, easing: 'cubic-bezier(.4,0,.2,1)', fill: 'forwards' });
    dialogMotion.onfinish = () => mvBrowserDialog.close();
  }

  document.querySelectorAll('[data-mv-system]').forEach(card => {
    card.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      opener = card;
      const from = card.getBoundingClientRect();
      title.textContent = card.querySelector('strong').textContent;
      choices.forEach(choice => {
        choice.href = 'nsp-mv-' + choice.dataset.mvBrowser + '-' + card.dataset.mvSystem + ':open';
      });
      mvBrowserDialog.showModal();
      title.focus({ preventScroll: true });
      if (reducedMotion.matches || typeof mvBrowserDialog.animate !== 'function') return;

      const to = mvBrowserDialog.getBoundingClientRect();
      dialogMotion = mvBrowserDialog.animate([
        { transform: 'translate(' + (from.left - to.left) + 'px, ' + (from.top - to.top)
          + 'px) scale(' + from.width / to.width + ')', opacity: 0 },
        { transform: 'none', opacity: 1 },
      ], { duration: 320, easing: 'cubic-bezier(.4,0,.2,1)' });
    });
  });

  mvBrowserDialog.querySelector('.mv-browser-close').addEventListener('click', closeBrowserDialog);
  mvBrowserDialog.addEventListener('click', event => {
    if (event.target !== mvBrowserDialog) return;
    const bounds = mvBrowserDialog.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right
        || event.clientY < bounds.top || event.clientY > bounds.bottom) closeBrowserDialog();
  });
  mvBrowserDialog.addEventListener('cancel', event => {
    event.preventDefault();
    closeBrowserDialog();
  });
  mvBrowserDialog.addEventListener('close', () => {
    if (dialogMotion) {
      dialogMotion.onfinish = null;
      dialogMotion.cancel();
      dialogMotion = null;
    }
    closing = false;
    mvBrowserDialog.classList.remove('is-closing');
    opener.focus({ preventScroll: true });
  });
}
