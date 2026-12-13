# Landing page

The HireCode header links to the catalog, walkthrough and pricing. The hero credits HireLoop and links to its repository. HireCode uses HireLoop’s indigo palette, drafting lines and centered typography. The server supplies Inter and Plus Jakarta Sans from `web/fonts` along with their font licenses.

The original city illustration uses two canvas layers. The first draws the buildings and processor when the viewport or theme changes. The second sends pulses along circuit traces for 4.6 seconds on entry. Leaving the viewport stops the animation. With reduced motion enabled, the city stays still. The illustration is decorative and the HTML links, headings and buttons work independently.

Start the local server with `python -B server.py` and visit `http://127.0.0.1:8765/`. The landing page search opens `/exercises?q=…`. Clicking an available catalog result opens a choice between **Guide only** and **Ask & Edit** before the workbench loads. **Guide only** offers coaching questions. **Ask & Edit** includes Ask, Edit and the guided walkthrough. The trace preview illustrates the Python shipping fix. The [33-second walkthrough](demo.md) shows the same fix with narration and English captions.

The catalog builds its language, task type and difficulty menus from the full exercise list returned by `GET /api/exercises`. A new import can introduce a language or task type without a frontend change. The filters narrow the same keyword search. Bundled difficulty ranks are Easy, Medium and Hard. Imports without a rank appear as Unranked. Each active constraint must match for a ticket to appear. The native selects support keyboard navigation and the device’s own menu on phones.

The catalog URL stores the keyword in `q`, language in `language`, task type in `kind` and difficulty in `difficulty`. A saved link can therefore reopen the same selection even when the available tickets change. An unavailable selection yields a recoverable empty result. **Import exercise** opens the existing workbench preview with the file chooser focused. **Browse exercises** returns to the original search.

Guests can open public exercises. The catalog marks the Python transfers, TypeScript search and Java delivery tickets for sign-in. Create an account from the landing page or open `/#account` to unlock them. Exercise progress is kept in the current browser. Read the [accounts and Stripe setup](accounts.md) to configure Checkout and customer billing management. The pricing card displays the label supplied by the server. After a return from Stripe, the page checks the plan with the server before displaying Pro as active.

Run `npm run test:browser` after installing the project’s development dependencies and Playwright Chromium. The browser suite checks the trace, media playback, account flow, and narrow-screen layout.
