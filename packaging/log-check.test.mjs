import assert from 'node:assert/strict';
import {logProblems} from './log-check.mjs';
const gpu='GPU: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)   <- software rendering: it works, but slowly';
assert.deepEqual(logProblems(gpu),[]);
for(const s of ['[pageerror] failed','[page] error shader compilation','ERROR: shader failed','WebGL: INVALID_OPERATION','[pageerror] SwiftShader driver error','GPU: SwiftShader ERROR'])assert.equal(logProblems(s).length,1,s);
assert.deepEqual(logProblems(gpu+'\n[pageerror] actual failure'),['[pageerror] actual failure']);
console.log('LOG CHECK PASS');
