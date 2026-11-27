import api from './api';
import { AuthTokens } from '../types';

export const authService = {
  login: async (email: string, password: string): Promise<AuthTokens> => {
    const response = await api.post('/auth/admin/login', { email, password });
    return response.data;
  },

  logout: async (): Promise<void> => {
    await api.post('/auth/logout');
  },

  getMe: async () => {
    const response = await api.get('/auth/admin/me');
    return response.data;
  },
};
