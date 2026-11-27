import { create } from 'zustand';
import { DentalService, Specialist } from '../types';

export interface PatientBookingDetails {
  fullName: string;
  dob: string; // YYYY-MM-DD
  age: number | null;
  gender: string;
  mobile: string;
  notes: string;
}

interface BookingState {
  service: DentalService | null;
  specialist: Specialist | null;
  appointmentDate: string | null;
  appointmentTime: string | null;
  patientFullName: string;
  patientDob: string;
  patientAge: number | null;
  patientGender: string;
  patientMobile: string;
  patientNotes: string;
  setService: (s: DentalService) => void;
  setSpecialist: (s: Specialist | null) => void;
  setDate: (d: string) => void;
  setTime: (t: string) => void;
  setPatientDetails: (details: PatientBookingDetails) => void;
  setNotes: (n: string) => void;
  reset: () => void;
}

export const useBookingStore = create<BookingState>((set) => ({
  service: null,
  specialist: null,
  appointmentDate: null,
  appointmentTime: null,
  patientFullName: '',
  patientDob: '',
  patientAge: null,
  patientGender: '',
  patientMobile: '',
  patientNotes: '',
  setService: (service) => set({ service }),
  setSpecialist: (specialist) => set({ specialist }),
  setDate: (appointmentDate) => set({ appointmentDate, appointmentTime: null }),
  setTime: (appointmentTime) => set({ appointmentTime }),
  setPatientDetails: (d) =>
    set({
      patientFullName: d.fullName,
      patientDob: d.dob,
      patientAge: d.age,
      patientGender: d.gender,
      patientMobile: d.mobile,
      patientNotes: d.notes,
    }),
  setNotes: (patientNotes) => set({ patientNotes }),
  reset: () =>
    set({
      service: null,
      specialist: null,
      appointmentDate: null,
      appointmentTime: null,
      patientFullName: '',
      patientDob: '',
      patientAge: null,
      patientGender: '',
      patientMobile: '',
      patientNotes: '',
    }),
}));
