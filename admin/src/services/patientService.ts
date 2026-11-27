import api from './api';
import { Patient, PaginatedResponse } from '../types';

export const patientService = {
  getAll: async (search?: string, page = 1, size = 20): Promise<PaginatedResponse<Patient>> => {
    const params = new URLSearchParams();
    if (search) params.append('search', search);
    params.append('page', String(page));
    params.append('size', String(size));
    const response = await api.get(`/admin/patients?${params.toString()}`);
    return response.data;
  },

  getById: async (id: string): Promise<Patient> => {
    const response = await api.get(`/admin/patients/${id}`);
    return response.data;
  },

  getAppointments: async (id: string): Promise<any[]> => {
    const response = await api.get(`/admin/patients/${id}/appointments`);
    return response.data;
  },
};
