import assert from 'node:assert/strict';
import pRetry from './retry.js';
const ac = new AbortController();
const reason = new Error('already aborted');
ac.abort(reason);
let calls = 0;
await assert.rejects(pRetry(() => ++calls, {signal:ac.signal}), e => e === reason);
assert.equal(calls,0);
const error = new Error('stop');
const seen = [];
const controller = new AbortController();
let removed = 0;
const remove = controller.signal.removeEventListener.bind(controller.signal);
controller.signal.removeEventListener = (...args) => {removed++; return remove(...args)};
await assert.rejects(pRetry(() => {seen.push('run');throw error}, {
  signal:controller.signal, retries:2, minTimeout:1,
  shouldRetry:async () => false, onFailedAttempt:() => seen.push('hook')
}), e => e === error && e.attemptNumber === 1 && e.retriesLeft === 2);
await new Promise(r => setImmediate(r));
assert.deepEqual(seen,['run']);
assert.ok(removed>0);
const attempts=[];
assert.equal(await pRetry(n => {if(n===1)throw Error('again');return n},
  {retries:1,minTimeout:1,onFailedAttempt:e => attempts.push(e.attemptNumber)}),2);
assert.deepEqual(attempts,[1]);
