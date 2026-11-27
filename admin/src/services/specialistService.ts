import api from './api';
import { Specialist } from '../types';

export const specialistService = {
  getAll: async (): Promise<Specialist[]> => {
    const response = await api.get('/specialists');
    return response.data;
  },

  getById: async (id: string): Promise<Specialist> => {
    const response = await api.get(`/specialists/${id}`);
    return response.data;
  },

  create: async (data: Partial<Specialist> & { service_ids?: string[] }): Promise<Specialist> => {
    const response = await api.post('/admin/specialists', data);
    return response.data;
  },

  update: async (id: string, data: Partial<Specialist> & { service_ids?: string[] }): Promise<Specialist> => {
    const response = await api.put(`/admin/specialists/${id}`, data);
    return response.data;
  },

  toggleAvailability: async (id: string): Promise<Specialist> => {
    const response = await api.patch(`/admin/specialists/${id}/toggle-availability`);
    return response.data;
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/admin/specialists/${id}`);
  },
};
