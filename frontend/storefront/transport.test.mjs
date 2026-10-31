import test from 'node:test';
import assert from 'node:assert/strict';
import {submitEvent} from './transport.mjs';

const event = {event_id: 'retry-01', status: 'failed'};
test('POSTs failed payments and preserves the ID on retries', async t => {
  const sent = [];
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    assert.equal(url, '/api/v1/events');
    assert.equal(options.method, 'POST');
    sent.push(JSON.parse(options.body));
    return new Response(JSON.stringify({accepted: true, event_id: event.event_id, mode: 'api'}));
  });
  for (let i=0; i<2; i++) assert.equal((await submitEvent(event)).accepted, true);
  assert.deepEqual(sent, [event, event]);
});
test('rejects HTTP errors, malformed receipts and network failures', async t => {
  const mock = t.mock.method(globalThis, 'fetch');
  for (const response of [new Response('{}', {status: 503}), new Response('bad-json'),
    new Response(JSON.stringify({accepted:true, event_id:'wrong', mode:'api'})),
    new Response(JSON.stringify({accepted:true, event_id:event.event_id, mode:'mock'})),
    new Response(JSON.stringify({accepted:'true', event_id:event.event_id, mode:'api'}))]) {
    mock.mock.mockImplementation(async () => response);
    await assert.rejects(submitEvent(event));
  }
  mock.mock.mockImplementation(async () => {throw new TypeError('Network failure');});
  await assert.rejects(submitEvent(event));
});
test('aborts a hung request at the configured timeout', async t => {
  t.mock.timers.enable({apis:['setTimeout']});
  t.mock.method(globalThis, 'fetch', (url, {signal}) => new Promise((resolve, reject) => {
    signal.addEventListener('abort', () => reject(new Error('aborted')), {once:true});
  }));
  const pending = assert.rejects(submitEvent(event), /aborted/);
  t.mock.timers.tick(5000);
  await pending;
});
