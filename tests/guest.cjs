const assert = require('node:assert/strict');

module.exports = async function checkGuest(page, base) {
  const checkoutURL = base + '/workbench?exercise=python-checkout';
  const bonusIds = ['python-transfers', 'typescript-search', 'java-delivery'];
  const editor = page.locator('#editor');

  await page.goto(checkoutURL);
  await editor.waitFor();
  await page.locator('#run').click();
  await page.waitForFunction(() => document.querySelector('#test-state').textContent === 'Failed');
  const starter = await editor.inputValue();
  const draft = starter.replace('> FREE_SHIPPING_CENTS', '>= FREE_SHIPPING_CENTS');
  assert.notEqual(draft, starter);
  await editor.fill(draft);
  await page.locator('#run').click();
  await page.waitForFunction(() => document.querySelector('#test-state').textContent === 'Passed');
  await page.reload();
  await editor.waitFor();
  assert.equal(await editor.inputValue(), draft);

  for (const id of bonusIds) {
    const endpoint = base + '/api/exercises/' + id;
    assert.equal((await page.request.get(endpoint)).status(), 401, id);
    for (const action of ['test', 'ask', 'edit']) {
      const response = await page.request.post(endpoint + '/' + action, {
        data: { files: {}, question: 'How does this work?' }
      });
      assert.equal(response.status(), 401, id + '/' + action);
    }
  }

  await page.goto(base + '/exercises?q=transfers&language=Python&kind=bug&difficulty=Hard');
  const locked = page.locator('#catalog-results a[href*="exercise=python-transfers"]');
  await locked.getByText('Free account', { exact: true }).waitFor();
  await locked.click();
  await page.locator('#start-full').click();
  const signup = page.getByRole('dialog', { name: 'Create an account' });
  await signup.waitFor();
  const email = 'guest@example.test';
  await signup.locator('#email').fill(email);
  await signup.locator('#password').fill('test-only-guest-password');
  await signup.locator('#auth-submit').click();
  await page.waitForURL(url => url.pathname === '/workbench'
    && url.searchParams.get('exercise') === 'python-transfers'
    && url.searchParams.get('q') === 'transfers'
    && url.searchParams.get('language') === 'Python'
    && url.searchParams.get('kind') === 'bug'
    && url.searchParams.get('difficulty') === 'Hard'
    && url.searchParams.get('mode') === 'full');
  await editor.waitFor();
  const account = await page.request.get(base + '/api/account');
  assert.equal((await account.json()).user.email, email);
  for (const id of bonusIds) {
    const response = await page.request.get(base + '/api/exercises/' + id);
    assert.equal(response.status(), 200, id);
    assert.equal((await response.json()).id, id);
  }

  await page.goto(checkoutURL);
  await editor.waitFor();
  assert.equal(await editor.inputValue(), starter);
  await page.getByRole('link', { name: 'Free account', exact: true }).click();
  await page.locator('#logout').click();
  await page.locator('#auth-form').waitFor();
  assert.equal((await (await page.request.get(base + '/api/account')).json()).user, null);
  await page.goto(checkoutURL);
  await editor.waitFor();
  assert.equal(await editor.inputValue(), draft);
};
