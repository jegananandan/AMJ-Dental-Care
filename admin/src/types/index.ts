// ============================================================
// Core Types for AMJ Dental Care Admin Dashboard
// ============================================================

export type UserRole = 'patient' | 'admin' | 'super_admin';

export type AppointmentStatus =
  | 'pending'
  | 'approved'
  | 'rejected'
  | 'rescheduled'
  | 'cancelled'
  | 'completed'
  | 'no_show';

export type NotificationType =
  | 'new_appointment'
  | 'appointment_cancelled'
  | 'whatsapp_failed'
  | 'system';

export interface Admin {
  id: string;
  user_id: string;
  full_name: string;
  email: string;
  is_super_admin: boolean;
  mobile_number?: string;
}

export interface Patient {
  id: string;
  user_id: string;
  full_name: string;
  email?: string;
  mobile_number: string;
  dob?: string;
  gender?: string;
  address?: string;
  profile_image_url?: string;
  created_at: string;
}

export interface Specialist {
  id: string;
  full_name: string;
  specialty: string;
  experience_years: number;
  description?: string;
  photo_url?: string;
  is_available: boolean;
  services?: DentalService[];
  created_at: string;
}

export interface DentalService {
  id: string;
  name: string;
  description?: string;
  image_url?: string;
  estimated_duration_minutes: number;
  price?: number;
  is_available: boolean;
  created_at: string;
}

export interface Appointment {
  id: string;
  patient_id: string;
  specialist_id?: string;
  service_id: string;
  appointment_date: string;
  appointment_time: string;
  duration_minutes: number;
  status: AppointmentStatus;
  patient_notes?: string;
  admin_notes?: string;
  rejection_reason?: string;
  rescheduled_from_id?: string;
  created_at: string;
  approved_at?: string;
  approved_by?: string;
  email_status?: 'pending' | 'sent' | 'failed' | 'skipped' | string;
  email_error?: string | null;
  patient?: Patient;
  specialist?: Specialist;
  service?: DentalService;
  whatsapp_logs?: WhatsAppLog[];
}

export interface WhatsAppLog {
  id: string;
  appointment_id: string;
  message_type: string;
  status: 'sent' | 'failed' | 'pending';
  phone_number: string;
  error_message?: string;
  sent_at?: string;
  created_at: string;
}

export interface Notification {
  id: string;
  user_id?: string;
  title: string;
  message: string;
  type: NotificationType;
  related_appointment_id?: string;
  is_read: boolean;
  created_at: string;
  appointment?: Appointment;
}

export interface ClinicSchedule {
  id: string;
  day_of_week: number; // 0=Monday..6=Sunday
  is_open: boolean;
  morning_start?: string;
  morning_end?: string;
  evening_start?: string;
  evening_end?: string;
  slot_duration_minutes: number;
}

export interface BlockedDate {
  id: string;
  blocked_date: string;
  reason?: string;
  created_by?: string;
  created_at: string;
}

export interface ClinicSettings {
  id?: string;
  clinic_name: string;
  address: string;
  phone: string;
  email: string;
  whatsapp_number?: string;
  maps_url?: string;
  emergency_contact?: string;
  logo_url?: string;
}

export interface ClinicActivity {
  id: string;
  title: string;
  description?: string;
  image_url?: string;
  activity_date?: string;
  is_published: boolean;
  created_by?: string;
  created_at: string;
}

export interface DashboardStats {
  today_appointments: number;
  pending_requests: number;
  approved_today: number;
  total_patients: number;
  recent_appointments: Appointment[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface AuthTokens {
  access_token: string;
  token_type: string;
  admin: Admin;
}

export interface DoctorAvailability {
  id: string;
  specialist_id: string;
  day_of_week: number;
  is_available: boolean;
  custom_start?: string;
  custom_end?: string;
}
