import { create } from 'zustand';
import type { DemoSession, UserRole } from '../types/api';

interface SessionState {
  selectedRole: UserRole | null;
  session: DemoSession | null;
  selectedDoctorId: number | null;
  selectedDoctorName: string | null;
  notificationsEnabled: boolean;
  setRole: (role: UserRole) => void;
  setSession: (session: DemoSession) => void;
  setActiveDoctor: (id: number | null, name: string | null) => void;
  setNotificationsEnabled: (enabled: boolean) => void;
  logout: () => void;
}

export const useSessionStore = create<SessionState>((set) => ({
  selectedRole: null,
  session: null,
  selectedDoctorId: null,
  selectedDoctorName: null,
  notificationsEnabled: true,

  setRole: (role) => set({ selectedRole: role }),
  setSession: (session) =>
    set({
      session,
      selectedRole: session.role,
      selectedDoctorId: session.doctor_id,
      selectedDoctorName: session.role === 'doctor' ? session.display_name : null,
    }),
  setActiveDoctor: (id, name) => set({ selectedDoctorId: id, selectedDoctorName: name }),
  setNotificationsEnabled: (enabled) => set({ notificationsEnabled: enabled }),
  logout: () =>
    set({
      session: null,
      selectedRole: null,
      selectedDoctorId: null,
      selectedDoctorName: null,
    }),
}));
