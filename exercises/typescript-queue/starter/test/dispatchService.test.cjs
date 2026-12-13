const assert = require("node:assert/strict");
const { test } = require("node:test");
const { DispatchService } = require("../dist/dispatch/dispatchService.js");

test("dispatches higher priorities first and removes claimed jobs", () => {
  const service = new DispatchService();
  service.submit({ id: "standard", priority: 1 });
  service.submit({ id: "urgent", priority: 9 });

  assert.deepEqual(service.dispatch(1), [{ id: "urgent", priority: 9 }]);
  assert.deepEqual(service.dispatch(3), [{ id: "standard", priority: 1 }]);
  assert.deepEqual(service.dispatch(1), []);
});

test("returns an empty batch when no jobs are waiting", () => {
  assert.deepEqual(new DispatchService().dispatch(3), []);
});

test("keeps arrival order within each interleaved priority group", () => {
  const service = new DispatchService();
  service.submit({ id: "standard-first", priority: 1 });
  service.submit({ id: "urgent-first", priority: 9 });
  service.submit({ id: "standard-second", priority: 1 });
  service.submit({ id: "urgent-second", priority: 9 });

  assert.deepEqual(service.dispatch(4).map((job) => job.id), [
    "urgent-first", "urgent-second", "standard-first", "standard-second",
  ]);
});

test("keeps waiting jobs ahead of new arrivals at the same priority", () => {
  const service = new DispatchService();
  service.submit({ id: "waiting", priority: 5 });
  service.submit({ id: "urgent", priority: 9 });
  assert.equal(service.dispatch(1)[0].id, "urgent");

  service.submit({ id: "new", priority: 5 });
  assert.equal(service.dispatch(1)[0].id, "waiting");
  assert.equal(service.dispatch(1)[0].id, "new");
});
