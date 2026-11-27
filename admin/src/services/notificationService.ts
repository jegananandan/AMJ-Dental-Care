import api from './api';
import { Notification, PaginatedResponse } from '../types';

export const notificationService = {
  getAll: async (page = 1, size = 20): Promise<PaginatedResponse<Notification>> => {
    const response = await api.get(`/admin/notifications?page=${page}&size=${size}`);
    return response.data;
  },

  markAsRead: async (id: string): Promise<void> => {
    await api.patch(`/admin/notifications/${id}/read`);
  },

  markAllRead: async (): Promise<void> => {
    await api.patch('/admin/notifications/read-all');
  },

  retryWhatsApp: async (appointmentId: string): Promise<void> => {
    await api.post(`/admin/appointments/${appointmentId}/retry-notification`);
  },

  getUnreadCount: async (): Promise<number> => {
    const response = await api.get('/admin/notifications/unread-count');
    return response.data.count;
  },
};
