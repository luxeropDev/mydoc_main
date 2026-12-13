import Constants from 'expo-constants';
import { Platform } from 'react-native';
import { useSessionStore } from '../store/useSessionStore';
import type {
  BookingAvailability,
  BookingServicesResponse,
  BookingStaffMember,
  Branch,
  Country,
  CreateAppointmentPayload,
  CreatedAppointment,
  DemoSession,
  DoctorScheduleResponse,
  DoctorStaffItem,
  JournalItem,
  PatientItem,
  PatientSeeingItem,
  PatientSource,
  PaymentCheckItem,
  ProtocolFields,
  ProtocolRecord,
  ProtocolStatus,
  ProtocolTemplate,
  ProtocolTemplateCode,
  AIStatus,
  AIStructureResponse,
  AppNotification,
  LocalRecordsResponse,
  RescheduleAppointmentPayload,
  RescheduledAppointment,
  SmartVisitAnswers,
  SmartVisitRecord,
  SmartVisitStructuredBrief,
  UserRole,
} from '../types/api';

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(message: string, status: number, code = 'API_ERROR') {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

function isPrivateLanIPv4(host: string): boolean {
  const m = /^(\d{1,3})\.(\d{1,3})\.\d{1,3}\.\d{1,3}$/.exec(host);
  if (!m) return false;
  const a = Number(m[1]);
  const b = Number(m[2]);
  return a === 10 || (a === 192 && b === 168) || (a === 172 && b >= 16 && b <= 31);
}

function resolveBaseUrl(): string {
  const configured = process.env.EXPO_PUBLIC_API_BASE_URL?.trim();
  // Explicit override for emulators/Waydroid using `adb reverse` (loopback is then correct on the device).
  if (configured && process.env.EXPO_PUBLIC_FORCE_API_BASE_URL === '1') {
    return configured.replace(/\/$/, '');
  }
  if (configured && !configured.includes('localhost') && !configured.includes('127.0.0.1')) {
    return configured.replace(/\/$/, '');
  }

  // On physical devices running Expo Go in LAN mode, derive the BFF host from the Metro host.
  // Only for private LAN IPv4: with `expo start --tunnel` the Metro host is an *.exp.direct
  // tunnel that does NOT serve the BFF — the jury setup must set EXPO_PUBLIC_API_BASE_URL (HTTPS).
  const hostUri =
    Constants.expoConfig?.hostUri ??
    (Constants as unknown as { manifest2?: { extra?: { expoGo?: { debuggerHost?: string } } } })
      .manifest2?.extra?.expoGo?.debuggerHost;

  if (hostUri) {
    const host = hostUri.split(':')[0];
    if (host && isPrivateLanIPv4(host)) {
      return `http://${host}:8000`;
    }
  }

  if (Platform.OS === 'android') {
    return 'http://10.0.2.2:8000';
  }
  return configured ? configured.replace(/\/$/, '') : 'http://localhost:8000';
}

export const API_BASE_URL = resolveBaseUrl();

const LOCAL_BFF_TIMEOUT_MS = 12_000;
const MYDOC_PROXY_TIMEOUT_MS = 28_000;
const AI_TIMEOUT_MS = 130_000;

function getDefaultTimeoutMs(path: string): number {
  if (
    path.startsWith('/health') ||
    path.startsWith('/api/v1/auth/') ||
    path.startsWith('/api/v1/smart-visit') ||
    path.startsWith('/api/v1/protocols') ||
    path.startsWith('/api/v1/records') ||
    path.startsWith('/api/v1/notifications')
  ) {
    return LOCAL_BFF_TIMEOUT_MS;
  }
  if (path.startsWith('/api/v1/ai/protocol')) {
    return AI_TIMEOUT_MS;
  }
  return MYDOC_PROXY_TIMEOUT_MS;
}

interface RequestOptions extends RequestInit {
  timeoutMs?: number;
  skipAuthLogoutOn401?: boolean;
}

async function requestJson<T>(path: string, init?: RequestOptions): Promise<T> {
  const url = `${API_BASE_URL}${path}`;
  const token = useSessionStore.getState().session?.session_token;
  const timeoutMs = init?.timeoutMs ?? getDefaultTimeoutMs(path);

  const controller = new AbortController();
  let timedOut = false;

  const externalSignal = init?.signal;
  const onExternalAbort = () => controller.abort();
  if (externalSignal) {
    if (externalSignal.aborted) {
      throw new ApiError('Запрос отменён.', 0, 'REQUEST_ABORTED');
    }
    externalSignal.addEventListener('abort', onExternalAbort, { once: true });
  }

  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);

  let response: Response;
  try {
    response = await fetch(url, {
      ...init,
      signal: controller.signal,
      headers: {
        Accept: 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
        ...(init?.headers ?? {}),
      },
    });
  } catch (err: unknown) {
    if (timedOut) {
      throw new ApiError(
        'Превышено время ожидания ответа от сервера. Повторите попытку.',
        408,
        'TIMEOUT_ERROR',
      );
    }
    const isAbort =
      (err instanceof Error && err.name === 'AbortError') ||
      Boolean(externalSignal?.aborted);
    if (isAbort) {
      throw new ApiError('Запрос отменён.', 0, 'REQUEST_ABORTED');
    }
    throw new ApiError(
      'Нет связи с сервером MyDoc BFF. Проверьте интернет или убедитесь, что backend запущен.',
      0,
      'NETWORK_ERROR',
    );
  } finally {
    clearTimeout(timer);
    if (externalSignal) {
      externalSignal.removeEventListener('abort', onExternalAbort);
    }
  }

  let body: unknown = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }

  if (!response.ok) {
    if (
      response.status === 401 &&
      !init?.skipAuthLogoutOn401 &&
      !path.includes('/auth/demo-login')
    ) {
      useSessionStore.getState().logout();
    }
    const errObj = body as { message?: string; code?: string; detail?: string } | null;
    const msg =
      errObj?.message ||
      errObj?.detail ||
      `Ошибка сервера (${response.status}). Попробуйте ещё раз.`;
    throw new ApiError(msg, response.status, errObj?.code || 'HTTP_ERROR');
  }

  return body as T;
}

function qs(params: Record<string, string | number | undefined | null>): string {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') {
      sp.append(k, String(v));
    }
  });
  const str = sp.toString();
  return str ? `?${str}` : '';
}

export const api = {
  health: () =>
    requestJson<{
      status: string;
      mydoc_configured: boolean;
      demo_auth_enabled: boolean;
    }>('/health'),

  demoLogin: (payload: { role: UserRole; phone: string; password?: string; quick_demo?: boolean }) =>
    requestJson<DemoSession>('/api/v1/auth/demo-login', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  validateSessionToken: (token: string, signal?: AbortSignal) =>
    requestJson<{
      role: UserRole;
      display_name: string;
      phone_masked: string;
      patient_id: number | null;
      doctor_id: number | null;
      allowed_branch_ids: number[];
      demo_mode: boolean;
      exp: number;
    }>('/api/v1/auth/me', {
      signal,
      timeoutMs: 8_000,
      skipAuthLogoutOn401: true,
      headers: { Authorization: `Bearer ${token}` },
    }),

  logout: () =>
    requestJson<{ ok: boolean; message: string }>('/api/v1/auth/logout', {
      method: 'POST',
      skipAuthLogoutOn401: true,
    }).catch(() => ({ ok: true, message: 'local logout' })),

  getReviews: async (branchId?: number, masterId?: number) => {
    const res = await requestJson<{ data: Array<Record<string, unknown>> }>(
      `/api/v1/reviews${qs({ branch_id: branchId, master_id: masterId })}`,
    );
    return res.data ?? [];
  },

  getReviewsSummary: async (branchId: number) => {
    const res = await requestJson<{ data: Array<Record<string, unknown>> }>(
      `/api/v1/reviews/summary${qs({ branch_id: branchId })}`,
    );
    return res.data ?? [];
  },

  getBranches: async (): Promise<Branch[]> => {
    const res = await requestJson<{ data: Branch[] }>('/api/v1/branches');
    return res.data ?? [];
  },

  getCountries: async (): Promise<Country[]> => {
    const res = await requestJson<{ data: Country[] }>('/api/v1/meta/countries');
    return res.data ?? [];
  },

  getPatientSources: async (): Promise<PatientSource[]> => {
    const res = await requestJson<{ data: PatientSource[] }>('/api/v1/meta/patient-sources');
    return res.data ?? [];
  },

  getBookingServices: async (branchId: number, staffId?: number): Promise<BookingServicesResponse> => {
    const res = await requestJson<{ data: BookingServicesResponse }>(
      `/api/v1/booking/services${qs({ branch_id: branchId, staff_id: staffId })}`,
    );
    return res.data ?? { categories: [], services: [] };
  },

  getBookingStaff: async (branchId: number, serviceIds?: string): Promise<BookingStaffMember[]> => {
    const res = await requestJson<{ data: BookingStaffMember[] }>(
      `/api/v1/booking/staff${qs({ branch_id: branchId, service_ids: serviceIds })}`,
    );
    return res.data ?? [];
  },

  getBookingAvailability: async (
    branchId: number,
    serviceIds: string,
    staffId: number,
    datetime?: string,
    signal?: AbortSignal,
  ): Promise<BookingAvailability> => {
    const res = await requestJson<{ data: BookingAvailability }>(
      `/api/v1/booking/availability${qs({
        branch_id: branchId,
        service_ids: serviceIds,
        staff_id: staffId,
        datetime,
      })}`,
      { signal },
    );
    return res.data;
  },

  /**
   * idempotencyKey: generated once per confirmation screen. A repeated tap or a retry after a
   * network error returns the original MyDoc result instead of creating a duplicate appointment.
   */
  createAppointment: async (
    payload: CreateAppointmentPayload,
    idempotencyKey?: string,
  ): Promise<CreatedAppointment> => {
    const res = await requestJson<{ data: CreatedAppointment }>('/api/v1/appointments', {
      method: 'POST',
      body: JSON.stringify(payload),
      headers: idempotencyKey ? { 'Idempotency-Key': idempotencyKey } : undefined,
    });
    return res.data;
  },

  rescheduleAppointment: async (
    appointmentId: number,
    payload: RescheduleAppointmentPayload,
  ): Promise<RescheduledAppointment> => {
    const res = await requestJson<{ data: RescheduledAppointment }>(
      `/api/v1/appointments/${appointmentId}`,
      {
        method: 'PATCH',
        body: JSON.stringify(payload),
      },
    );
    return res.data;
  },

  cancelAppointment: async (appointmentId: number, branchId?: number, comment?: string) => {
    const res = await requestJson<{ data: { id: number; status: number; cancelled_at: string } }>(
      `/api/v1/appointments/${appointmentId}${qs({ branch_id: branchId, comment })}`,
      { method: 'DELETE' },
    );
    return res.data;
  },

  getJournal: async (
    params: {
      branch_id?: number;
      patient_id?: number;
      master_id?: number;
      day?: string;
      rec_status?: number;
    },
    signal?: AbortSignal,
  ): Promise<JournalItem[]> => {
    const res = await requestJson<{ data: JournalItem[] }>(`/api/v1/journal${qs(params)}`, {
      signal,
    });
    return res.data ?? [];
  },

  getPatients: async (
    params: {
      branch_id?: number;
      fio?: string;
      phone?: string;
      iin?: string;
      id?: number;
      limit?: number;
    },
    signal?: AbortSignal,
  ): Promise<PatientItem[]> => {
    const res = await requestJson<{ data: PatientItem[] }>(`/api/v1/patients${qs(params)}`, {
      signal,
    });
    return res.data ?? [];
  },

  getPatientSeeing: async (params: {
    branch_id?: number;
    patient_id?: number;
    user_id?: number;
  }): Promise<{ data: PatientSeeingItem[]; api_available: boolean; notice?: string }> => {
    return requestJson<{ data: PatientSeeingItem[]; api_available: boolean; notice?: string }>(
      `/api/v1/patient-seeing${qs(params)}`,
    );
  },

  getDoctorStaff: async (branchId: number): Promise<DoctorStaffItem[]> => {
    const res = await requestJson<{ data: DoctorStaffItem[] }>(
      `/api/v1/doctor/staff${qs({ branch_id: branchId })}`,
    );
    return res.data ?? [];
  },

  getDoctorSchedule: async (params: {
    branch_id: number;
    master_id?: number;
    day?: string;
  }): Promise<DoctorScheduleResponse> => {
    const res = await requestJson<{ data: DoctorScheduleResponse }>(
      `/api/v1/doctor/schedule${qs(params)}`,
    );
    return res.data ?? { appointments: [], worktime: [] };
  },

  getPaymentChecks: async (branchId?: number, patientId?: number) => {
    return requestJson<{ data: PaymentCheckItem[]; integrations_notice: string }>(
      `/api/v1/payments/checks${qs({ branch_id: branchId, patient_id: patientId })}`,
    );
  },

  // --- Smart Visit (Local Killer Feature) ---
  listSmartVisits: (params: {
    branch_id?: number;
    patient_id?: number;
    doctor_id?: number;
    appointment_id?: number;
  }) => requestJson<SmartVisitRecord[]>(`/api/v1/smart-visit${qs(params)}`),

  getSmartVisit: (id: string) => requestJson<SmartVisitRecord>(`/api/v1/smart-visit/${id}`),

  createSmartVisit: (payload: {
    branch_id: number;
    appointment_id?: number | null;
    patient_id?: number | null;
    patient_name: string;
    doctor_id?: number | null;
    doctor_name?: string | null;
    visit_date?: string | null;
    answers: SmartVisitAnswers;
  }) =>
    requestJson<SmartVisitRecord>('/api/v1/smart-visit', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  updateSmartVisit: (
    id: string,
    payload: {
      brief?: SmartVisitStructuredBrief;
      doctor_notes?: string;
      status?: 'submitted' | 'reviewed' | 'confirmed';
    },
  ) =>
    requestJson<SmartVisitRecord>(`/api/v1/smart-visit/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  // --- Local Protocols (stored in BFF SQLite, NOT synced to MyDoc) ---
  listProtocols: (params: {
    branch_id?: number;
    patient_id?: number;
    doctor_id?: number;
    status?: ProtocolStatus;
    template_code?: ProtocolTemplateCode;
  }) => requestJson<ProtocolRecord[]>(`/api/v1/protocols${qs(params)}`),

  getProtocolTemplates: async (): Promise<ProtocolTemplate[]> => {
    const res = await requestJson<{ data: ProtocolTemplate[] }>('/api/v1/protocols/templates');
    return res.data ?? [];
  },

  getProtocol: (id: string) => requestJson<ProtocolRecord>(`/api/v1/protocols/${id}`),

  createProtocol: (payload: {
    branch_id: number;
    appointment_id?: number | null;
    smart_visit_id?: string | null;
    patient_id?: number | null;
    patient_name: string;
    doctor_id?: number | null;
    doctor_name: string;
    visit_date: string;
    template_type?: string;
    template_code?: ProtocolTemplateCode;
    status?: ProtocolStatus;
    ai_assisted?: boolean;
    fields: ProtocolFields;
  }) =>
    requestJson<ProtocolRecord>('/api/v1/protocols', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  updateProtocol: (
    id: string,
    payload: {
      template_type?: string;
      template_code?: ProtocolTemplateCode;
      status?: ProtocolStatus;
      ai_assisted?: boolean;
      fields?: ProtocolFields;
    },
  ) =>
    requestJson<ProtocolRecord>(`/api/v1/protocols/${id}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  // --- Local sections (lab results, documents, media, demo payments, bonuses) ---
  getLocalRecords: (
    slug: 'lab-results' | 'documents' | 'media' | 'payments' | 'bonuses',
    branchId: number,
    patientId?: number | null,
  ) =>
    requestJson<LocalRecordsResponse>(
      `/api/v1/records/${slug}${qs({ branch_id: branchId, patient_id: patientId ?? undefined })}`,
    ),

  /** Loads a protected image (local DEMO media) with the session token and returns a data URI. */
  fetchImageDataUri: async (fileUrl: string): Promise<string> => {
    const token = useSessionStore.getState().session?.session_token;
    const res = await fetch(`${API_BASE_URL}${fileUrl}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      throw new ApiError(`Не удалось загрузить изображение (${res.status}).`, res.status, 'MEDIA_ERROR');
    }
    const blob = await res.blob();
    return await new Promise<string>((resolve, reject) => {
      const reader = new FileReader();
      reader.onloadend = () => resolve(String(reader.result));
      reader.onerror = () => reject(new ApiError('Не удалось прочитать изображение.', 0, 'MEDIA_ERROR'));
      reader.readAsDataURL(blob);
    });
  },

  // --- In-app notifications ---
  getNotifications: () =>
    requestJson<{ data: AppNotification[]; unread: number; whatsapp_notice: string }>(
      '/api/v1/notifications',
    ),

  markNotificationsRead: (ids?: string[]) =>
    requestJson<{ ok: boolean; updated: number }>('/api/v1/notifications/read', {
      method: 'POST',
      body: JSON.stringify({ ids: ids ?? null }),
    }),

  // --- MyDoc AI — Protocol Assistant (doctor only; key stays on the backend) ---
  getAIStatus: () => requestJson<AIStatus>('/api/v1/ai/status'),

  structureProtocolWithAI: (payload: { protocol_type: ProtocolTemplateCode; source_text: string }) =>
    requestJson<AIStructureResponse>('/api/v1/ai/protocol/structure', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
};
