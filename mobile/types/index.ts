export type AppointmentStatus =
  | 'pending'
  | 'approved'
  | 'rejected'
  | 'rescheduled'
  | 'cancelled'
  | 'completed'
  | 'no_show';

export interface PatientProfile {
  id: string;
  user_id: string;
  full_name?: string | null;
  email?: string | null;
  dob?: string | null;
  gender?: string | null;
  address?: string | null;
  profile_image_url?: string | null;
}

export interface UserMe {
  id: string;
  mobile_number: string;
  country_code: string;
  role: string;
  is_verified: boolean;
  profile: PatientProfile;
}

export interface DentalService {
  id: string;
  name: string;
  description?: string | null;
  image_url?: string | null;
  estimated_duration_minutes: number;
  price?: number | null;
  is_available: boolean;
}

export interface Specialist {
  id: string;
  full_name: string;
  specialty: string;
  experience_years: number;
  description?: string | null;
  photo_url?: string | null;
  is_available: boolean;
}

export interface Appointment {
  id: string;
  patient_id: string;
  specialist_id?: string | null;
  service_id: string;
  appointment_date: string;
  appointment_time: string;
  duration_minutes: number;
  status: AppointmentStatus;
  patient_notes?: string | null;
  admin_notes?: string | null;
  rejection_reason?: string | null;
  created_at: string;
  specialist_name?: string | null;
  service_name?: string | null;
  patient_name?: string | null;
}

export interface TimeSlot {
  time: string;
  is_available: boolean;
}

export interface ClinicSchedule {
  id: string;
  day_of_week: number;
  is_open: boolean;
  morning_start?: string | null;
  morning_end?: string | null;
  evening_start?: string | null;
  evening_end?: string | null;
  slot_duration_minutes: number;
}

export interface ClinicActivity {
  id: string;
  title: string;
  description?: string | null;
  image_url?: string | null;
  activity_date?: string | null;
  is_published: boolean;
}

export interface ClinicSettings {
  clinic_name: string;
  address?: string | null;
  phone?: string | null;
  whatsapp_number?: string | null;
  email?: string | null;
  google_maps_url?: string | null;
  emergency_contact?: string | null;
  timezone: string;
}

export interface NotificationItem {
  id: string;
  user_id: string;
  title: string;
  message: string;
  type: string;
  related_appointment_id?: string | null;
  is_read: boolean;
  created_at: string;
}
