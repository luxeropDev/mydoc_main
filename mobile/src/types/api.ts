export type UserRole = 'patient' | 'doctor';

export interface DemoSession {
  demo_mode: boolean;
  demo_notice: string;
  role: UserRole;
  display_name: string;
  phone_masked: string;
  patient_id: number | null;
  doctor_id: number | null;
  allowed_branch_ids: number[];
  session_token: string;
}

export interface Branch {
  id: number;
  name: string;
  short_name?: string | null;
  director?: string | null;
  bin?: string | null;
}

export interface Country {
  id: number;
  flag: string;
  name: string;
  prefix: string;
  code: string;
  mask: string;
}

export interface PatientSource {
  id: number;
  name: string;
}

export interface BookingCategory {
  id: number;
  name: string;
  branch_id: number;
}

export interface BookingServiceItem {
  id: number;
  cat_id: number;
  branch_id: number;
  name: string;
  cost: number;
  minCost: number;
  maxCost: number;
  duration: number; // seconds
  isonline: number;
  status: number;
  slots_count: number;
  max_window: number;
  first_date: string | null;
}

export interface BookingServicesResponse {
  categories: BookingCategory[];
  services: BookingServiceItem[];
}

export interface BookingStaffMember {
  id: number;
  fullname: string;
  position: string | null;
  photo: string | null;
  reviews_count: number;
  rating: number | null;
  duration: number | null; // seconds
  cost: number | null;
  sort?: string | null;
}

export interface AvailabilitySlot {
  from: number;
  to: number;
  from_time: string;
  to_time: string;
}

export interface BookingAvailability {
  date: string | null;
  date_ts: number | null;
  master_id: number;
  service_ids: number[];
  min_duration: number | null;
  slots: AvailabilitySlot[];
  available_dates: string[];
}

export interface CreateAppointmentPayload {
  branch_id: number;
  master_id: number;
  service_ids: string;
  day: string;
  time_from: string;
  country_id: number;
  source: number;
  cl_id?: number;
  cl_name?: string;
  cl_dob?: string;
  cl_sex?: '0' | '1';
  cl_phone?: string;
  cl_resident?: 0 | 1;
  cl_iin?: string;
  cl_passport?: string;
}

export interface CreatedAppointment {
  id: number;
  token: string;
  day: string;
  time_from: string;
  time_to: string;
  master_id: number;
  patient_id: number;
  is_new_patient: boolean;
  total_cost: number;
  duration: number;
}

export interface RescheduleAppointmentPayload {
  day: string;
  time_from: string;
  master_id: number;
  service_ids: string;
  branch_id?: number;
}

export interface RescheduledAppointment {
  id: number;
  day: string;
  time_from: string;
  time_to: string;
  master_id: number;
  patient_id?: number;
  duration?: number;
  total_cost?: number;
}

export interface JournalDetail {
  detail_id: number;
  service_id: number;
  service_name?: string | null;
  cost: number;
  serv_cost?: number;
  duration?: number;
  detail_status: number;
}

export interface JournalItem {
  id: number;
  patient_id: number;
  branch_id: number;
  master_id: number;
  doctor_name?: string | null;
  day: string | null;
  day_ts?: number | null;
  time_from: string | null;
  time_to: string | null;
  dateadd?: string | null;
  status: number; // 1=ожидание, 2=пришёл, 3=не пришёл, 4=подтвердил, 5=предоплата
  status_label: string;
  rec_status: number;
  comment?: string | null;
  details: JournalDetail[];
  source_system: 'mydoc';
}

export interface PatientItem {
  id: number;
  branch_id: number;
  fio: string;
  dob: string | null;
  sex: number | null;
  phone: string | null;
  iin_masked: string | null;
  resident: number | null;
  online_access: number;
  last_update_time?: string | null;
  source_system: 'mydoc';
}

export interface PatientSeeingDetail {
  detail_id: number;
  group_num: number;
  group_name: string;
  data: string;
}

export interface PatientSeeingItem {
  id: number;
  patient_id: number;
  user_id: number;
  branch_id: number;
  status: number;
  create_date: string | null;
  last_update_time: string | null;
  details: PatientSeeingDetail[];
  source_system: 'mydoc';
}

export interface DoctorStaffItem {
  id: number;
  fullname: string;
  username?: string | null;
  positions: string[];
  branch_id: number;
}

export interface WorktimeItem {
  id: number;
  branch_id: number;
  user_id: number;
  doc_id: number;
  day: string | null;
  time_from: string | null;
  time_to: string | null;
  is_staff: number;
}

export interface DoctorScheduleResponse {
  appointments: JournalItem[];
  worktime: WorktimeItem[];
}

export interface SmartVisitAnswers {
  visit_reason: string;
  symptoms_own_words: string;
  duration: string;
  triggers_and_relief: string;
  current_medications: string;
  important_notes: string;
  questions_for_doctor: string;
}

export interface SmartVisitStructuredBrief {
  reason_for_visit: string;
  patient_complaints: string;
  duration_summary: string;
  additional_context: string;
  reported_medications: string;
  questions_to_discuss: string;
  items_to_clarify: string[];
}

export interface SmartVisitRecord {
  id: string;
  branch_id: number;
  appointment_id: number | null;
  patient_id: number | null;
  patient_name: string;
  doctor_id: number | null;
  doctor_name: string | null;
  visit_date: string | null;
  status: 'submitted' | 'reviewed' | 'confirmed';
  raw_answers: SmartVisitAnswers;
  brief: SmartVisitStructuredBrief;
  doctor_notes: string;
  auto_generated_notice: string;
  synced_to_mydoc: false;
  created_at: string;
  updated_at: string;
}

export interface ProtocolFields {
  complaints: string;
  anamnesis: string;
  objective_exam: string;
  results: string;
  conclusion: string;
  recommendations: string;
  follow_up: string;
}

export type ProtocolStatus = 'draft' | 'prepared' | 'completed_local';
export type ProtocolTemplateCode = 'specialist' | 'ultrasound' | 'consultation' | 'certificate';

export interface ProtocolTemplate {
  code: ProtocolTemplateCode;
  label: string;
  fields: Partial<Record<keyof ProtocolFields, string>>;
}

export interface ProtocolRecord {
  id: string;
  branch_id: number;
  appointment_id: number | null;
  smart_visit_id: string | null;
  patient_id: number | null;
  patient_name: string;
  doctor_id: number | null;
  doctor_name: string;
  visit_date: string;
  template_type: string;
  template_code: ProtocolTemplateCode;
  status: ProtocolStatus;
  sync_status: 'not_synced';
  ai_assisted: boolean;
  fields: ProtocolFields;
  synced_to_mydoc: false;
  source_system: 'local';
  disclaimer: string;
  created_at: string;
  updated_at: string;
}

export interface PaymentCheckItem {
  id: number;
  number: string;
  money: number;
  type: number;
  time: number;
  url?: string | null;
  status: number;
  branch_id: number;
}

// --- Local sections (not available in MyDoc API v1.1) ---
export type LocalRecordKind = 'lab_result' | 'document' | 'media' | 'payment' | 'bonus';

export interface LabAnalyte {
  name: string;
  value: string;
  unit: string;
  ref: string;
  flag: 'normal' | 'high' | 'low';
}

export interface LocalRecord {
  id: string;
  kind: LocalRecordKind;
  branch_id: number;
  patient_id: number;
  appointment_id: number | null;
  protocol_id: string | null;
  title: string;
  category: string;
  status: string;
  record_date: string;
  amount: number | null;
  payload: {
    analytes?: LabAnalyte[];
    body?: string;
    media_type?: 'image' | 'video';
    file_url?: string;
    method?: string;
    doctor_name?: string;
    disclaimer?: string;
  };
  demo: boolean;
  source_system: 'local';
}

export interface LocalRecordsResponse {
  data: LocalRecord[];
  balance?: number;
  source_system: 'local';
  demo_notice: string;
  branch_id: number;
}

export interface AppNotification {
  id: string;
  branch_id: number;
  kind:
    | 'booking_created'
    | 'booking_cancelled'
    | 'booking_rescheduled'
    | 'reminder'
    | 'document_new'
    | 'protocol_ready';
  title: string;
  body: string;
  channel_whatsapp: 'not_configured' | 'sent' | 'failed';
  related_id: string | null;
  is_read: boolean;
  created_at: string;
}

// --- MyDoc AI — Protocol Assistant ---
export interface AIProtocolDraft {
  complaints: string;
  anamnesis: string;
  objective_exam: string;
  examination_results: string;
  doctor_conclusion: string;
  recommendations: string;
}

export interface AIStructureResponse {
  success: boolean;
  draft: AIProtocolDraft;
  clarification_needed: string[];
  removed_fields: string[];
  ai_generated: true;
  status: 'draft';
  provider: string;
  model: string;
  notice: string;
}

export interface AIStatus {
  enabled: boolean;
  configured: boolean;
  provider: string;
  model: string;
  message: string;
}
