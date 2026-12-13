const assert = require("node:assert/strict");
const { test } = require("node:test");
const { buildDailyReport } = require("../dist/billing/dailyReport.js");

const day = "2026-06-08";
const previousDay = "2026-06-07";

function reading(eventId, customerId, units, utcDay = day) {
  return { eventId, customerId, units, utcDay };
}

test("returns an empty report when the requested day has no readings", () => {
  assert.deepEqual(buildDailyReport(day, []), []);
  assert.deepEqual(buildDailyReport(day, [reading("e1", "orchard", 3, previousDay)]), []);
});

test("filters to the requested day before summarizing", () => {
  const readings = [
    reading("e1", "orchard", 15, previousDay),
    reading("e1", "orchard", 2),
  ];

  assert.deepEqual(buildDailyReport(day, readings), [
    { customerId: "orchard", totalUnits: 2 },
  ]);
});

test("sums accepted readings in first customer appearance order", () => {
  const readings = [
    reading("e1", "spruce", 5),
    reading("e2", "orchard", 0),
    reading("e3", "spruce", 2),
  ];

  assert.deepEqual(buildDailyReport(day, readings), [
    { customerId: "spruce", totalUnits: 7 },
    { customerId: "orchard", totalUnits: 0 },
  ]);
});

test("uses the first delivery of an event ID across all customers", () => {
  const readings = [
    reading("e1", "spruce", 5),
    reading("e1", "spruce", 99),
    reading("e1", "willow", 99),
    reading("e2", "orchard", 2),
    reading("e3", "willow", 4),
  ];

  assert.deepEqual(buildDailyReport(day, readings), [
    { customerId: "spruce", totalUnits: 5 },
    { customerId: "orchard", totalUnits: 2 },
    { customerId: "willow", totalUnits: 4 },
  ]);
});
