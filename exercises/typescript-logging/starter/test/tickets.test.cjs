const {test} = require('node:test');
const assert = require('node:assert/strict');
const {createTicket} = require('../dist/routes/tickets');
test('ticket route returns the created ticket and emits a log', () => {
  const logs = [];
  const result = createTicket({requestId:'req-1', body:{text:'Synthetic ticket'}}, line => logs.push(line));
  assert.deepEqual(result, {status:201, body:{id:1, text:'Synthetic ticket'}});
  assert.equal(logs.length, 1);
});
