import { z } from 'zod';

export const loginSchema = z.object({
  email: z.string().email('Invalid email address'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
});

export const specialistSchema = z.object({
  full_name: z.string().min(2, 'Name is required'),
  specialty: z.string().min(1, 'Specialty is required'),
  experience_years: z.number().min(0).max(50),
  description: z.string().optional(),
  photo_url: z.string().url('Invalid URL').optional().or(z.literal('')),
  is_available: z.boolean().default(true),
  service_ids: z.array(z.string()).optional(),
});

export const serviceSchema = z.object({
  name: z.string().min(2, 'Name is required'),
  description: z.string().optional(),
  image_url: z.string().url('Invalid URL').optional().or(z.literal('')),
  estimated_duration_minutes: z.number().min(5).max(300),
  price: z.number().min(0).optional(),
  is_available: z.boolean().default(true),
});

export const activitySchema = z.object({
  title: z.string().min(2, 'Title is required'),
  description: z.string().optional(),
  image_url: z.string().url('Invalid URL').optional().or(z.literal('')),
  activity_date: z.string().optional(),
  is_published: z.boolean().default(false),
});

export const settingsSchema = z.object({
  clinic_name: z.string().min(2, 'Clinic name is required'),
  address: z.string().min(5, 'Address is required'),
  phone: z.string().min(10, 'Phone is required'),
  email: z.string().email('Invalid email'),
  whatsapp_number: z.string().optional(),
  maps_url: z.string().url('Invalid URL').optional().or(z.literal('')),
  emergency_contact: z.string().optional(),
});

export const rescheduleSchema = z.object({
  new_date: z.string().min(1, 'Date is required'),
  new_time: z.string().min(1, 'Time is required'),
  reason: z.string().optional(),
});

export const rejectSchema = z.object({
  reason: z.string().optional(),
});

export const blockedDateSchema = z.object({
  blocked_date: z.string().min(1, 'Date is required'),
  reason: z.string().optional(),
});

export type LoginInput = z.infer<typeof loginSchema>;
export type SpecialistInput = z.infer<typeof specialistSchema>;
export type ServiceInput = z.infer<typeof serviceSchema>;
export type ActivityInput = z.infer<typeof activitySchema>;
export type SettingsInput = z.infer<typeof settingsSchema>;
export type RescheduleInput = z.infer<typeof rescheduleSchema>;
export type RejectInput = z.infer<typeof rejectSchema>;
export type BlockedDateInput = z.infer<typeof blockedDateSchema>;
