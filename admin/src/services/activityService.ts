import api from './api';
import { ClinicActivity } from '../types';

export const activityService = {
  getAll: async (): Promise<ClinicActivity[]> => {
    const response = await api.get('/activities');
    return response.data;
  },

  getById: async (id: string): Promise<ClinicActivity> => {
    const response = await api.get(`/activities/${id}`);
    return response.data;
  },

  create: async (data: Partial<ClinicActivity>): Promise<ClinicActivity> => {
    const response = await api.post('/admin/activities', data);
    return response.data;
  },

  update: async (id: string, data: Partial<ClinicActivity>): Promise<ClinicActivity> => {
    const response = await api.put(`/admin/activities/${id}`, data);
    return response.data;
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/admin/activities/${id}`);
  },
};
