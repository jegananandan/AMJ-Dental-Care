import { create } from 'zustand';
import api from '../services/api';
import { UserMe } from '../types';
import { clearTokens, getAccessToken, saveTokens } from '../utils/storage';

interface AuthState {
  token: string | null;
  user: UserMe | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  bootstrap: () => Promise<void>;
  setTokensAndLoadUser: (access: string, refresh: string) => Promise<void>;
  refreshUser: () => Promise<void>;
  logout: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  token: null,
  user: null,
  isLoading: true,
  isAuthenticated: false,

  bootstrap: async () => {
    try {
      const token = await getAccessToken();
      if (!token) {
        set({ token: null, user: null, isAuthenticated: false, isLoading: false });
        return;
      }
      const res = await api.get<UserMe>('/patients/me');
      set({ token, user: res.data, isAuthenticated: true, isLoading: false });
    } catch {
      await clearTokens();
      set({ token: null, user: null, isAuthenticated: false, isLoading: false });
    }
  },

  setTokensAndLoadUser: async (access: string, refresh: string) => {
    await saveTokens(access, refresh);
    const res = await api.get<UserMe>('/patients/me');
    set({ token: access, user: res.data, isAuthenticated: true, isLoading: false });
  },

  refreshUser: async () => {
    const res = await api.get<UserMe>('/patients/me');
    set({ user: res.data });
  },

  logout: async () => {
    try {
      await api.post('/auth/logout', {});
    } catch {
      // ignore
    }
    await clearTokens();
    set({ token: null, user: null, isAuthenticated: false });
  },
}));
