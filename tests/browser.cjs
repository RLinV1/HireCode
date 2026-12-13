const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const { mkdtemp, rm } = require('node:fs/promises');
const { tmpdir } = require('node:os');
const { join } = require('node:path');
const { setTimeout: delay } = require('node:timers/promises');
const { chromium } = require('playwright');

async function startURL(server) {
  const listening = new Promise((resolve, reject) => {
    let output = '';
    server.stdout.on('data', chunk => {
      output += chunk;
      const url = output.match(/HireCode: (http:\/\/127\.0\.0\.1:\d+)/);
      if (url) resolve(url[1]);
    });
    server.once('error', reject);
    server.once('exit', code => reject(new Error('Workbench exited before startup, code ' + code)));
  });
  const url = await Promise.race([listening, delay(10000, null, { ref: false })]);
  assert.ok(url, 'Workbench did not start');
  return url;
}

async function checkWorkbench() {
  const data = await mkdtemp(join(tmpdir(), 'repo-lab-browser-'));
  const server = spawn(process.env.PYTHON || 'python', ['-B', 'server.py', '--port', '0', '--run-trusted'], {
    cwd: join(__dirname, '..'),
    env: { ...process.env, LAB_DATA_DIR: data, REPO_LAB_PROVIDER: 'codex', LAB_STRIPE_SECRET_KEY: '' },
    stdio: ['ignore', 'pipe', 'ignore']
  });
  const closed = once(server, 'close').catch(() => {});
  let browser;
  try {
    const url = await startURL(server);
    browser = await chromium.launch({ executablePath: process.env.PW_CHROMIUM_PATH });
    const page = await browser.newPage({ viewport: { width: 1440, height: 1080 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const mockAgent = route => route.fulfill({
      json: { provider: 'codex', connected: true, message: 'Test assistant available' }
    });
    await page.route('**/api/agent', mockAgent);
    for (const check of [require('./guest.cjs'), require('./provider.cjs')]) {
      const fresh = await browser.newPage({viewport: {width: 1440, height: 1080}});
      try {
        fresh.on('pageerror', error => errors.push(error.message));
        await fresh.route('**/api/agent', mockAgent);
        await check(fresh, url);
      } finally {
        await fresh.close();
      }
    }
    await require('./landing.cjs')(page, url);
    await require('./catalog.cjs')(page, url);
    await page.goto(url + '/workbench');
    const editor = page.locator('#editor');
    await editor.waitFor();
    assert.match(await page.locator('#file-name').textContent(), /shipping/);

    await page.locator('#run').click();
    await page.waitForFunction(() => document.querySelector('#test-state').textContent === 'Failed');
    const starter = await editor.inputValue();
    const fixed = starter.replace('> FREE_SHIPPING_CENTS', '>= FREE_SHIPPING_CENTS');
    assert.notEqual(fixed, starter);
    await editor.fill(fixed);
    assert.match(await page.locator('#test-state').textContent(), /Stale/);
    await page.locator('#run').click();
    await page.waitForFunction(() => document.querySelector('#test-state').textContent === 'Passed');
    await page.reload();
    await editor.waitFor();
    assert.equal(await editor.inputValue(), fixed);
    await page.locator('#demo').click();
    assert.equal(await page.locator('#demo-panel').isVisible(), true);
    await page.locator('#practice').click();

    await page.route('**/api/exercises/*/ask', route => {
      const { activeFile, files, lastTest } = route.request().postDataJSON();
      assert.equal(files[activeFile], fixed);
      assert.equal(lastTest.status, 'passed');
      return route.fulfill({ json: {
        answer: 'This is a read-only answer.',
        citations: [{ path: activeFile, line: 1 }],
        changes: [{ path: activeFile, before: fixed, after: 'unexpected replacement' }]
      } });
    });
    await page.locator('#question').fill('Explain the shipping boundary');
    await page.locator('#ask').click();
    await page.getByText('This is a read-only answer.').waitFor();
    assert.equal(await editor.inputValue(), fixed);
    assert.equal(await page.locator('#proposal').count(), 0);

    await page.route('**/api/exercises/*/edit', route => {
      const { activeFile: path, files } = route.request().postDataJSON();
      const before = files[path];
      return route.fulfill({ json: {
        answer: 'Review this proposal.',
        citations: [{ path, line: 1 }],
        changes: [{ path, before, after: before + '\n# reviewed\n' }]
      } });
    });
    await page.locator('#assistant-mode').selectOption('edit');
    const apply = page.getByRole('button', { name: 'Apply changes', exact: true });
    await page.locator('#question').fill('Propose a change');
    await page.locator('#ask').click();
    await apply.waitFor();
    assert.equal(await editor.inputValue(), fixed);
    await apply.click();
    assert.match(await editor.inputValue(), /# reviewed/);
    await page.locator('#question').fill('Propose again');
    await page.locator('#ask').click();
    await apply.waitFor();
    const independent = (await editor.inputValue()) + '# independent edit';
    await editor.fill(independent);
    await apply.click();
    assert.match(await page.locator('#global-status').textContent(), /stale/i);
    assert.equal(await editor.inputValue(), independent);

    const documentText = '<mark data-fixture="literal">Keep this markup as text.</mark>';
    const exercise = {
      title: '<Project imported from JSON>',
      language: 'Text + Notes & Examples',
      kind: '<Review "draft">',
      readme: documentText,
      files: { 'README.md': documentText }
    };
    await page.goto(url + '/exercises?language=Python');
    const startImport = page.getByRole('link', {name: 'Import exercise', exact: true});
    await startImport.waitFor();
    let releaseCatalog;
    const catalogDelay = new Promise(resolve => { releaseCatalog = resolve; });
    const catalogRoute = '**/api/exercises';
    await page.route(catalogRoute, async route => {
      if (route.request().method() === 'GET') await catalogDelay;
      await route.continue();
    });
    await startImport.click();
    await page.locator('#import-file').waitFor();
    assert.equal(new URL(await page.locator('#browse-exercises').getAttribute('href')).searchParams.get('language'), 'Python');
    await page.locator('#import-file').setInputFiles({
      name: 'fixture.json',
      mimeType: 'application/json',
      buffer: Buffer.from(JSON.stringify(exercise))
    });
    await page.getByText(exercise.title, { exact: true }).waitFor();
    await page.locator('#import-preview summary').click();
    await page.locator('#import-preview pre').waitFor();
    assert.match(await page.locator('#import-preview pre').textContent(), /<mark data-fixture/);
    assert.equal(await page.locator('[data-fixture="literal"]').count(), 0);
    const [published] = await Promise.all([
      page.waitForResponse(response => new URL(response.url()).pathname === '/api/exercises'
        && response.request().method() === 'POST'),
      page.locator('#publish').click()
    ]);
    assert.equal(published.status(), 201, await published.text());
    const {id: revisionId} = await published.json();
    await page.waitForURL(address => address.searchParams.get('exercise') === revisionId);
    releaseCatalog();
    await page.locator('#account-link').filter({hasText: 'Free account'}).waitFor();
    await page.unroute(catalogRoute);
    const revisionURL = page.url();
    await page.goto(url + '/exercises?q=imported');
    const importedResult = page.locator('#catalog-results a').filter({hasText: exercise.title});
    await importedResult.waitFor();
    const language = page.getByLabel('Language', {exact: true});
    const kind = page.getByLabel('Task type', {exact: true});
    await language.selectOption(exercise.language);
    await kind.selectOption(exercise.kind);
    await page.waitForURL(catalogURL => catalogURL.searchParams.get('language') === exercise.language
      && catalogURL.searchParams.get('kind') === exercise.kind
      && catalogURL.searchParams.get('q') === 'imported');
    await page.reload();
    await importedResult.waitFor();
    assert.equal(await language.inputValue(), exercise.language);
    assert.equal(await kind.inputValue(), exercise.kind);
    assert.equal(await kind.locator('option:checked').textContent(), exercise.kind);
    assert.equal(await importedResult.locator('h2').textContent(), exercise.title);
    assert.equal(await importedResult.locator('h2 *').count(), 0);
    await importedResult.click();
    await page.locator('#start-full').click();
    await editor.waitFor();
    assert.equal(await editor.inputValue(), documentText);
    await page.goto(revisionURL);
    await editor.waitFor();
    assert.equal(await editor.inputValue(), documentText);
    await page.locator('#readme').click();
    assert.equal(await page.locator('#readme-content').textContent(), documentText);
    assert.equal(await page.locator('[data-fixture="literal"]').count(), 0);

    await page.setViewportSize({ width: 390, height: 844 });
    await page.getByRole('button', { name: 'Assistant', exact: true }).click();
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
    assert.equal(await page.locator('#assistant-mode').isVisible(), true);
    // Exercise the Pro controls without purchasing a subscription. The Python
    // service tests separately verify Stripe ownership and server entitlements.
    await page.setViewportSize({width: 1280, height: 900});
    await page.route('**/api/account', route => route.fulfill({json: {
      user: {email: 'checkpoint@example.test', plan: 'pro'}, billingEnabled: false, priceLabel: ''
    }}));
    let checkpoint;
    await page.route('**/api/checkpoints/*', route => {
      if (route.request().method() === 'POST') {
        const body = route.request().postDataJSON();
        assert.equal(body.expectedEmail, 'checkpoint@example.test');
        checkpoint = {files: body.files};
      }
      return route.fulfill({json: {checkpoint}});
    });
    await page.goto(url + '/?exercise=python-checkout');
    await editor.waitFor();
    await editor.fill(fixed);
    await page.locator('#save-checkpoint').click();
    await page.waitForFunction(() => document.querySelector('#global-status').textContent.includes('Checkpoint saved'));
    await editor.fill(starter);
    page.once('dialog', dialog => dialog.accept());
    await page.locator('#restore-checkpoint').click();
    await page.waitForFunction(() => document.querySelector('#global-status').textContent.includes('restored'));
    assert.equal(await editor.inputValue(), fixed);
    assert.deepEqual(errors, []);
    console.log('Browser checks passed: catalog search, themes, narrated video, captions, accounts, free tier, practice, Ask/Edit, import and mobile layout.');
  } finally {
    try {
      await browser?.close();
    } finally {
      server.kill();
      await closed;
      await rm(data, { recursive: true, force: true });
    }
  }
}

checkWorkbench().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
