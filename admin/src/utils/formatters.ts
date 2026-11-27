import { format, parseISO, isValid } from 'date-fns';

export const formatDate = (dateStr: string | undefined): string => {
  if (!dateStr) return '—';
  try {
    const date = parseISO(dateStr);
    return isValid(date) ? format(date, 'dd MMM yyyy') : '—';
  } catch {
    return '—';
  }
};

export const formatTime = (timeStr: string | undefined): string => {
  if (!timeStr) return '—';
  try {
    const [hours, minutes] = timeStr.split(':').map(Number);
    const date = new Date();
    date.setHours(hours, minutes);
    return format(date, 'hh:mm a');
  } catch {
    return timeStr;
  }
};

export const formatDateTime = (dateStr: string | undefined): string => {
  if (!dateStr) return '—';
  try {
    const date = parseISO(dateStr);
    return isValid(date) ? format(date, 'dd MMM yyyy, hh:mm a') : '—';
  } catch {
    return '—';
  }
};

export const formatAppointmentId = (id: string): string => {
  return `#${id.substring(0, 8).toUpperCase()}`;
};

export const formatMobile = (mobile: string): string => {
  if (!mobile) return '—';
  return mobile.replace(/(\d{3})(\d{3})(\d{4})/, '$1 $2 $3');
};

export const getWhatsAppLink = (mobile: string, message?: string): string => {
  const clean = mobile.replace(/\D/g, '');
  const number = clean.startsWith('91') ? clean : `91${clean}`;
  const text = message ? encodeURIComponent(message) : '';
  return `https://wa.me/${number}${text ? `?text=${text}` : ''}`;
};

export const capitalize = (str: string): string => {
  return str.charAt(0).toUpperCase() + str.slice(1).replace(/_/g, ' ');
};
