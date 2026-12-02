'use strict';

const field = document.querySelector('#extension-search');
const emptyMessage = document.querySelector('#extension-empty');

function normalizeContact(text) {
  return text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim();
}

function buildEntry(row, name, category, value) {
  const digits = value.replace(/\D/g, '');
  return { row, digits, keywords: normalizeContact([name, category, value, digits].join(' ')) };
}

const lists = Array.from(document.querySelectorAll('.extension-list'), list => {
  const container = list.closest('.extension-section') || list;
  const groups = Array.from(list.querySelectorAll('.extension-group'), group => {
    const category = list.dataset.contactKind + ' ' + group.querySelector('h3').textContent;
    const entries = Array.from(group.querySelectorAll('tbody tr'), row =>
      buildEntry(row, row.cells[0].textContent, category, row.cells[1].textContent)
    );
    return { group, entries };
  });
  return { container, groups };
});
const urgentEntries = Array.from(document.querySelectorAll('.urgent-contact'), row =>
  buildEntry(row, row.querySelector('dt').textContent, 'emergência', row.querySelector('dd').textContent)
);

function filterContacts() {
  const query = normalizeContact(field.value);
  const terms = query.split(/\s+/).filter(Boolean);
  const numberQuery = /^[\d()+. -]+$/.test(query) ? query.replace(/\D/g, '') : '';

  function matches({ digits, keywords }) {
    if (numberQuery) {
      return digits.startsWith(numberQuery)
        || (digits.length >= 8 && numberQuery.length >= 4 && digits.includes(numberQuery));
    }
    return terms.every(term => keywords.includes(term));
  }

  let total = urgentEntries.filter(matches).length;
  lists.forEach(({ container, groups }) => {
    let listMatches = 0;
    groups.forEach(({ group, entries }) => {
      let groupMatches = 0;
      entries.forEach(entry => {
        const found = matches(entry);
        entry.row.hidden = !found;
        if (found) groupMatches += 1;
      });
      group.hidden = groupMatches === 0;
      listMatches += groupMatches;
    });
    container.hidden = listMatches === 0;
    total += listMatches;
  });

  emptyMessage.hidden = total !== 0;
}

const navigation = document.querySelector('.extensions-navigation');
const marker = navigation.querySelector('.section-marker');
const sectionLinks = Array.from(navigation.querySelectorAll('a'), link => {
  const heading = document.getElementById(link.hash.slice(1));
  return { link, heading, section: heading.closest('section') };
});
const wideNavigation = window.matchMedia('(min-width: 1360px)');

let activeLink = navigation.querySelector('a[aria-current]');

function updateCurrentSection(force = false) {
  const threshold = wideNavigation.matches ? 40 : navigation.getBoundingClientRect().bottom + 30;
  const visible = sectionLinks.filter(({ section }) => !section.hidden);
  let current = visible[0];
  visible.forEach(entry => {
    if (entry.heading.getBoundingClientRect().top <= threshold) current = entry;
  });
  if (!current || (current.link === activeLink && force !== true)) return;

  if (activeLink && activeLink !== current.link) activeLink.removeAttribute('aria-current');
  activeLink = current.link;
  activeLink.setAttribute('aria-current', 'location');
  marker.style.setProperty('--marker-x', activeLink.offsetLeft + 'px');
  marker.style.setProperty('--marker-y', activeLink.offsetTop + 'px');
  marker.style.setProperty('--marker-width', activeLink.offsetWidth + 'px');
  marker.style.setProperty('--marker-height', activeLink.offsetHeight + 'px');
  marker.style.setProperty('--marker-accent', getComputedStyle(activeLink).getPropertyValue('--nav-accent'));
  marker.hidden = false;
  navigation.classList.add('has-section-marker');
}

sectionLinks.forEach(({ link, section }) => {
  link.addEventListener('click', () => {
    const list = section.querySelector('.extension-list');
    if (field.value && (section.hidden || (list && list.hidden))) {
      field.value = '';
      filterContacts();
    }
  });
});
window.addEventListener('scroll', updateCurrentSection, { passive: true });
window.addEventListener('resize', () => updateCurrentSection(true));
window.addEventListener('hashchange', updateCurrentSection);

field.value = new URLSearchParams(window.location.search).get('q') || '';
field.addEventListener('input', () => {
  filterContacts();
  updateCurrentSection();
});
filterContacts();
field.parentElement.hidden = false;
updateCurrentSection(true);
