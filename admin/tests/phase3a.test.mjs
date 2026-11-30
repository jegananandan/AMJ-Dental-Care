import test from 'node:test';
import assert from 'node:assert/strict';
import {
  getLoginErrorMessage,
  isTokenExpired,
  shouldRedirectOn401,
} from '../src/utils/errorHelpers.ts';

function makeJwt(expSeconds) {
  const header = Buffer.from(JSON.stringify({ alg: 'HS256', typ: 'JWT' })).toString('base64url');
  const payload = Buffer.from(JSON.stringify({ sub: 'admin-1', exp: expSeconds })).toString('base64url');
  return `${header}.${payload}.sig`;
}

test('shouldRedirectOn401 keeps user on login page for failed /auth/admin/login', () => {
  assert.equal(shouldRedirectOn401('/auth/admin/login'), false);
  assert.equal(shouldRedirectOn401('/admin/appointments'), true);
  assert.equal(shouldRedirectOn401(undefined), true);
});

test('getLoginErrorMessage distinguishes 401, network/CORS, timeout, and 5xx', () => {
  assert.equal(
    getLoginErrorMessage({ response: { status: 401, data: { detail: 'Invalid email or password' } } }),
    'Invalid email or password'
  );
  assert.match(
    getLoginErrorMessage({ code: 'ECONNABORTED', message: 'timeout of 20000ms exceeded' }),
    /timed out/i
  );
  assert.match(
    getLoginErrorMessage({ message: 'Network Error' }),
    /network or cors error/i
  );
  assert.match(
    getLoginErrorMessage({ response: { status: 502, data: {} } }),
    /server error/i
  );
});

test('isTokenExpired detects expired, valid, and malformed JWT tokens', () => {
  const nowMs = 1_800_000_000_000;
  const pastExp = Math.floor(nowMs / 1000) - 60;
  const futureExp = Math.floor(nowMs / 1000) + 300;

  assert.equal(isTokenExpired(makeJwt(pastExp), nowMs), true);
  assert.equal(isTokenExpired(makeJwt(futureExp), nowMs), false);
  assert.equal(isTokenExpired('not-a-jwt', nowMs), true);
  assert.equal(isTokenExpired(null, nowMs), true);
});
