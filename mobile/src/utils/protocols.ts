import type { ProtocolFields, ProtocolStatus, ProtocolTemplate, ProtocolTemplateCode } from '../types/api';

export const PROTOCOL_STATUS_META: Record<
  ProtocolStatus,
  { label: string; tone: 'warning' | 'info' | 'success' }
> = {
  draft: { label: 'Черновик', tone: 'warning' },
  prepared: { label: 'Подготовлен', tone: 'info' },
  completed_local: { label: 'Завершён локально', tone: 'success' },
};

export const SYNC_STATUS_LABEL = 'Не отправлен в MyDoc';
export const LOCAL_PROTOCOL_NOTICE = 'Локальный протокол — не отправлен в MyDoc';

/** Offline fallback; the BFF catalogue (/api/v1/protocols/templates) is the source of truth. */
export const FALLBACK_TEMPLATES: ProtocolTemplate[] = [
  {
    code: 'consultation',
    label: 'Консультативный приём',
    fields: {
      complaints: 'Жалобы',
      anamnesis: 'Анамнез',
      objective_exam: 'Объективный осмотр',
      results: 'Результаты обследований',
      conclusion: 'Заключение врача',
      recommendations: 'Рекомендации',
      follow_up: 'Повторный визит',
    },
  },
  {
    code: 'specialist',
    label: 'Протокол специалиста',
    fields: {
      complaints: 'Жалобы',
      anamnesis: 'Анамнез заболевания и жизни',
      objective_exam: 'Локальный / объективный статус',
      results: 'Результаты обследований',
      conclusion: 'Заключение специалиста',
      recommendations: 'Назначения и рекомендации',
      follow_up: 'Контрольный осмотр',
    },
  },
  {
    code: 'ultrasound',
    label: 'Протокол УЗИ',
    fields: {
      complaints: 'Показания к исследованию',
      objective_exam: 'Описание исследования',
      results: 'Измерения и находки',
      conclusion: 'Заключение УЗИ',
      recommendations: 'Рекомендации',
    },
  },
  {
    code: 'certificate',
    label: 'Справка',
    fields: {
      conclusion: 'Текст справки',
      recommendations: 'Рекомендации / ограничения',
      follow_up: 'Срок действия',
    },
  },
];

export const EMPTY_PROTOCOL_FIELDS: ProtocolFields = {
  complaints: '',
  anamnesis: '',
  objective_exam: '',
  results: '',
  conclusion: '',
  recommendations: '',
  follow_up: '',
};

export function templateLabel(code: ProtocolTemplateCode, templates: ProtocolTemplate[]): string {
  return templates.find((t) => t.code === code)?.label ?? code;
}
