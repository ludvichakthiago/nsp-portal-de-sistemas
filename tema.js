'use strict';

const themeToggle = document.querySelector('.theme-toggle');
const systemTheme = window.matchMedia('(prefers-color-scheme: dark)');
const themeKey = 'hnsp-portal-theme';
let savedTheme;
let blackThemeEligible = false;
let darkVariant = 'standard';
let themePicker;

try {
  const storedTheme = localStorage.getItem(themeKey);
  if (storedTheme === 'dark' || storedTheme === 'light') savedTheme = storedTheme;
  if (localStorage.getItem('hnsp-portal-dark-variant') === 'black') darkVariant = 'black';
} catch {
  // Storage can be unavailable when the portal is opened as a local file.
}

function applyTheme() {
  const theme = savedTheme || (systemTheme.matches ? 'dark' : 'light');
  document.documentElement.dataset.theme = theme;
  const dark = theme === 'dark';
  document.documentElement.dataset.themeVariant = dark && blackThemeEligible && darkVariant === 'black' ? 'black' : 'standard';
  themeToggle.querySelector('.theme-label').textContent = dark ? 'Escuro' : 'Claro';
  themeToggle.setAttribute('aria-checked', String(dark));
  themeToggle.setAttribute('aria-label', dark ? 'Ativar modo claro' : 'Ativar modo escuro');
  if (themePicker) {
    const selected = dark ? (darkVariant === 'black' ? 'black' : 'blue') : 'light';
    const labels = { light: 'Claro', blue: 'Azul', black: 'Preto' };
    themePicker.dataset.position = selected;
    themePicker.querySelector('.theme-label').textContent = labels[selected];
    themePicker.querySelectorAll('[data-theme-choice]').forEach(button => {
      button.setAttribute('aria-pressed', String(button.dataset.themeChoice === selected));
    });
  }
}

themeToggle.addEventListener('click', () => {
  savedTheme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  applyTheme();
  try {
    localStorage.setItem(themeKey, savedTheme);
  } catch {
    // Keep the selected theme for this page even when storage is unavailable.
  }
});

systemTheme.addEventListener('change', applyTheme);
applyTheme();
themeToggle.hidden = false;


function enableTiThemePicker() {
  if (!blackThemeEligible || themePicker) return;
  themePicker = document.createElement('div');
  themePicker.className = 'theme-picker';
  const control = document.createElement('div');
  control.className = 'theme-toggle theme-toggle-ti';
  const track = document.createElement('span');
  track.className = 'theme-track';
  track.setAttribute('role', 'group');
  track.setAttribute('aria-label', 'Escolher tema: Claro, Azul ou Preto');
  const stops = document.createElement('span');
  stops.className = 'theme-stops';
  stops.setAttribute('aria-hidden', 'true');
  const thumb = document.createElement('span');
  thumb.className = 'theme-thumb';
  thumb.setAttribute('aria-hidden', 'true');
  track.append(stops, thumb);
  const choices = [['light', 'Claro'], ['blue', 'Azul'], ['black', 'Preto']];
  choices.forEach(([value, text], index) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'theme-position';
    button.dataset.themeChoice = value;
    button.style.left = (index * 25) + 'px';
    button.setAttribute('aria-label', 'Tema ' + text);
    button.title = text;
    button.addEventListener('click', () => {
      savedTheme = value === 'light' ? 'light' : 'dark';
      if (value !== 'light') darkVariant = value === 'black' ? 'black' : 'standard';
      applyTheme();
      try {
        localStorage.setItem(themeKey, savedTheme);
        localStorage.setItem('hnsp-portal-dark-variant', darkVariant);
      } catch {
        // The selection still works when storage is unavailable.
      }
    });
    button.addEventListener('keydown', event => {
      if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].indexOf(event.key) === -1) return;
      event.preventDefault();
      const destination = event.key === 'Home' ? 0 : event.key === 'End' ? 2 :
        (index + (event.key === 'ArrowRight' ? 1 : 2)) % 3;
      const target = track.querySelectorAll('button')[destination];
      target.focus();
      target.click();
    });
    track.appendChild(button);
  });
  const label = document.createElement('span');
  label.className = 'theme-label';
  control.append(track, label);
  themePicker.appendChild(control);
  themeToggle.parentNode.classList.add('has-theme-picker');
  themeToggle.parentNode.insertBefore(themePicker, themeToggle);
  themeToggle.hidden = true;
}

// Eligibility is checked by the server for each page, never stored on a shared PC.
if (window.location.hostname === 'portal.example.test') {
  window.portalIdentityRequest = fetch('/_nsp/atalhos-auto', {
    credentials: 'same-origin', cache: 'no-store',
  }).then(response => {
    if (!response.ok) throw new Error('Identidade indisponível');
    return response.json();
  }).then(data => {
    blackThemeEligible = !!(data.appearance && data.appearance.blackTheme === true);
    enableTiThemePicker();
    applyTheme();
    return data;
  }).catch(() => null);
} else if (window.location.protocol === 'file:' && new URLSearchParams(window.location.search).get('piloto') === 'ti') {
  blackThemeEligible = true;
  enableTiThemePicker();
  applyTheme();
}
