export interface ApiErrorLike {
  code?: string;
  message?: string;
  config?: {
    url?: string;
  };
  response?: {
    status?: number;
    data?: {
      detail?: string;
    };
  };
}

/**
 * Determine whether a 401 response should trigger session logout and login redirect.
 * Failed login attempts themselves return 401 and must keep the user on /login.
 */
export function shouldRedirectOn401(requestUrl?: string): boolean {
  if (!requestUrl) return true;
  return !requestUrl.includes('/auth/admin/login');
}

/**
 * Produce a clear, user-facing login error message distinguishing invalid credentials
 * from timeouts, network/CORS errors, and 5xx server failures.
 */
export function getLoginErrorMessage(err: unknown): string {
  const e = (err || {}) as ApiErrorLike;
  const msgLower = (e.message || '').toLowerCase();

  if (e.code === 'ECONNABORTED' || msgLower.includes('timeout')) {
    return 'Request timed out. The server may be waking up—please try again.';
  }

  if (!e.response) {
    return 'Network or CORS error. Unable to reach the server—please check your connection.';
  }

  const status = e.response.status ?? 0;
  if (status === 401 || status === 403) {
    return e.response.data?.detail || 'Invalid email or password.';
  }

  if (status >= 500) {
    return 'Server error (5xx). Please try again in a moment.';
  }

  return e.response.data?.detail || 'Unable to sign in. Please try again.';
}

/**
 * Check whether a JWT access token is malformed or expired.
 */
export function isTokenExpired(token: string | null | undefined, nowMs: number = Date.now()): boolean {
  if (!token) return true;
  try {
    const parts = token.split('.');
    if (parts.length !== 3) return true;
    const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/');
    const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), '=');
    const json = atob(padded);
    const payload = JSON.parse(json) as { exp?: number };
    if (typeof payload.exp !== 'number') return true;
    return payload.exp * 1000 <= nowMs;
  } catch {
    return true;
  }
}
