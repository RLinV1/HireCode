'use strict';

const $ = id => document.getElementById(id);
const entryParams = new URLSearchParams(location.search);
const practiceMode = entryParams.get('mode');
const guideOnly = practiceMode === 'guide';
const catalogURL = new URL('/exercises', location.origin);
for (const key of ['q', 'language', 'kind', 'difficulty']) {
  const value = entryParams.get(key);
  if (value) catalogURL.searchParams.set(key, value);
}
$('browse-exercises').href = catalogURL.href;
const practiceParams = new URLSearchParams(catalogURL.search);
if (practiceMode === 'full' || guideOnly) practiceParams.set('mode', practiceMode);
let exercise;
let files = {};
let baseline = {};
let activeFile;
let latestTest = null;
let step = 0;
let savedWalkthroughStep;
let draft;
let generation = 0;
let modelBusy = false;
let testBusy = false;
let accountUser = null;
let checkpointBusy = false;
let providerSettings = null;

function draftKey(id) {
  return accountUser ? `repo-lab:user:${accountUser.email}:${id}` : `repo-lab:${id}`;
}

function status(message) {
  $('global-status').textContent = message;
}

function element(tag, text, className) {
  const result = document.createElement(tag);
  if (text !== undefined) result.textContent = text;
  if (className) result.className = className;
  return result;
}

async function api(path, body) {
  const response = await fetch(path, body === undefined ? {} : {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body)
  });
  let result;
  try {
    result = await response.json();
  } catch {
    throw new Error('Unreadable server response. Check the terminal and try again.');
  }
  if (!response.ok) {
    const error = new Error(result.error || result.message || `Request failed (${response.status}).`);
    error.status = response.status;
    throw error;
  }
  return result;
}

function save() {
  try {
    const savedStep = guideOnly ? savedWalkthroughStep : step;
    localStorage.setItem(draftKey(exercise.id), JSON.stringify({files, latestTest, activeFile, step: savedStep}));
    $('saved-state').textContent = 'Edits saved in this browser';
  } catch {
    $('saved-state').textContent = 'Storage unavailable — download to keep edits';
  }
}

function setView(view) {
  document.querySelector('.work-grid').dataset.view = view;
  document.querySelectorAll('.mobile-tabs button').forEach(button => {
    button.classList.toggle('active', button.dataset.view === view);
  });
}

function renderFiles() {
  $('file-list').replaceChildren();
  Object.keys(files).sort().forEach(path => {
    const changed = files[path] !== baseline[path];
    const button = element('button', path + (changed ? ' •' : ''), 'file');
    button.classList.toggle('active', path === activeFile);
    button.onclick = () => openFile(path);
    $('file-list').append(button);
  });
}

function lineNumbers() {
  $('line-numbers').textContent = $('editor').value.split('\n').map((_, index) => index + 1).join('\n');
}

function openFile(path, line, remember = true) {
  if (!(path in files)) return;
  activeFile = path;
  $('readme-content').hidden = true;
  $('editor-wrap').hidden = false;
  $('file-name').textContent = path;
  $('editor').value = files[path];
  $('file-modified').textContent = files[path] !== baseline[path] ? 'Modified' : 'Starter revision';
  lineNumbers();
  renderFiles();
  setView('code');
  if (remember) save();
  if (line) {
    const before = files[path].split('\n').slice(0, Math.max(0, line - 1)).join('\n');
    const start = before.length + (line > 1 ? 1 : 0);
    $('editor').focus();
    $('editor').setSelectionRange(start, start + (files[path].split('\n')[line - 1] || '').length);
    $('editor').scrollTop = Math.max(0, (line - 5) * 21.6);
  }
}

function renderTest() {
  const badge = $('test-state');
  badge.className = 'test-state';
  if (!latestTest) {
    badge.textContent = 'Not run';
    $('test-output').textContent = exercise.runnerUnavailableReason || 'Run the starter tests to establish your baseline.\nResults come from the configured local runner.';
    return;
  }
  const stale = latestTest.snapshot !== JSON.stringify(files);
  badge.textContent = stale ? 'Stale · files changed' : {
    passed: 'Passed', failed: 'Failed', unavailable: 'Runner unavailable'
  }[latestTest.status] || latestTest.status;
  badge.classList.add(stale ? 'stale' : latestTest.status);
  $('test-output').textContent = latestTest.output;
}

function updateActions() {
  $('run').disabled = testBusy || !exercise?.runnable;
  $('run').textContent = testBusy ? 'Running tests…' : 'Run tests ↗';
  $('ask').disabled = modelBusy || !exercise;
  $('ask').textContent = modelBusy ? 'Working…' : {
    ask: 'Ask assistant', edit: 'Propose changes', guide: 'Get guidance'
  }[$('assistant-mode').value];
  $('checkpoint-actions').hidden = accountUser?.plan !== 'pro';
  $('save-checkpoint').disabled = checkpointBusy;
  $('restore-checkpoint').disabled = checkpointBusy;
}

async function load(id) {
  const request = ++generation;
  modelBusy = false;
  testBusy = false;
  $('workspace').hidden = true;
  status('Opening exercise…');
  try {
    const current = await api(`/api/exercises/${encodeURIComponent(id)}${guideOnly ? '?mode=guide' : ''}`);
    if (request !== generation) return;
    exercise = current;
    baseline = {...current.files};
    files = {...baseline};
    latestTest = null;
    step = 0;
    savedWalkthroughStep = undefined;
    let savedFile;
    try {
      const saved = JSON.parse(localStorage.getItem(draftKey(id)));
      if (saved?.files && typeof saved.files === 'object') {
        for (const path of Object.keys(baseline)) {
          if (typeof saved.files[path] === 'string') files[path] = saved.files[path];
        }
        latestTest = saved.latestTest || null;
        savedFile = typeof saved.activeFile === 'string' && Object.hasOwn(files, saved.activeFile) ? saved.activeFile : null;
        if (Number.isInteger(saved.step) && saved.step >= 0) {
          savedWalkthroughStep = saved.step;
          if (saved.step < (current.steps?.length || 0)) step = saved.step;
        }
      }
    } catch { /* A malformed browser draft must not hide the starter exercise. */ }
    $('messages').replaceChildren(element('div', 'Where does this behavior live? Trace the request from its entry point.', 'assistant-message'));
    $('workspace').hidden = false;
    $('ticket-title').textContent = current.title;
    $('language').textContent = current.language;
    $('kind').textContent = current.kind;
    $('difficulty').textContent = current.difficulty || '';
    $('difficulty').hidden = !current.difficulty;
    $('run').title = current.runnerUnavailableReason || 'Run the current files';
    openFile(savedFile || (current.entry in files ? current.entry : Object.keys(files)[0]), undefined, false);
    renderStep();
    renderTest();
    updateActions();
    const workbenchParams = new URLSearchParams(practiceParams);
    workbenchParams.set('exercise', id);
    history.replaceState(null, '', `/workbench?${workbenchParams}`);
    status(current.runnerUnavailableReason || '');
  } catch (error) {
    if (request !== generation) return;
    if (error.status === 401) {
      const next = new URL('/landing.html', location.origin);
      next.search = practiceParams;
      next.searchParams.set('exercise', id);
      next.hash = 'signup';
      location.assign(next);
      return;
    }
    status(`Could not open exercise: ${error.message}`);
  }
}

function renderStep() {
  const steps = exercise.steps || [];
  const current = steps[step];
  $('step-position').textContent = steps.length ? `Step ${step + 1} of ${steps.length}` : 'No walkthrough supplied';
  $('step-title').textContent = current?.title || 'Explore independently';
  $('step-body').textContent = current?.body || 'Read the ticket, inspect the repository, and run tests. The assistant is optional.';
  $('step-back').disabled = step === 0;
  $('step-next').disabled = step >= steps.length - 1;
}

$('editor').addEventListener('input', () => {
  files[activeFile] = $('editor').value;
  lineNumbers();
  $('file-modified').textContent = files[activeFile] !== baseline[activeFile] ? 'Modified' : 'Starter revision';
  renderFiles();
  renderTest();
  save();
});
$('editor').addEventListener('scroll', () => {
  $('line-numbers').scrollTop = $('editor').scrollTop;
});
$('editor').addEventListener('keydown', event => {
  if (event.key !== 'Tab') return;
  event.preventDefault();
  event.target.setRangeText('    ', event.target.selectionStart, event.target.selectionEnd, 'end');
  event.target.dispatchEvent(new Event('input'));
});
$('readme').onclick = () => {
  $('file-name').textContent = 'Candidate README';
  $('file-modified').textContent = 'Ticket & repository contract';
  $('editor-wrap').hidden = true;
  $('readme-content').hidden = false;
  $('readme-content').textContent = exercise.readme;
  setView('code');
};
$('reset').onclick = () => {
  if (!confirm('Reset this exercise to its starter files? Your local changes will be removed.')) return;
  files = {...baseline};
  latestTest = null;
  save();
  openFile(activeFile);
  renderTest();
  status('Starter files restored.');
};

async function checkpoint(restore) {
  if (checkpointBusy || !exercise || accountUser?.plan !== 'pro') return;
  const current = generation;
  const snapshot = JSON.stringify(files);
  const path = `/api/checkpoints/${encodeURIComponent(exercise.id)}`;
  checkpointBusy = true;
  updateActions();
  try {
    const result = await api(path, restore ? undefined : {files: {...files}, expectedEmail: accountUser.email});
    if (generation !== current) return;
    if (!restore) {
      status('Checkpoint saved to your account.');
      return;
    }
    if (!result.checkpoint) {
      status('Save a checkpoint for this exercise first.');
      return;
    }
    if (snapshot !== JSON.stringify(files)) {
      status('The editor changed while your checkpoint loaded. Restore again when ready.');
      return;
    }
    if (!confirm('Replace the files in this attempt with your saved checkpoint?')) return;
    files = {...baseline, ...result.checkpoint.files};
    save();
    openFile(activeFile);
    renderTest();
    status('Account checkpoint restored.');
  } catch (error) {
    if (generation === current) status(error.message);
  } finally {
    checkpointBusy = false;
    updateActions();
  }
}
$('save-checkpoint').onclick = () => checkpoint(false);
$('restore-checkpoint').onclick = () => checkpoint(true);
$('run').onclick = async () => {
  if (testBusy || !exercise.runnable) return;
  const request = generation;
  const id = exercise.id;
  const snapshot = JSON.stringify(files);
  testBusy = true;
  updateActions();
  $('test-state').textContent = 'Running';
  $('test-state').className = 'test-state running';
  setView('results');
  try {
    const result = await api(`/api/exercises/${encodeURIComponent(id)}/test`, {files: JSON.parse(snapshot)});
    if (request !== generation) return;
    latestTest = {...result, snapshot};
  } catch (error) {
    if (request !== generation) return;
    latestTest = {status: 'unavailable', output: error.message, snapshot};
  } finally {
    if (request === generation) {
      testBusy = false;
      renderTest();
      save();
      updateActions();
    }
  }
};

function mode(demo) {
  if (guideOnly) return;
  $('demo-panel').hidden = !demo;
  for (const name of ['practice', 'demo']) {
    const selected = (name === 'demo') === demo;
    $(name).classList.toggle('active', selected);
    $(name).setAttribute('aria-pressed', String(selected));
  }
}
$('practice').onclick = () => mode(false);
$('demo').onclick = () => mode(true);
$('demo').hidden = guideOnly;
if (guideOnly) $('practice').textContent = 'Guide';
$('step-back').onclick = () => { step--; renderStep(); save(); };
$('step-next').onclick = () => { step++; renderStep(); save(); };
document.querySelectorAll('.mobile-tabs button').forEach(button => {
  button.onclick = () => setView(button.dataset.view);
});

const connection = element('section', undefined, 'connection');
connection.innerHTML = '<div class="connection-heading"><strong>AI connection</strong><div><button type="button" id="refresh-agent" class="text-button">Refresh</button> <button type="button" id="provider-settings" class="text-button">Settings</button></div></div><p id="agent-status" role="status">Checking connection…</p><p id="login-help" hidden>Run <code>codex login</code> in the server terminal and complete the official sign-in. Then refresh here.</p>';
document.querySelector('.assistant-intro').before(connection);
const modeLabel = element('label', 'Assistant mode');
modeLabel.htmlFor = 'assistant-mode';
const assistantMode = element('select');
assistantMode.id = 'assistant-mode';
if (guideOnly) {
  assistantMode.append(new Option('Guide — get a question or hint', 'guide'));
  assistantMode.disabled = true;
  $('question').placeholder = 'Where are you stuck?';
  $('question-label').textContent = 'Ask for a coaching question';
} else {
  assistantMode.append(new Option('Ask — investigate without changes', 'ask'), new Option('Edit — propose changes for review', 'edit'));
}
$('ask-form').prepend(modeLabel, assistantMode);
assistantMode.onchange = updateActions;

async function connectionStatus() {
  $('refresh-agent').disabled = true;
  $('login-help').hidden = true;
  try {
    const settings = providerSettings;
    const result = await (settings ? api('/api/agent/check', settings) : api('/api/agent'));
    if (settings === providerSettings) showConnection(result, settings);
  } catch (error) {
    $('agent-status').textContent = `Connection unavailable: ${error.message}`;
  } finally {
    $('refresh-agent').disabled = false;
  }
}
$('refresh-agent').onclick = connectionStatus;

function showConnection(result, settings) {
  const name = settings ? (settings.provider === 'openai' ? 'OpenAI' : 'Ollama') : result.label || result.provider;
  const message = result.message || (result.connected ? 'Connected' : 'Connection required');
  $('agent-status').textContent = typeof name === 'string' && !message.toLowerCase().includes(name.toLowerCase())
    ? `${name} · ${message}`
    : message;
  $('login-help').hidden = Boolean(settings || result.connected || (name && !/codex|chatgpt/i.test(name)));
}

const providerDialog = $('provider-dialog');
const providerForm = $('provider-form');
const providerSelect = $('provider-select');
const providerKey = $('provider-key');
const providerModel = $('provider-model');
let providerCheckGeneration = 0;

function setProviderCheckPending(pending) {
  providerSelect.disabled = pending;
  providerModel.disabled = pending;
  providerKey.disabled = pending;
  $('provider-submit').disabled = pending;
}

function renderProviderFields() {
  const openAI = providerSelect.value === 'openai';
  const custom = providerSelect.value !== 'default';
  $('provider-model-field').hidden = !custom;
  $('provider-key-field').hidden = !openAI;
  providerModel.required = custom;
  providerKey.required = openAI;
  providerModel.placeholder = providerSelect.value === 'ollama' ? 'qwen3:8b' : '';
  $('provider-note').textContent = {
    default: 'Use the local Codex CLI or the model server configured for this installation.',
    openai: 'Your API key stays in page memory until you leave or reload. Assistant requests send your question, current files, and latest test results to OpenAI and may incur API charges.',
    ollama: 'Connect to Ollama on 127.0.0.1:11434. Enter an installed model tag such as qwen3:8b.'
  }[providerSelect.value];
  if (!openAI) providerKey.value = '';
}

$('provider-settings').onclick = () => {
  providerCheckGeneration++;
  setProviderCheckPending(false);
  providerSelect.value = providerSettings?.provider || 'default';
  providerModel.value = providerSettings?.model || '';
  providerKey.value = providerSettings?.apiKey || '';
  $('provider-feedback').textContent = '';
  renderProviderFields();
  providerDialog.showModal();
};
providerSelect.onchange = renderProviderFields;
$('provider-cancel').onclick = () => providerDialog.close();
providerDialog.onclose = () => {
  if (providerDialog.open) return;
  providerCheckGeneration++;
  providerKey.value = '';
  setProviderCheckPending(false);
};
window.addEventListener('pagehide', () => {
  providerSettings = null;
  providerKey.value = '';
  providerCheckGeneration++;
  if (providerDialog.open) providerDialog.close();
});
window.addEventListener('pageshow', event => {
  if (event.persisted) connectionStatus();
});
providerForm.onsubmit = async event => {
  event.preventDefault();
  const provider = providerSelect.value;
  if (provider === 'default') {
    providerSettings = null;
    providerDialog.close();
    connectionStatus();
    return;
  }
  const settings = {provider, model: providerModel.value.trim()};
  if (provider === 'openai') settings.apiKey = providerKey.value.trim();
  const request = ++providerCheckGeneration;
  setProviderCheckPending(true);
  $('provider-feedback').textContent = 'Checking connection…';
  try {
    const result = await api('/api/agent/check', settings);
    if (request !== providerCheckGeneration || !providerDialog.open) return;
    if (!result.connected) throw new Error(result.message || 'Connection unavailable.');
    providerSettings = settings;
    showConnection(result, settings);
    providerDialog.close();
  } catch (error) {
    if (request === providerCheckGeneration && providerDialog.open) $('provider-feedback').textContent = error.message;
  } finally {
    if (request === providerCheckGeneration) setProviderCheckPending(false);
  }
};

function review(changes) {
  $('proposal')?.remove();
  const panel = element('section', undefined, 'proposal');
  panel.id = 'proposal';
  panel.append(element('h3', 'Review proposed changes'), element('p', 'Nothing is applied until you accept. Review every file below.'));
  for (const change of changes) {
    const details = element('details');
    details.open = true;
    details.append(element('summary', change.path), element('h4', 'Before'), element('pre', change.before), element('h4', 'After'), element('pre', change.after));
    panel.append(details);
  }
  const apply = element('button', 'Apply changes', 'button primary');
  const discard = element('button', 'Discard', 'button secondary');
  apply.onclick = () => {
    if (changes.some(change => !(change.path in files) || files[change.path] !== change.before || typeof change.after !== 'string')) {
      status('Proposal is stale or invalid. Your files are preserved. Discard and request a new proposal.');
      apply.disabled = true;
      return;
    }
    for (const change of changes) files[change.path] = change.after;
    save();
    openFile(activeFile);
    renderTest();
    panel.remove();
    status('Changes applied. Run tests to verify your current files.');
  };
  discard.onclick = () => panel.remove();
  panel.append(apply, discard);
  $('messages').append(panel);
}

$('ask-form').onsubmit = async event => {
  event.preventDefault();
  const question = $('question').value.trim();
  if (!question || modelBusy || !exercise) return;
  const request = generation;
  const id = exercise.id;
  const selectedMode = assistantMode.value;
  const snapshot = {...files};
  const lastTest = latestTest ? {
    status: latestTest.status,
    output: String(latestTest.output || '').slice(-6000),
    stale: latestTest.snapshot !== JSON.stringify(files)
  } : null;
  modelBusy = true;
  updateActions();
  $('messages').append(element('div', question, 'user-message'));
  $('question').value = '';
  const pending = element('div', selectedMode === 'edit' ? 'Preparing proposed changes…' : 'Reading current files…', 'assistant-message');
  $('messages').append(pending);
  try {
    const result = await api(`/api/exercises/${encodeURIComponent(id)}/${guideOnly ? 'ask' : selectedMode}`, {
      question, files: snapshot, activeFile, lastTest,
      ...(guideOnly ? {guideOnly: true} : {}),
      ...(providerSettings ? {settings: providerSettings} : {})
    });
    if (request !== generation) return;
    pending.textContent = result.answer || 'No answer returned.';
    for (const citation of result.citations || []) {
      const button = element('button', `${citation.path}:${citation.line}`, 'citation');
      button.onclick = () => openFile(citation.path, citation.line);
      pending.append(button);
    }
    if (selectedMode === 'edit' && result.changes?.length) review(result.changes);
  } catch (error) {
    if (request === generation) pending.textContent = `Assistant unavailable. ${error.message}`;
  } finally {
    if (request === generation) {
      modelBusy = false;
      updateActions();
    }
  }
};

function packageExercise() {
  return {
    title: exercise.title, language: exercise.language, summary: exercise.summary,
    kind: exercise.kind, readme: exercise.readme, files: {...files},
    entry: exercise.entry, steps: exercise.steps || []
  };
}
$('download').onclick = () => {
  const url = URL.createObjectURL(new Blob([JSON.stringify(packageExercise(), null, 2)], {type: 'application/json'}));
  const link = element('a');
  link.href = url;
  link.download = `${exercise.id.replace(/[^a-z0-9-]/gi, '-')}.json`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  status('Exercise downloaded with your current files.');
};
$('share').onclick = async () => {
  const link = new URL('/workbench', location.origin);
  link.search = practiceParams;
  link.searchParams.set('exercise', exercise.id);
  try {
    await navigator.clipboard.writeText(link.href);
    status('Starter revision link copied. To include local edits, download and import a new revision.');
  } catch {
    status(`Starter revision link: ${link.href}`);
  }
};
function setImportOpen(open) {
  $('import-panel').hidden = !open;
  $('import-toggle').setAttribute('aria-expanded', String(open));
  $(open ? 'import-file' : 'import-toggle').focus();
}
$('import-toggle').onclick = () => setImportOpen($('import-panel').hidden);
$('import-close').onclick = () => setImportOpen(false);
$('import-file').onchange = async event => {
  draft = null;
  $('publish').disabled = true;
  $('import-preview').replaceChildren();
  try {
    const file = event.target.files[0];
    if (!file) return;
    if (file.size > 2000000) throw new Error('Choose a JSON package under 2 MB.');
    const value = JSON.parse(await file.text());
    if (typeof value.title !== 'string' || typeof value.readme !== 'string' || !value.files || Array.isArray(value.files) || typeof value.files !== 'object' || !Object.keys(value.files).length) {
      throw new Error('Package needs title, readme, and a non-empty files object.');
    }
    for (const [path, text] of Object.entries(value.files)) {
      if (typeof text !== 'string' || path.startsWith('/') || path.includes('..') || path.includes('\\') || path.includes(':')) throw new Error('Use safe relative file paths with text content.');
    }
    draft = value;
    $('import-preview').append(element('strong', value.title), element('p', `${value.language || 'Unspecified language'} · ${Object.keys(value.files).length} files`));
    const details = element('details');
    details.append(element('summary', 'Preview candidate files & README'), element('pre', Object.keys(value.files).join('\n') + '\n\n' + value.readme));
    $('import-preview').append(details);
    $('publish').disabled = false;
  } catch (error) {
    $('import-preview').textContent = `Could not import: ${error.message}`;
  }
};
$('publish').onclick = async () => {
  if (!draft) return;
  $('publish').disabled = true;
  try {
    const result = await api('/api/exercises', draft);
    await load(result.id);
    setImportOpen(false);
    status('Revision created and listed in the exercise catalog for anyone who can access this installation.');
  } catch (error) {
    status(`Could not create revision: ${error.message}`);
  } finally {
    $('publish').disabled = !draft;
  }
};

(async () => {
  try {
    if (entryParams.get('import') === '1') setImportOpen(true);
    let initial = entryParams.get('exercise');
    const [account, listing] = await Promise.all([
      api('/api/account'),
      initial ? null : api('/api/exercises')
    ]);
    accountUser = account.user;
    $('account-link').textContent = accountUser ? (accountUser.plan === 'pro' ? 'Pro account' : 'Free account') : 'Log in';
    if (listing) {
      initial = listing.exercises.find(item => /python/i.test(item.language))?.id || listing.exercises[0]?.id;
    }
    // Publishing from the direct import link can open a revision while the catalog loads.
    if (generation === 0) {
      if (initial) await load(initial);
      else status('No exercises installed. Import a JSON package to get started.');
    }
  } catch (error) {
    status(`Start the local server and reload. ${error.message}`);
  }
  connectionStatus();
})();
