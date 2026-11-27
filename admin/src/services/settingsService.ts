import api from './api';
import { ClinicSettings } from '../types';

export const settingsService = {
  get: async (): Promise<ClinicSettings> => {
    const response = await api.get('/settings/clinic');
    return response.data;
  },

  update: async (data: ClinicSettings): Promise<ClinicSettings> => {
    const response = await api.put('/admin/settings/clinic', data);
    return response.data;
  },
};
