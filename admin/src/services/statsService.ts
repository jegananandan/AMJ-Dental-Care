import api from './api';
import { DashboardStats } from '../types';

export const statsService = {
  getDashboard: async (): Promise<DashboardStats> => {
    const response = await api.get('/admin/stats/dashboard');
    return response.data;
  },
};
