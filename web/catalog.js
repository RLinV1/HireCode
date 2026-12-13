'use strict';

const $ = id => document.getElementById(id);
const search = $('exercise-search');
const clear = $('clear-search');
const languageFilter = $('filter-language');
const kindFilter = $('filter-kind');
const difficultyFilter = $('filter-difficulty');
const filters = [languageFilter, kindFilter, difficultyFilter];
const clearFilters = $('clear-filters');
const status = $('catalog-status');
const results = $('catalog-results');
const empty = $('catalog-empty');
const importLink = $('import-exercise');
const retry = $('retry-catalog');
const practiceMode = $('practice-mode');
const difficultyRanks = new Map([
  ['Easy', 0], ['Medium', 1], ['Hard', 2], ['Unranked', 3]
]);
const taskTypeTerms = new Map([
  ['bug', 'bug fixes'],
  ['security', 'security vulnerabilities'],
  ['feature', 'features']
]);
const taskTypeLabels = new Map([
  ['bug', 'Bug fixes'],
  ['security', 'Security issues'],
  ['feature', 'Features']
]);
let exercises = null;
let ticketUrl;

function compareDifficulty(a, b) {
  return difficultyRanks.get(a) - difficultyRanks.get(b);
}

function startPractice(mode) {
  const destination = new URL(ticketUrl);
  destination.searchParams.set('mode', mode);
  practiceMode.close();
  location.assign(destination);
}

function create(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}

function renderExercise(exercise, catalogParams) {
  const row = document.createElement('li');
  const link = document.createElement('a');
  const params = new URLSearchParams(catalogParams);
  params.set('exercise', exercise.id);
  link.href = `/workbench?${params}`;
  link.setAttribute('aria-haspopup', 'dialog');
  link.addEventListener('click', event => {
    event.preventDefault();
    ticketUrl = link.href;
    $('practice-ticket').textContent = exercise.title;
    practiceMode.showModal();
  });

  const meta = create('div', '', 'catalog-meta');
  meta.append(
    create('span', exercise.language),
    create('span', exercise.kind, 'catalog-kind'),
    create('span', exercise.difficulty, 'catalog-difficulty')
  );
  if (exercise.locked) meta.append(create('span', 'Free account', 'catalog-locked'));
  const content = create('div', '', 'catalog-ticket');
  content.append(create('h2', exercise.title), create('p', exercise.summary));
  const arrow = create('span', '→', 'catalog-arrow');
  arrow.setAttribute('aria-hidden', 'true');

  link.append(meta, content, arrow);
  row.append(link);
  return row;
}

function renderResults() {
  const query = search.value.trim().toLowerCase();
  const selectedLanguage = languageFilter.value;
  const selectedKind = kindFilter.value;
  const selectedDifficulty = difficultyFilter.value;
  const hasFilters = filters.some(filter => filter.value);
  clear.hidden = !search.value;
  clearFilters.hidden = !hasFilters;
  if (!exercises) return;

  const words = query.split(/\s+/).filter(Boolean);
  const unavailable = filters.some(filter => filter.selectedOptions[0]?.hasAttribute('data-unavailable'));
  const matches = exercises.filter(({title, summary, language, kind, difficulty}) => {
    if (unavailable) return false;
    if (selectedLanguage && language !== selectedLanguage) return false;
    if (selectedKind && kind !== selectedKind) return false;
    if (selectedDifficulty && difficulty !== selectedDifficulty) return false;
    const searchable = [
      title, summary, language, kind, taskTypeTerms.get(kind.toLowerCase()), taskTypeLabels.get(kind)
    ].join(' ').toLowerCase();
    return words.every(word => searchable.includes(word));
  }).sort((a, b) => compareDifficulty(a.difficulty, b.difficulty));

  const count = matches.length;
  const catalogParams = activeSearchParams();
  status.textContent = `${count} ${count === 1 ? 'exercise' : 'exercises'}`;
  results.replaceChildren(...matches.map(exercise => renderExercise(exercise, catalogParams)));
  results.hidden = count === 0;
  empty.hidden = count > 0;
  const importParams = new URLSearchParams(catalogParams);
  importParams.set('import', '1');
  importLink.href = `/workbench?${importParams}`;
  importLink.hidden = false;
  if (count === 0) {
    const hasExercises = exercises.length > 0;
    $('empty-title').textContent = hasExercises ? 'No matching exercises' : 'No exercises available';
    let detail = 'Add an exercise by importing a JSON package.';
    if (hasExercises) {
      detail = hasFilters
        ? 'Change the search or filters, or clear all to see every exercise.'
        : 'Try a different search or clear it to see all exercises.';
    }
    $('empty-detail').textContent = detail;
  }
}

function syncFilterOptions(filter, selected) {
  const values = new Set((exercises || [])
    .map(exercise => exercise[filter.name])
    .filter(value => value.trim()));
  const labels = new Set(Array.from(values, value => value.toLowerCase()));
  const options = Array.from(values, value => {
    let label = filter === kindFilter ? taskTypeLabels.get(value) : null;
    if (label && labels.has(label.toLowerCase())) label = `${label} (${value})`;
    return new Option(label || value, value);
  }).sort((a, b) => filter === difficultyFilter
    ? compareDifficulty(a.value, b.value)
    : a.text.localeCompare(b.text));

  if (selected && !values.has(selected)) {
    const option = new Option(exercises ? `Unavailable: ${selected}` : selected, selected);
    option.dataset.unavailable = '';
    options.push(option);
  }
  filter.replaceChildren(filter.options[0], ...options);
  filter.value = selected;
  filter.disabled = values.size === 0 && !selected;
}

function syncFromUrl() {
  const params = new URLSearchParams(location.search);
  search.value = params.get('q') || '';
  filters.forEach(filter => syncFilterOptions(filter, params.get(filter.name) || ''));
  renderResults();
}

function activeSearchParams() {
  const params = new URLSearchParams();
  const query = search.value.trim();
  if (query) params.set(search.name, query);
  for (const filter of filters) {
    if (filter.value) params.set(filter.name, filter.value);
  }
  return params;
}

function updateSearch(recordHistory = false) {
  const url = new URL(location.href);
  const params = activeSearchParams();
  for (const field of [search, ...filters]) {
    const name = field.name;
    const value = params.get(name);
    if (value) url.searchParams.set(name, value);
    else url.searchParams.delete(name);
  }
  if (url.href !== location.href) {
    if (recordHistory) history.pushState(null, '', url);
    else history.replaceState(null, '', url);
  }
  renderResults();
}

async function loadExercises() {
  status.textContent = 'Loading exercises…';
  empty.hidden = true;
  results.hidden = true;
  importLink.hidden = true;
  retry.hidden = true;
  try {
    const response = await fetch('/api/exercises', {cache: 'no-store'});
    if (!response.ok) throw new Error(`Request failed (${response.status})`);
    const catalog = await response.json();
    if (!Array.isArray(catalog.exercises)) throw new Error('Unreadable catalog');
    exercises = catalog.exercises.map(exercise => ({
      ...exercise,
      difficulty: difficultyRanks.has(exercise.difficulty) ? exercise.difficulty : 'Unranked'
    }));
    syncFromUrl();
  } catch {
    exercises = null;
    results.hidden = true;
    status.textContent = 'Could not load exercises.';
    $('empty-title').textContent = 'The catalog is unavailable';
    $('empty-detail').textContent = 'Make sure the server is running, then try again.';
    empty.hidden = false;
    retry.hidden = false;
  }
}

search.addEventListener('input', () => updateSearch());
$('start-full').addEventListener('click', () => startPractice('full'));
$('start-guide').addEventListener('click', () => startPractice('guide'));
search.form.addEventListener('submit', event => {
  event.preventDefault();
  updateSearch();
});
clear.addEventListener('click', () => {
  search.value = '';
  updateSearch();
  search.focus();
});
filters.forEach(filter => filter.addEventListener('change', () => {
  filter.querySelector('[data-unavailable]')?.remove();
  updateSearch(true);
}));
clearFilters.addEventListener('click', () => {
  search.value = '';
  filters.forEach(filter => syncFilterOptions(filter, ''));
  updateSearch(true);
  search.focus();
});
retry.addEventListener('click', () => {
  search.focus();
  loadExercises();
});
window.addEventListener('popstate', syncFromUrl);
window.addEventListener('pageshow', event => {
  if (event.persisted) loadExercises();
});
syncFromUrl();
loadExercises();
