const assert = require('node:assert/strict');

module.exports = async function checkProvider(page, url) {
  const workbench = new URL('/workbench?exercise=python-checkout', url).href;
  const key = 'sk-browser-test-fixture';
  const calls = [];
  await page.route('**/api/agent/check', async route => {
    const settings = route.request().postDataJSON();
    calls.push(['check', settings]);
    await route.fulfill({json: {
      connected: true, provider: settings.provider, model: settings.model, message: 'Connected to fixture',
    }});
  });
  await page.route('**/api/exercises/python-checkout/*', async route => {
    const action = new URL(route.request().url()).pathname.split('/').pop();
    const body = route.request().postDataJSON();
    calls.push([action, body.settings, body.guideOnly]);
    await route.fulfill({json: {answer: 'Fixture answer', citations: [], changes: []}});
  });

  async function select(provider, model, apiKey) {
    await page.locator('#provider-settings').click();
    const dialog = page.getByRole('dialog', {name: 'AI provider settings'});
    await dialog.getByLabel('Provider', {exact: true}).selectOption(provider);
    await dialog.getByLabel('Model ID').fill(model);
    if (apiKey) await dialog.getByLabel('OpenAI API key').fill(apiKey);
    else assert.equal(await dialog.getByLabel('OpenAI API key').isVisible(), false);
    await dialog.getByRole('button', {name: 'Use provider'}).click();
    await dialog.waitFor({state: 'hidden'});
  }

  async function assistant(mode) {
    if (mode !== 'guide') await page.locator('#assistant-mode').selectOption(mode);
    const finished = page.waitForResponse(response => response.url().endsWith(mode === 'edit' ? '/edit' : '/ask'));
    await page.locator('#question').fill('How does shipping work?');
    await page.locator('#ask').click();
    await finished;
    await page.waitForFunction(() => !document.querySelector('#ask').disabled);
  }

  const openai = {provider: 'openai', model: 'gpt-fixture', apiKey: key};
  const ollama = {provider: 'ollama', model: 'fixture:latest'};
  await page.goto(workbench);
  await select('openai', openai.model, key);
  await assistant('ask');
  await assistant('edit');
  assert.equal(await page.locator('#provider-key').inputValue(), '');
  assert.equal(await page.evaluate(secret =>
    [...Object.values(localStorage), ...Object.values(sessionStorage)].some(value => value.includes(secret)), key), false);
  await select('ollama', ollama.model);
  await assistant('ask');

  await page.reload();
  await assistant('ask');
  await page.goto(workbench + '&mode=guide&difficulty=easy');
  await page.locator('#editor').waitFor();
  assert.equal(await page.locator('#assistant-mode').isDisabled(), true);
  assert.equal(await page.locator('#assistant-mode').inputValue(), 'guide');
  assert.equal(await page.locator('#demo').isVisible(), false);
  assert.equal(new URL(page.url()).searchParams.get('difficulty'), 'easy');
  await assistant('guide');
  assert.deepEqual(calls, [
    ['check', openai], ['ask', openai, undefined], ['edit', openai, undefined],
    ['check', ollama], ['ask', ollama, undefined], ['ask', undefined, undefined],
    ['ask', undefined, true],
  ]);
};
