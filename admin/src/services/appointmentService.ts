import api from './api';
import { Appointment, PaginatedResponse } from '../types';

export interface AppointmentFilters {
  search?: string;
  date?: string;
  status?: string;
  specialist_id?: string;
  page?: number;
  size?: number;
}

export const appointmentService = {
  getAll: async (filters: AppointmentFilters = {}): Promise<PaginatedResponse<Appointment>> => {
    const params = new URLSearchParams();
    if (filters.search) params.append('search', filters.search);
    if (filters.date) params.append('date', filters.date);
    if (filters.status) params.append('status', filters.status);
    if (filters.specialist_id) params.append('specialist_id', filters.specialist_id);
    params.append('page', String(filters.page || 1));
    params.append('size', String(filters.size || 20));
    const response = await api.get(`/admin/appointments?${params.toString()}`);
    return response.data;
  },

  getById: async (id: string): Promise<Appointment> => {
    const response = await api.get(`/admin/appointments/${id}`);
    return response.data;
  },

  approve: async (id: string, specialist_id?: string, admin_notes?: string): Promise<Appointment> => {
    const response = await api.post(`/admin/appointments/${id}/approve`, {
      specialist_id,
      admin_notes,
    });
    return response.data;
  },

  reject: async (id: string, reason?: string): Promise<Appointment> => {
    const response = await api.post(`/admin/appointments/${id}/reject`, { reason });
    return response.data;
  },

  reschedule: async (id: string, new_date: string, new_time: string, reason?: string): Promise<Appointment> => {
    const response = await api.post(`/admin/appointments/${id}/reschedule`, {
      new_date,
      new_time,
      reason,
    });
    return response.data;
  },

  retryNotification: async (id: string): Promise<void> => {
    await api.post(`/admin/appointments/${id}/retry-notification`);
  },

  resendConfirmationEmail: async (
    id: string
  ): Promise<{ message: string; success: boolean; email_status: string }> => {
    const response = await api.post(`/admin/appointments/${id}/resend-confirmation-email`);
    return response.data;
  },

  complete: async (id: string): Promise<void> => {
    await api.post(`/admin/appointments/${id}/complete`);
  },

  noShow: async (id: string): Promise<void> => {
    await api.post(`/admin/appointments/${id}/no-show`);
  },

  cancel: async (id: string): Promise<void> => {
    await api.post(`/admin/appointments/${id}/cancel`);
  },
};
