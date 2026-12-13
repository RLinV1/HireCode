const assert = require("node:assert/strict");
const { test } = require("node:test");
const { searchCatalog } = require("../dist/catalog/searchCatalog.js");

const catalog = [
  { id: "z1", name: "Solar Lantern", category: "Outdoor Lighting" },
  { id: "m2", name: "Camping Lantern", category: "Camping Gear" },
  { id: "b3", name: "Solar Wall Light", category: "Outdoor Lighting" },
  { id: "a4", name: "Rechargeable Lantern", category: "Outdoor Lighting" },
];

function matchingIds(query) {
  return searchCatalog(catalog, query).map((product) => product.id);
}

test("returns all products in catalog order for empty and blank queries", () => {
  assert.deepEqual(searchCatalog(catalog, ""), catalog);
  assert.deepEqual(searchCatalog(catalog, " \t\n "), catalog);
});

test("matches a single case-insensitive substring in either field", () => {
  assert.deepEqual(matchingIds(" LaNt "), ["z1", "m2", "a4"]);
  assert.deepEqual(matchingIds("LIGHTING"), ["z1", "b3", "a4"]);
});

test("returns no products when there are no matches or the catalog is empty", () => {
  assert.deepEqual(matchingIds("wrench"), []);
  assert.deepEqual(searchCatalog([], "lantern"), []);
});

test("matches every term across fields and keeps catalog order", () => {
  assert.deepEqual(matchingIds("OuTdOoR LANTERN"), ["z1", "a4"]);
});

test("matches terms in any order with mixed whitespace", () => {
  assert.deepEqual(matchingIds("  LIGHT\tWALL\nsolar  "), ["b3"]);
});

test("does not allow a term to span a field boundary", () => {
  assert.deepEqual(matchingIds("lanternoutdoor"), []);
});
