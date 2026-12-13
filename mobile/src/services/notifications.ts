import * as Notifications from 'expo-notifications';
import { Platform } from 'react-native';
import type { JournalItem } from '../types/api';

const REMINDER_CHANNEL_ID = 'mydoc-appointment-reminders';

// Configure foreground presentation so local reminders are visible if app is open
Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowAlert: true,
    shouldShowBanner: true,
    shouldShowList: true,
    shouldPlaySound: true,
    shouldSetBadge: false,
  }),
});

async function ensureAndroidChannel(): Promise<void> {
  if (Platform.OS !== 'android') return;
  try {
    await Notifications.setNotificationChannelAsync(REMINDER_CHANNEL_ID, {
      name: 'Напоминания о приёмах',
      importance: Notifications.AndroidImportance.HIGH,
      vibrationPattern: [0, 250, 250, 250],
      lightColor: '#B0174F',
    });
  } catch {
    // Ignore channel setup errors on unsupported environments
  }
}

export async function getNotificationPermissionStatus(): Promise<'granted' | 'denied' | 'undetermined'> {
  if (Platform.OS === 'web') return 'denied';
  try {
    const { status } = await Notifications.getPermissionsAsync();
    if (status === 'granted') return 'granted';
    if (status === 'denied') return 'denied';
    return 'undetermined';
  } catch {
    return 'denied';
  }
}

export async function requestNotificationPermissions(): Promise<boolean> {
  if (Platform.OS === 'web') return false;
  try {
    await ensureAndroidChannel();
    const existing = await Notifications.getPermissionsAsync();
    if (existing.status === 'granted') return true;
    const requested = await Notifications.requestPermissionsAsync();
    return requested.status === 'granted';
  } catch {
    return false;
  }
}

/**
 * Parses an appointment's Asia/Almaty (UTC+05:00) date and time into a JS Date.
 * Returns null if invalid.
 */
function parseAlmatyAppointmentDate(day?: string | null, timeFrom?: string | null): Date | null {
  if (!day || !timeFrom) return null;
  const cleanDay = day.trim();
  const cleanTime = timeFrom.trim();
  if (!/^\d{4}-\d{2}-\d{2}$/.test(cleanDay) || !/^\d{2}:\d{2}/.test(cleanTime)) {
    return null;
  }
  const hhmm = cleanTime.slice(0, 5);
  const dt = new Date(`${cleanDay}T${hhmm}:00+05:00`);
  return Number.isNaN(dt.getTime()) ? null : dt;
}

/**
 * Computes reminder fire time: 2 hours before visit, or 1 hour before if visit is < 2h away.
 * Returns null if the appointment is in the past or too soon (< 10 min).
 */
function computeReminderDate(apptDate: Date): Date | null {
  const nowMs = Date.now();
  const apptMs = apptDate.getTime();
  if (apptMs <= nowMs + 10 * 60 * 1000) {
    return null;
  }
  const twoHoursBefore = apptMs - 2 * 60 * 60 * 1000;
  if (twoHoursBefore > nowMs + 60 * 1000) {
    return new Date(twoHoursBefore);
  }
  const oneHourBefore = apptMs - 60 * 60 * 1000;
  if (oneHourBefore > nowMs + 60 * 1000) {
    return new Date(oneHourBefore);
  }
  // Between 10 min and 1 hour away: remind 5 minutes from now
  return new Date(nowMs + 5 * 60 * 1000);
}

export async function cancelAppointmentReminder(appointmentId: number): Promise<void> {
  if (Platform.OS === 'web') return;
  try {
    const scheduled = await Notifications.getAllScheduledNotificationsAsync();
    for (const item of scheduled) {
      const data = item.content?.data as { appointmentId?: number } | undefined;
      if (data?.appointmentId === appointmentId) {
        await Notifications.cancelScheduledNotificationAsync(item.identifier);
      }
    }
  } catch {
    // Ignore errors when notifications API is unavailable
  }
}

export async function cancelAllAppointmentReminders(): Promise<void> {
  if (Platform.OS === 'web') return;
  try {
    const scheduled = await Notifications.getAllScheduledNotificationsAsync();
    for (const item of scheduled) {
      const data = item.content?.data as { kind?: string } | undefined;
      if (data?.kind === 'mydoc-appointment-reminder') {
        await Notifications.cancelScheduledNotificationAsync(item.identifier);
      }
    }
  } catch {
    // Ignore
  }
}

export async function scheduleAppointmentReminder(params: {
  appointmentId: number;
  day?: string | null;
  timeFrom?: string | null;
  doctorName?: string | null;
  serviceName?: string | null;
}): Promise<boolean> {
  if (Platform.OS === 'web') return false;
  const apptDate = parseAlmatyAppointmentDate(params.day, params.timeFrom);
  if (!apptDate) return false;

  const triggerDate = computeReminderDate(apptDate);
  if (!triggerDate) {
    // Never schedule reminders for past appointments; remove any stale one
    await cancelAppointmentReminder(params.appointmentId);
    return false;
  }

  try {
    const status = await getNotificationPermissionStatus();
    if (status !== 'granted') return false;

    await ensureAndroidChannel();
    // Prevent duplicates: cancel any existing reminder for this appointment first
    await cancelAppointmentReminder(params.appointmentId);

    const doctorPart = params.doctorName ? ` · ${params.doctorName}` : '';
    const servicePart = params.serviceName ? `${params.serviceName}` : 'Предстоящий приём';

    await Notifications.scheduleNotificationAsync({
      content: {
        title: 'Напоминание о приёме (MyDoc)',
        body: `${servicePart}${doctorPart} в ${params.timeFrom} (${params.day}).`,
        sound: true,
        data: {
          kind: 'mydoc-appointment-reminder',
          appointmentId: params.appointmentId,
          day: params.day,
          timeFrom: params.timeFrom,
        },
      },
      trigger: {
        type: Notifications.SchedulableTriggerInputTypes.DATE,
        date: triggerDate,
        channelId: Platform.OS === 'android' ? REMINDER_CHANNEL_ID : undefined,
      },
    });
    return true;
  } catch {
    return false;
  }
}

export async function syncAppointmentReminders(
  appointments: JournalItem[],
  enabled: boolean,
): Promise<number> {
  if (Platform.OS === 'web') return 0;
  if (!enabled) {
    await cancelAllAppointmentReminders();
    return 0;
  }
  const status = await getNotificationPermissionStatus();
  if (status !== 'granted') return 0;

  let scheduledCount = 0;
  for (const appt of appointments) {
    if (appt.rec_status !== 1) {
      await cancelAppointmentReminder(appt.id);
      continue;
    }
    const ok = await scheduleAppointmentReminder({
      appointmentId: appt.id,
      day: appt.day,
      timeFrom: appt.time_from,
      doctorName: appt.doctor_name,
      serviceName: appt.details?.[0]?.service_name ?? null,
    });
    if (ok) scheduledCount += 1;
  }
  return scheduledCount;
}

export async function getScheduledReminderCount(): Promise<number> {
  if (Platform.OS === 'web') return 0;
  try {
    const scheduled = await Notifications.getAllScheduledNotificationsAsync();
    return scheduled.filter(
      (item) => (item.content?.data as { kind?: string } | undefined)?.kind === 'mydoc-appointment-reminder',
    ).length;
  } catch {
    return 0;
  }
}
