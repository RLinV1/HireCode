const {test} = require('node:test');
const assert = require('node:assert/strict');
const {logRequest} = require('../dist/logging/requestLogger');
const {createTicket} = require('../dist/routes/tickets');
test('logger keeps only documented metadata when new request fields are present', () => {
  const logs = [];
  logRequest({requestId:'r1', route:'/tickets', status:201,
    body:{text:'SYNTHETIC_PRIVATE_MARKER'}, futurePrivateField:'OTHER_PRIVATE_MARKER'}, line => logs.push(line));
  assert.deepEqual(JSON.parse(logs[0]), {requestId:'r1', route:'/tickets', status:201});
  assert.equal(logs[0].includes('PRIVATE_MARKER'), false);
});
test('route response survives log remediation', () => {
  const logs = [];
  assert.deepEqual(createTicket({requestId:'r2',body:{text:'SYNTHETIC_PRIVATE_MARKER'}}, line => logs.push(line)),
    {status:201,body:{id:1,text:'SYNTHETIC_PRIVATE_MARKER'}});
  assert.deepEqual(JSON.parse(logs[0]), {requestId:'r2',route:'/tickets',status:201});
});
