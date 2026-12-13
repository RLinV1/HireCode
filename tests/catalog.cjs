const assert = require('node:assert/strict');

module.exports = async function checkCatalog(page, base) {
  await page.goto(base);
  await page.getByRole('link', {name: 'Exercises', exact: true}).first().click();
  await page.waitForURL(url => url.pathname === '/exercises');
  const input = page.locator('#exercise-search');
  const results = page.locator('#catalog-results a');
  const importLink = page.getByRole('link', {name: 'Import exercise', exact: true});
  const language = page.getByLabel('Language', {exact: true});
  const kind = page.getByLabel('Task type', {exact: true});
  const difficulty = page.getByLabel('Difficulty', {exact: true});
  const startFull = page.locator('#start-full');
  const tickets = [
    ['Python', 'bug', 'python-checkout'], ['Python', 'security', 'python-directory'],
    ['Python', 'feature', 'python-inventory'], ['TypeScript', 'bug', 'typescript-queue'],
    ['TypeScript', 'security', 'typescript-logging'], ['TypeScript', 'feature', 'typescript-usage'],
    ['Java', 'bug', 'java-bookings'], ['Java', 'security', 'java-members'], ['Java', 'feature', 'java-tickets'],
    ['Python', 'bug', 'python-transfers'], ['TypeScript', 'feature', 'typescript-search'],
    ['Java', 'bug', 'java-delivery']
  ];
  await results.first().waitFor();
  assert.equal(await results.count(), tickets.length);
  const orderedDifficulties = ['Easy', 'Medium', 'Hard'];
  assert.deepEqual(await difficulty.locator('option').allTextContents(), ['All difficulties', ...orderedDifficulties]);
  const ranked = await results.locator('.catalog-difficulty').allTextContents();
  assert.deepEqual(ranked, [...ranked].sort((a, b) => orderedDifficulties.indexOf(a) - orderedDifficulties.indexOf(b)));
  await difficulty.selectOption('Hard');
  await page.waitForURL(url => url.searchParams.get('difficulty') === 'Hard');
  await page.reload();
  await results.first().waitFor();
  assert.equal(await difficulty.inputValue(), 'Hard');
  assert.deepEqual(await results.locator('.catalog-difficulty').allTextContents(), ranked.filter(level => level === 'Hard'));
  await difficulty.selectOption('');
  for (const [lang, task, id] of tickets) {
    await language.selectOption(lang);
    await kind.selectOption(task);
    const expectedIds = tickets.filter(([language, kind]) => language === lang && kind === task)
      .map(([, , exerciseId]) => exerciseId).sort();
    const links = await results.evaluateAll(rows => rows.map(row => row.href));
    const ids = links.map(link => new URL(link).searchParams.get('exercise')).sort();
    assert.deepEqual(ids, expectedIds);
    const ticket = results.and(page.locator(`a[href$="exercise=${id}"]`));
    const title = await ticket.locator('h2').innerText();
    await ticket.click();
    await startFull.click();
    await page.locator('#editor').waitFor();
    assert.equal(await page.locator('#ticket-title').innerText(), title);
    await page.locator('#demo').click();
    await page.locator('#demo-panel').waitFor();
    await page.getByRole('link', {name: 'Browse exercises'}).click();
    await results.first().waitFor();
  }
  await page.goto(base);
  await page.locator('#landing-search').fill('TypeScript logging');
  await page.getByRole('button', {name: 'Search', exact: true}).click();
  await page.waitForURL(url => url.pathname === '/exercises' && url.searchParams.get('q') === 'TypeScript logging');
  assert.equal(await input.inputValue(), 'TypeScript logging');
  await results.first().waitFor();
  assert.equal(await results.count(), 1);
  assert.match(await results.first().getAttribute('href'), /exercise=typescript-logging$/);
  for (const [term, count] of [
    ['TypeScript', 4], ['bug fixes', 5], ['security vulnerabilities', 3], ['features', 4], ['Spring Boot', 4]
  ]) {
    await input.fill(term);
    assert.equal(await results.count(), count, term);
  }
  await input.fill('unmatched ticket title');
  await page.getByRole('heading', {name: 'No matching exercises'}).waitFor();
  assert.equal(await importLink.isVisible(), true);
  await page.locator('#clear-search').click();
  await results.first().waitFor();
  assert.equal(await results.count(), tickets.length);
  const clearFilters = page.getByRole('button', {name: 'Clear all', exact: true});
  await page.setViewportSize({width:360, height:844});
  await input.fill('checkout');
  await language.selectOption('Python');
  await kind.selectOption('feature');
  await page.getByRole('heading', {name: 'No matching exercises'}).waitFor();
  await page.goBack();
  await page.waitForURL(url => url.searchParams.get('q') === 'checkout'
    && url.searchParams.get('language') === 'Python' && !url.searchParams.has('kind'));
  await results.first().waitFor();
  assert.equal(await results.count(), 1);
  await clearFilters.click();
  await results.first().waitFor();
  assert.equal(await results.count(), tickets.length);
  assert.equal(new URL(page.url()).search, '');

  await input.fill('checkout');
  await language.selectOption('Java');
  await kind.selectOption('feature');
  await page.getByRole('heading', {name: 'No matching exercises'}).waitFor();
  await language.selectOption('Python');
  await kind.selectOption('bug');
  await results.first().waitFor();
  assert.equal(await results.count(), 1);
  const matchesCatalogURL = url => url.pathname === '/exercises'
    && url.searchParams.get('q') === 'checkout'
    && url.searchParams.get('language') === 'Python'
    && url.searchParams.get('kind') === 'bug';
  await page.waitForURL(matchesCatalogURL);
  await page.reload();
  await results.first().waitFor();
  assert.equal(await input.inputValue(), 'checkout');
  assert.equal(await language.inputValue(), 'Python');
  assert.equal(await kind.inputValue(), 'bug');
  assert.match(await results.first().getAttribute('href'), /exercise=python-checkout$/);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
  await results.first().click();
  const modeDialog = page.getByRole('dialog', {name: 'Choose a practice mode'});
  await modeDialog.waitFor();
  await page.keyboard.press('Escape');
  await modeDialog.waitFor({state: 'hidden'});
  assert.equal(await results.first().evaluate(element => element === document.activeElement), true);
  await results.first().click();
  await page.locator('#start-guide').click();
  await page.waitForURL(url => url.searchParams.get('mode') === 'guide');
  await page.locator('#editor').waitFor();
  assert.equal(await page.locator('#assistant-mode').inputValue(), 'guide');
  assert.equal(await page.locator('#demo').isVisible(), false);
  await page.goBack();
  await page.waitForURL(matchesCatalogURL);
  await results.first().waitFor();
  assert.equal(await results.count(), 1);
  assert.equal(await language.inputValue(), 'Python');
  assert.equal(await kind.inputValue(), 'bug');
  const theme = page.locator('#theme-toggle');
  assert.equal(await theme.getAttribute('aria-label'), 'Switch to light mode');
  await theme.click();
  await results.first().click();
  await startFull.click();
  await page.locator('#editor').waitFor();
  assert.equal(await page.locator('#theme-toggle').getAttribute('aria-label'), 'Switch to dark mode');
  assert.equal(await page.locator('#exercise-list').count(), 0);
  await page.getByRole('link', {name: 'Browse exercises', exact: true}).click();
  await page.waitForURL(matchesCatalogURL);
  await results.first().waitFor();
  assert.equal(await input.inputValue(), 'checkout');
  assert.equal(await language.inputValue(), 'Python');
  assert.equal(await kind.inputValue(), 'bug');
  await page.locator('#theme-toggle').click();
  await page.setViewportSize({width:1440, height:1080});

  const catalogAPI = '**/api/exercises';
  let unavailable = true;
  await page.route(catalogAPI, route => {
    if (route.request().method() === 'POST') return route.fulfill({json: {id: 'python-checkout'}});
    if (unavailable) return route.fulfill({status: 503});
    return route.fulfill({json: {exercises: []}});
  });
  try {
    await page.goto(base + '/exercises?q=checkout');
    await page.getByRole('heading', {name: 'The catalog is unavailable'}).waitFor();
    assert.equal(await importLink.isVisible(), false);
    unavailable = false;
    const retry = page.getByRole('button', {name: 'Retry', exact: true});
    await retry.click();
    await page.getByRole('heading', {name: 'No exercises available'}).waitFor();
    assert.equal(await retry.isVisible(), false);
    assert.equal(await input.inputValue(), 'checkout');
    await importLink.click();
    const chooser = page.getByLabel('Choose exercise JSON');
    await chooser.waitFor();
    assert.equal(await chooser.evaluate(element => element === document.activeElement), true);
    await chooser.setInputFiles({
      name: 'catalog-import.json',
      mimeType: 'application/json',
      buffer: Buffer.from(JSON.stringify({title: 'Catalog import', readme: 'Practice ticket', files: {'main.py': 'pass\n'}}))
    });
    await page.getByText('Catalog import', {exact: true}).waitFor();
    await page.getByText(/listed in the exercise catalog for anyone who can access this installation/i).waitFor();
    await page.getByRole('button', {name: 'Create revision link'}).click();
    await page.getByText(/revision created.*listed in the exercise catalog/i).waitFor();
  } finally {
    await page.unroute(catalogAPI);
  }
};
