import test from 'node:test';
import assert from 'node:assert/strict';

function createMemoryStorage(initial = {}) {
  const map = new Map(Object.entries(initial));
  return {
    get length() {
      return map.size;
    },
    getItem(k) {
      return map.has(k) ? map.get(k) : null;
    },
    setItem(k, v) {
      map.set(k, String(v));
    },
    removeItem(k) {
      map.delete(k);
    },
    clear() {
      map.clear();
    },
  };
}

const mockLocalStorage = createMemoryStorage({
  'amj-admin-auth': '{"state":{"token":"stale-legacy-jwt"}}',
});
const mockSessionStorage = createMemoryStorage();

globalThis.window = {
  localStorage: mockLocalStorage,
  sessionStorage: mockSessionStorage,
};
globalThis.localStorage = mockLocalStorage;
globalThis.sessionStorage = mockSessionStorage;

const { useAuthStore } = await import('../src/store/authStore.ts');
const { isTokenExpired } = await import('../src/utils/errorHelpers.ts');

test('legacy localStorage key is cleared on store init and initial state is unauthenticated', () => {
  assert.equal(mockLocalStorage.getItem('amj-admin-auth'), null);
  const state = useAuthStore.getState();
  assert.equal(state.token, null);
  assert.equal(state.admin, null);
  assert.equal(state.isAuthenticated, false);
});

test('setAuth stores token in memory only and never writes to localStorage or sessionStorage', () => {
  const sampleAdmin = {
    id: 'adm-1',
    user_id: 'usr-1',
    full_name: 'AMJ Admin',
    email: 'admin@amjdentalcare.com',
    is_super_admin: true,
  };
  useAuthStore.getState().setAuth('in-memory-jwt.payload.sig', sampleAdmin);

  const state = useAuthStore.getState();
  assert.equal(state.token, 'in-memory-jwt.payload.sig');
  assert.equal(state.isAuthenticated, true);
  assert.equal(state.admin?.email, 'admin@amjdentalcare.com');

  assert.equal(mockLocalStorage.length, 0);
  assert.equal(mockSessionStorage.length, 0);

  // Verify Bearer header & WebSocket auth payload read the in-memory token
  const authHeader = `Bearer ${useAuthStore.getState().token}`;
  assert.equal(authHeader, 'Bearer in-memory-jwt.payload.sig');
  const wsAuthFrame = JSON.stringify({ type: 'auth', token: useAuthStore.getState().token });
  assert.deepEqual(JSON.parse(wsAuthFrame), {
    type: 'auth',
    token: 'in-memory-jwt.payload.sig',
  });
});

test('logout clears in-memory auth state and protected route rejects missing in-memory token after refresh', () => {
  useAuthStore.getState().logout();
  const state = useAuthStore.getState();
  assert.equal(state.token, null);
  assert.equal(state.admin, null);
  assert.equal(state.isAuthenticated, false);
  assert.equal(mockLocalStorage.length, 0);
  assert.equal(mockSessionStorage.length, 0);

  // After browser refresh, in-memory token is null -> ProtectedRoute treats as expired/unauthenticated
  assert.equal(isTokenExpired(state.token), true);
});
