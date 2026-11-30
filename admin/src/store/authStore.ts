import { create } from 'zustand';
import type { Admin } from '../types';

interface AuthState {
  token: string | null;
  admin: Admin | null;
  isAuthenticated: boolean;
  setAuth: (token: string, admin: Admin) => void;
  logout: () => void;
}

const LEGACY_AUTH_STORAGE_KEY = 'amj-admin-auth';

function clearLegacyPersistedAuth(): void {
  try {
    if (typeof window !== 'undefined' && window.localStorage) {
      window.localStorage.removeItem(LEGACY_AUTH_STORAGE_KEY);
    }
  } catch {
    // ignore storage access errors
  }
}

clearLegacyPersistedAuth();

export const useAuthStore = create<AuthState>()((set) => ({
  token: null,
  admin: null,
  isAuthenticated: false,
  setAuth: (token, admin) =>
    set({ token, admin, isAuthenticated: true }),
  logout: () => {
    clearLegacyPersistedAuth();
    set({ token: null, admin: null, isAuthenticated: false });
  },
}));
