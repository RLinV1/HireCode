'use strict';

const byId = id => document.getElementById(id);
const accountButton = byId('account-button');
const signup = byId('signup-button');
const dialog = byId('account-dialog');
const authForm = byId('auth-form');
const authSubmit = byId('auth-submit');
const authSwitch = byId('auth-switch');
const password = byId('password');
const logout = byId('logout');
const upgrade = byId('upgrade');
const manageBilling = byId('manage-billing');
const authStatus = byId('auth-status');
const billingStatus = byId('billing-status');
let account;
let signingUp = false;
let openingCheckout = false;
let billingBusy = false;
let exerciseIntent = null;
const exerciseKeys = ['exercise', 'mode', 'q', 'language', 'kind', 'difficulty'];

async function api(path, body) {
  const response = await fetch('/api' + path, {
    cache: 'no-store',
    ...(body === undefined ? {} : {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(body)
    })
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || data.message || 'Request failed. Try again.');
  return data;
}

function status(element, message = '', error = false) {
  element.textContent = message;
  element.dataset.error = String(error);
}

function renderAccount() {
  const user = account?.user;
  const pro = user?.plan === 'pro';
  const authLabel = signingUp ? 'Create an account' : 'Log in';
  accountButton.textContent = user ? 'Account' : 'Log in';
  signup.hidden = Boolean(user);
  byId('account-title').textContent = user ? 'Your account' : authLabel;
  authForm.hidden = Boolean(user);
  byId('account-details').hidden = !user;
  byId('account-email').textContent = user?.email || '';
  byId('account-plan').textContent = pro ? 'Pro plan' : 'Free plan';
  authSubmit.textContent = authLabel;
  authSwitch.textContent = signingUp ? 'I already have an account' : 'Create an account';
  password.autocomplete = signingUp ? 'new-password' : 'current-password';
  if (account) byId('pro-price').textContent = account.billingEnabled ? account.priceLabel : 'Checkout unavailable on this installation';
  upgrade.disabled = !account?.billingEnabled || billingBusy;
  upgrade.hidden = pro;
  byId('pro-active').hidden = !pro;
  manageBilling.hidden = !account?.billingEnabled || !(user?.canManageBilling || pro);
  manageBilling.disabled = billingBusy;
}

function showAccount(offerCheckout = false, createAccount = false) {
  openingCheckout = offerCheckout;
  signingUp = (offerCheckout || createAccount) && !account?.user;
  status(authStatus, exerciseIntent ? 'Log in or create a free account to open this exercise.'
    : offerCheckout ? 'Sign in or create an account to continue to checkout.' : '');
  renderAccount();
  if (!dialog.open) dialog.showModal();
  if (!account?.user) byId('email').focus();
}

function resumeExercise() {
  if (!exerciseIntent || !account?.user || !dialog.open || location.hash !== '#signup') return false;
  location.replace(`/workbench?${exerciseIntent}`);
  return true;
}

function showHashDialog() {
  exerciseIntent = null;
  if (location.hash === '#account') showAccount();
  if (location.hash !== '#signup') return;
  const query = new URLSearchParams(location.search);
  if (query.get('exercise')) {
    exerciseIntent = new URLSearchParams();
    for (const key of exerciseKeys) {
      if (query.has(key)) exerciseIntent.set(key, query.get(key));
    }
  }
  showAccount(false, true);
  resumeExercise();
}

async function openBilling(path, feedback) {
  billingBusy = true;
  renderAccount();
  status(feedback, 'Opening Stripe…');
  try {
    const {url} = await api(path, {});
    window.location.assign(url);
  } catch (error) {
    status(feedback, error.message, true);
  } finally {
    billingBusy = false;
    renderAccount();
  }
}

accountButton.addEventListener('click', () => showAccount());
signup.addEventListener('click', () => showAccount(false, true));
dialog.addEventListener('close', () => {
  openingCheckout = false;
  authForm.reset();
  if (location.hash === '#account' || location.hash === '#signup') {
    const clean = new URL(location.href);
    clean.hash = '';
    if (exerciseIntent) for (const key of exerciseKeys) clean.searchParams.delete(key);
    history.replaceState(null, '', clean);
  }
  exerciseIntent = null;
});
window.addEventListener('hashchange', showHashDialog);
authSwitch.addEventListener('click', () => {
  signingUp = !signingUp;
  password.value = '';
  status(authStatus);
  renderAccount();
});
authForm.addEventListener('submit', async event => {
  event.preventDefault();
  authSubmit.disabled = true;
  authSwitch.disabled = true;
  status(authStatus);
  try {
    account = await api(signingUp ? '/signup' : '/login', Object.fromEntries(new FormData(authForm)));
    authForm.reset();
    renderAccount();
    if (resumeExercise()) return;
    if (dialog.open && openingCheckout && account.user?.plan !== 'pro' && account.billingEnabled) {
      await openBilling('/checkout', authStatus);
    } else if (dialog.open) {
      logout.focus();
    }
  } catch (error) {
    status(authStatus, error.message, true);
  } finally {
    authSubmit.disabled = false;
    authSwitch.disabled = false;
  }
});
logout.addEventListener('click', async () => {
  logout.disabled = true;
  status(authStatus);
  try {
    account = await api('/logout', {});
    signingUp = false;
    renderAccount();
    byId('email').focus();
  } catch (error) {
    status(authStatus, error.message, true);
  } finally {
    logout.disabled = false;
  }
});
upgrade.addEventListener('click', () => {
  if (account?.user) openBilling('/checkout', billingStatus);
  else showAccount(true);
});
manageBilling.addEventListener('click', () => openBilling('/billing-portal', authStatus));

async function loadAccount() {
  try {
    const loaded = await api('/account');
    account ??= loaded;
    renderAccount();
    if (resumeExercise()) return;
    const outcome = new URLSearchParams(location.search).get('billing');
    if (outcome === 'success') {
      status(billingStatus, account.user?.plan === 'pro'
        ? 'Pro is active. Open the workbench to save a checkpoint.'
        : 'Stripe returned from checkout. Sign in with the account you used and refresh to check your plan.');
    }
    if (outcome === 'cancel') status(billingStatus, 'Checkout was canceled. You can try again whenever you’re ready.');
    if (outcome === 'return') status(billingStatus, 'You returned from Stripe. Your current plan is shown here.');
    if (['success', 'cancel', 'return'].includes(outcome)) {
      history.replaceState(null, '', location.pathname + '#pricing');
      byId('pricing').scrollIntoView();
    }
  } catch {
    byId('pro-price').textContent = 'Couldn’t check billing availability. Reload to try again.';
  }
}

showHashDialog();
loadAccount();

const traceButton = byId('trace-button');
const preview = document.querySelector('.preview');
const trace = preview.querySelector('.trace');
const result = preview.querySelector('.result');
const operator = byId('operator');
const resultTitle = byId('result-title');
const resultDetail = byId('result-detail');
const traceStatus = byId('trace-status');
const pause = duration => new Promise(resolve => setTimeout(resolve, duration));

traceButton.addEventListener('click', async () => {
  if (traceButton.getAttribute('aria-disabled') === 'true') return;
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
  traceButton.setAttribute('aria-disabled', 'true');
  preview.dataset.fixed = 'false';
  operator.textContent = '>';
  result.dataset.state = 'failed';
  resultTitle.textContent = 'Boundary test failed';
  resultDetail.textContent = '$50.00 subtotal → standard shipping';
  traceStatus.textContent = 'The boundary test fails because the original comparison excludes exactly $50.';
  delete trace.dataset.state;
  if (!reducedMotion) await pause(30);
  trace.dataset.state = 'tracing';
  if (!reducedMotion) await pause(750);
  operator.textContent = '>=';
  preview.dataset.fixed = 'true';
  result.dataset.state = 'passed';
  resultTitle.textContent = 'Boundary test passed';
  resultDetail.textContent = '$50.00 subtotal → $0 shipping';
  traceStatus.textContent = 'The updated comparison includes exactly $50. The boundary test passes with $0 shipping.';
  traceButton.textContent = 'Replay the trace';
  traceButton.removeAttribute('aria-disabled');
});
