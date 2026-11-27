import api from './api';
import { DentalService } from '../types';

export const serviceService = {
  getAll: async (): Promise<DentalService[]> => {
    const response = await api.get('/services');
    return response.data;
  },

  getById: async (id: string): Promise<DentalService> => {
    const response = await api.get(`/services/${id}`);
    return response.data;
  },

  create: async (data: Partial<DentalService>): Promise<DentalService> => {
    const response = await api.post('/admin/services', data);
    return response.data;
  },

  update: async (id: string, data: Partial<DentalService>): Promise<DentalService> => {
    const response = await api.put(`/admin/services/${id}`, data);
    return response.data;
  },

  toggleAvailability: async (id: string): Promise<DentalService> => {
    const response = await api.patch(`/admin/services/${id}/toggle-availability`);
    return response.data;
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/admin/services/${id}`);
  },
};
