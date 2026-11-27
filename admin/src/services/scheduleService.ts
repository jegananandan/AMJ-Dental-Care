import api from './api';
import { ClinicSchedule, BlockedDate, DoctorAvailability } from '../types';

export const scheduleService = {
  getClinicSchedule: async (): Promise<ClinicSchedule[]> => {
    const response = await api.get('/schedules/clinic');
    return response.data;
  },

  updateClinicSchedule: async (schedules: ClinicSchedule[]): Promise<ClinicSchedule[]> => {
    const response = await api.put('/admin/schedules/clinic', { schedules });
    return response.data;
  },

  getBlockedDates: async (): Promise<BlockedDate[]> => {
    const response = await api.get('/admin/schedules/blocked-dates');
    return response.data;
  },

  addBlockedDate: async (blocked_date: string, reason?: string): Promise<BlockedDate> => {
    const response = await api.post('/admin/schedules/blocked-dates', { blocked_date, reason });
    return response.data;
  },

  removeBlockedDate: async (id: string): Promise<void> => {
    await api.delete(`/admin/schedules/blocked-dates/${id}`);
  },

  getDoctorAvailability: async (specialistId: string): Promise<DoctorAvailability[]> => {
    const response = await api.get(`/admin/specialists/${specialistId}/availability`);
    return response.data;
  },

  updateDoctorAvailability: async (specialistId: string, data: DoctorAvailability[]): Promise<void> => {
    await api.put(`/admin/specialists/${specialistId}/availability`, { availabilities: data });
  },
};
