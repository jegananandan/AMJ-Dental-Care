import { useQuery } from '@tanstack/react-query';
import { appointmentService, AppointmentFilters } from '../services/appointmentService';

export const useAppointments = (filters: AppointmentFilters = {}) => {
  return useQuery({
    queryKey: ['appointments', filters],
    queryFn: () => appointmentService.getAll(filters),
    staleTime: 30000,
  });
};

export const useAppointment = (id: string) => {
  return useQuery({
    queryKey: ['appointment', id],
    queryFn: () => appointmentService.getById(id),
    enabled: !!id,
  });
};
