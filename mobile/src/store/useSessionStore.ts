import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';
import { create } from 'zustand';
import type { DemoSession, UserRole } from '../types/api';
import { queryClient } from '../services/queryClient';
import { useBranchStore } from './useBranchStore';

// Wipes every in-memory trace of the previous user (server-state cache, branch & booking selections).
function clearUserScopedState(): void {
  queryClient.clear();
  useBranchStore.getState().clearBranch();
}

const SESSION_KEY = 'mydoc_secure_session_v1';
const NOTIFICATIONS_KEY = 'mydoc_local_notifications_enabled_v1';

async function secureSet(key: string, value: string): Promise<void> {
  if (Platform.OS === 'web') return;
  try {
    await SecureStore.setItemAsync(key, value);
  } catch {
    // Graceful degradation if SecureStore is unavailable on a simulator/device
  }
}

async function secureGet(key: string): Promise<string | null> {
  if (Platform.OS === 'web') return null;
  try {
    return await SecureStore.getItemAsync(key);
  } catch {
    return null;
  }
}

async function secureDelete(key: string): Promise<void> {
  if (Platform.OS === 'web') return;
  try {
    await SecureStore.deleteItemAsync(key);
  } catch {
    // Ignore cleanup errors
  }
}

interface SessionState {
  isHydrated: boolean;
  selectedRole: UserRole | null;
  session: DemoSession | null;
  selectedDoctorId: number | null;
  selectedDoctorName: string | null;
  notificationsEnabled: boolean;
  setRole: (role: UserRole) => void;
  setSession: (session: DemoSession) => void;
  setActiveDoctor: (id: number | null, name: string | null) => void;
  setNotificationsEnabled: (enabled: boolean) => void;
  hydrateSession: (
    validator: (token: string) => Promise<{
      role: UserRole;
      display_name: string;
      phone_masked: string;
      patient_id: number | null;
      doctor_id: number | null;
      allowed_branch_ids: number[];
      demo_mode: boolean;
    }>,
  ) => Promise<void>;
  logout: () => void;
}

export const useSessionStore = create<SessionState>((set) => ({
  isHydrated: false,
  selectedRole: null,
  session: null,
  selectedDoctorId: null,
  selectedDoctorName: null,
  notificationsEnabled: false,

  setRole: (role) => set({ selectedRole: role }),

  setSession: (session) => {
    clearUserScopedState();
    void secureSet(SESSION_KEY, JSON.stringify(session));
    set({
      session,
      selectedRole: session.role,
      selectedDoctorId: session.doctor_id,
      selectedDoctorName: session.role === 'doctor' ? session.display_name : null,
      isHydrated: true,
    });
  },

  setActiveDoctor: (id, name) => set({ selectedDoctorId: id, selectedDoctorName: name }),

  setNotificationsEnabled: (enabled) => {
    void secureSet(NOTIFICATIONS_KEY, enabled ? '1' : '0');
    set({ notificationsEnabled: enabled });
  },

  hydrateSession: async (validator) => {
    const notifPref = await secureGet(NOTIFICATIONS_KEY);
    const notifEnabled = notifPref === '1';

    const rawSession = await secureGet(SESSION_KEY);
    if (!rawSession) {
      set({
        session: null,
        selectedRole: null,
        notificationsEnabled: notifEnabled,
        isHydrated: true,
      });
      return;
    }

    let parsed: DemoSession | null = null;
    try {
      parsed = JSON.parse(rawSession) as DemoSession;
    } catch {
      await secureDelete(SESSION_KEY);
      set({ session: null, selectedRole: null, notificationsEnabled: notifEnabled, isHydrated: true });
      return;
    }

    if (!parsed?.session_token) {
      await secureDelete(SESSION_KEY);
      set({ session: null, selectedRole: null, notificationsEnabled: notifEnabled, isHydrated: true });
      return;
    }

    try {
      const verified = await validator(parsed.session_token);
      const restored: DemoSession = {
        ...parsed,
        role: verified.role,
        display_name: verified.display_name,
        phone_masked: verified.phone_masked,
        patient_id: verified.patient_id,
        doctor_id: verified.doctor_id,
        allowed_branch_ids: verified.allowed_branch_ids,
        demo_mode: verified.demo_mode,
      };
      set({
        session: restored,
        selectedRole: restored.role,
        selectedDoctorId: restored.doctor_id,
        selectedDoctorName: restored.role === 'doctor' ? restored.display_name : null,
        notificationsEnabled: notifEnabled,
        isHydrated: true,
      });
    } catch (err: unknown) {
      // BFF temporarily unreachable (no network, timeout, tunnel restarting -> 5xx/502/530):
      // keep the stored session instead of logging the user out. Any later 401 from the BFF
      // still logs out via requestJson, so an invalid token is never trusted for data access.
      const status = (err as { status?: unknown } | null)?.status;
      const transient = typeof status === 'number' && (status === 0 || status === 408 || status >= 500);
      if (transient) {
        set({
          session: parsed,
          selectedRole: parsed.role,
          selectedDoctorId: parsed.doctor_id,
          selectedDoctorName: parsed.role === 'doctor' ? parsed.display_name : null,
          notificationsEnabled: notifEnabled,
          isHydrated: true,
        });
        return;
      }
      // Token is expired, revoked or invalid (401/403/other client error) -> clear securely
      await secureDelete(SESSION_KEY);
      set({
        session: null,
        selectedRole: null,
        selectedDoctorId: null,
        selectedDoctorName: null,
        notificationsEnabled: notifEnabled,
        isHydrated: true,
      });
    }
  },

  logout: () => {
    clearUserScopedState();
    void secureDelete(SESSION_KEY);
    set({
      session: null,
      selectedRole: null,
      selectedDoctorId: null,
      selectedDoctorName: null,
    });
  },
}));
