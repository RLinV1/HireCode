const assert = require('node:assert/strict');

// A fresh server and browser context are provided by browser.cjs. No billing
// credentials, model calls or persistent user accounts are needed.
module.exports = async function checkLanding(page, base) {
  await page.goto(base);
  await page.locator('#hero-title').waitFor();
  assert.match(await page.title(), /HireCode/);
  const credit = page.getByRole('link', {name: 'From the creator of HireLoop'});
  assert.equal(await credit.getAttribute('href'), 'https://github.com/RLinV1/HireLoop');
  const hasArtwork = id => {
    const canvas = document.getElementById(id);
    const pixels = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height);
    return new Uint32Array(pixels.data.buffer).some(pixel => pixel !== 0);
  };
  await page.waitForFunction(hasArtwork, 'city-board');
  await page.waitForFunction(hasArtwork, 'city-signals', {polling: 150, timeout: 5000});
  await page.getByRole('button', {name: 'Sign up', exact: true}).click();
  await page.getByRole('dialog', {name: 'Create an account'}).waitFor();
  await page.keyboard.press('Escape');
  await page.locator('#trace-button').click();
  await page.waitForFunction(() => document.querySelector('#operator').textContent.includes('='));
  await page.waitForFunction(() => /pass/i.test(document.querySelector('#result-title').textContent));

  const video = page.locator('video');
  await video.scrollIntoViewIfNeeded();
  const duration = await video.evaluate(async player => {
    await player.play();
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error('Demo produced no decoded frame')), 8000);
      player.requestVideoFrameCallback(() => { clearTimeout(timer); resolve(); });
    });
    const stream = player.captureStream();
    const hasNarration = stream.getAudioTracks().length > 0;
    for (const track of stream.getTracks()) track.stop();
    if (!hasNarration) throw new Error('Demo is missing its narration track');
    player.pause();
    return player.duration;
  });
  assert.ok(Number.isFinite(duration) && duration > 5, 'Playable, seekable demo');
  await video.evaluate(player => { player.currentTime = player.duration * 0.75; });
  await page.waitForFunction(() => {
    const player = document.querySelector('video');
    return !player.seeking && player.currentTime > player.duration * 0.7;
  });
  assert.ok(await video.evaluate(player => player.textTracks[0]?.cues?.length > 0), 'English captions loaded');

  const email = 'practice@example.test';
  const password = 'test-only-account-password';
  await page.goto(base + '/#account');
  await page.locator('#auth-switch').click();
  await page.locator('#email').fill(email);
  await page.locator('#password').fill(password);
  await page.locator('#auth-submit').click();
  await page.locator('#account-details').waitFor();
  assert.equal((await (await page.request.get(base + '/api/account')).json()).user.plan, 'free');
  await page.goto(base + '/workbench');
  await page.getByRole('link', {name:'Free account'}).waitFor({timeout:8000}).catch(async error => {
    throw new Error(error.message + ' Workbench status: ' + await page.locator('body').innerText());
  });
  assert.equal(await page.locator('#save-checkpoint').isVisible(), false);
  const denied = await page.request.post(base + '/api/checkpoints/python-checkout', {
    data: {files: {'checkout/shipping.py': 'sample'}}
  });
  assert.equal(denied.status(), 403, 'Free accounts cannot write a Pro checkpoint directly');
  await page.getByRole('link', {name:'Free account'}).click();
  await page.locator('#logout').click();
  await page.locator('#auth-form').waitFor();
  assert.equal((await (await page.request.get(base + '/api/account')).json()).user, null);
  await page.goto(base + '/#account');
  await page.locator('#email').fill(email);
  await page.locator('#password').fill(password + 'incorrect');
  await page.locator('#auth-submit').click();
  await page.waitForFunction(() => document.querySelector('#auth-status').textContent.trim().length > 0);
  await page.locator('#password').fill(password);
  await page.locator('#auth-submit').click();
  await page.locator('#account-details').waitFor();
  assert.equal((await (await page.request.get(base + '/api/account')).json()).user.email, email);
  assert.equal((await (await page.request.get(base + '/api/account')).json()).billingEnabled, false);

  await page.setViewportSize({width:390,height:844});
  await page.emulateMedia({reducedMotion:'reduce'});
  await page.goto(base);
  await page.locator('#hero-title').waitFor();
  await page.waitForFunction(hasArtwork, 'city-board');
  assert.equal(await page.evaluate(hasArtwork, 'city-signals'), false);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
  await page.locator('#trace-button').click();
  await page.waitForFunction(() => document.querySelector('#operator').textContent.includes('='));
  await page.setViewportSize({width:1440,height:1080});
  await page.emulateMedia({reducedMotion:'no-preference'});
};
