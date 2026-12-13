import { create } from 'zustand';
import type {
  AvailabilitySlot,
  BookingCategory,
  BookingServiceItem,
  BookingStaffMember,
  CreatedAppointment,
} from '../types/api';

interface BookingState {
  selectedCategory: BookingCategory | null;
  selectedService: BookingServiceItem | null;
  selectedDoctor: BookingStaffMember | null;
  selectedDate: string | null;
  selectedSlot: AvailabilitySlot | null;
  lastCreatedAppointment: CreatedAppointment | null;

  setCategory: (category: BookingCategory | null) => void;
  setService: (service: BookingServiceItem) => void;
  setDoctor: (doctor: BookingStaffMember) => void;
  setDate: (date: string) => void;
  setSlot: (slot: AvailabilitySlot) => void;
  setLastCreatedAppointment: (appointment: CreatedAppointment | null) => void;
  reset: () => void;
}

export const useBookingStore = create<BookingState>((set) => ({
  selectedCategory: null,
  selectedService: null,
  selectedDoctor: null,
  selectedDate: null,
  selectedSlot: null,
  lastCreatedAppointment: null,

  setCategory: (category) =>
    set({
      selectedCategory: category,
      selectedService: null,
      selectedDoctor: null,
      selectedDate: null,
      selectedSlot: null,
    }),

  setService: (service) =>
    set({
      selectedService: service,
      selectedDoctor: null,
      selectedDate: null,
      selectedSlot: null,
    }),

  setDoctor: (doctor) =>
    set({
      selectedDoctor: doctor,
      selectedDate: null,
      selectedSlot: null,
    }),

  setDate: (date) =>
    set({
      selectedDate: date,
      selectedSlot: null,
    }),

  setSlot: (slot) => set({ selectedSlot: slot }),
  setLastCreatedAppointment: (appointment) => set({ lastCreatedAppointment: appointment }),

  reset: () =>
    set({
      selectedCategory: null,
      selectedService: null,
      selectedDoctor: null,
      selectedDate: null,
      selectedSlot: null,
    }),
}));
