export function formatKzt(amount: number | null | undefined): string {
  if (amount == null || Number.isNaN(Number(amount))) return 'По прайсу';
  return `${Math.round(Number(amount)).toLocaleString('ru-RU')} ₸`;
}

export function formatPriceRange(minCost?: number | null, maxCost?: number | null, cost?: number | null): string {
  if (minCost != null && maxCost != null && minCost !== maxCost) {
    return `${formatKzt(minCost)} – ${formatKzt(maxCost)}`;
  }
  return formatKzt(cost ?? minCost);
}

export function formatDurationMinutes(seconds: number | null | undefined): string {
  if (!seconds || seconds <= 0) return '30 мин';
  const mins = Math.max(1, Math.round(seconds / 60));
  return `${mins} мин`;
}

const MONTHS_RU = [
  'янв', 'фев', 'мар', 'апр', 'май', 'июн',
  'июл', 'авг', 'сен', 'окт', 'ноя', 'дек',
];

const WEEKDAYS_RU = ['Вс', 'Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб'];

export function formatDateRu(isoDate: string | null | undefined): string {
  if (!isoDate) return 'Дата не указана';
  const parts = isoDate.slice(0, 10).split('-').map(Number);
  if (parts.length !== 3 || parts.some(Number.isNaN)) return isoDate;
  const [y, m, d] = parts;
  const dateObj = new Date(Date.UTC(y, m - 1, d));
  const wd = WEEKDAYS_RU[dateObj.getUTCDay()];
  const mon = MONTHS_RU[m - 1] ?? '';
  return `${wd}, ${d} ${mon} ${y}`;
}

export function formatShortDateParts(isoDate: string): { weekday: string; day: string; month: string } {
  const parts = isoDate.slice(0, 10).split('-').map(Number);
  if (parts.length !== 3 || parts.some(Number.isNaN)) {
    return { weekday: '', day: isoDate, month: '' };
  }
  const [y, m, d] = parts;
  const dateObj = new Date(Date.UTC(y, m - 1, d));
  return {
    weekday: WEEKDAYS_RU[dateObj.getUTCDay()] ?? '',
    day: String(d),
    month: MONTHS_RU[m - 1] ?? '',
  };
}

export function getTodayAlmatyIso(): string {
  const now = new Date();
  const almatyMs = now.getTime() + 5 * 60 * 60 * 1000;
  const d = new Date(almatyMs);
  const y = d.getUTCFullYear();
  const m = String(d.getUTCMonth() + 1).padStart(2, '0');
  const day = String(d.getUTCDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

/** Current Asia/Almaty wall-clock time as 'YYYY-MM-DD HH:MM' (for comparing with MyDoc day + time). */
export function getNowAlmatyMinute(): string {
  return new Date(Date.now() + 5 * 60 * 60 * 1000).toISOString().slice(0, 16).replace('T', ' ');
}

/** Next `count` calendar days in Asia/Almaty starting today, as YYYY-MM-DD. */
export function getNextAlmatyDays(count: number): string[] {
  const start = getTodayAlmatyIso();
  const base = Date.UTC(Number(start.slice(0, 4)), Number(start.slice(5, 7)) - 1, Number(start.slice(8, 10)));
  return Array.from({ length: count }, (_, i) => new Date(base + i * 86_400_000).toISOString().slice(0, 10));
}

export function getInitials(name: string | null | undefined): string {
  if (!name) return 'MD';
  // Only words that start with a letter: "Врач-терапевт (Demo)" -> "ВТ"-like initials, never "В(".
  const parts = name
    .trim()
    .split(/[\s\-]+/)
    .map((w) => w.replace(/^[^\p{L}]+/u, ''))
    .filter((w) => /^\p{L}/u.test(w));
  if (parts.length === 0) return 'MD';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0] ?? ''}${parts[1][0] ?? ''}`.toUpperCase();
}

export function statusColorKey(status: number): 'warning' | 'success' | 'danger' | 'info' {
  switch (status) {
    case 2:
    case 4:
      return 'success';
    case 3:
      return 'danger';
    case 5:
      return 'info';
    case 1:
    default:
      return 'warning';
  }
}
