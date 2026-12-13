# Warehouse dispatch service

Packing stations submit jobs to the dispatch service. Each dispatch call claims up to the given capacity from the pending queue. Larger priority numbers are dispatched first. Among jobs at the same priority, dispatch the one that was submitted first. This applies across dispatch calls and when higher-priority jobs arrive between tied jobs.

A warehouse reported that newer jobs jump ahead of older jobs in the same priority group. Reproduce it through `DispatchService` and fix the ordering in the shared queue. Claimed jobs must still be removed and dispatch must still return an empty list when nothing is pending.

Use TypeScript 5.7 and Node 20 or later. Install dependencies with `npm install --ignore-scripts --no-audit --no-fund`, then run `npm test`. The starter compiles and intentionally fails the arrival-order tests.
