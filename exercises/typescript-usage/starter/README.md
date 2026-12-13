# Metered billing report

The billing service accepts a stream of usage readings. `buildDailyReport` already selects events for the requested UTC day. The summary currently emits a row for every reading, so billing cannot use it as a per-customer total.

Update `summarizeUsage` to produce one row per customer, with `totalUnits` equal to the sum of their accepted readings. The event ID identifies a reading across all customers in the report. If an ID appears more than once, use its first occurrence in the filtered event list and ignore later ones, even if the customer or units differ. Return rows in the order customers first appear among accepted readings. Include customers whose accepted readings total zero. Empty input produces an empty array.

Use TypeScript 5.7 and Node 20 or later. Install dependencies with `npm install --ignore-scripts --no-audit --no-fund`, then run `npm test`. The starter compiles and intentionally fails the aggregation and duplicate-delivery tests.
