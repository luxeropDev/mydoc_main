import React, { useEffect, useState } from 'react';
import { StyleSheet, Switch, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import { Bell, CreditCard, LogOut, RefreshCw } from 'lucide-react-native';
import { BranchSelector } from '../../../src/components/domain/BranchSelector';
import { Badge } from '../../../src/components/ui/Badge';
import { Button } from '../../../src/components/ui/Button';
import { Card } from '../../../src/components/ui/Card';
import { Avatar, ScreenContainer, SectionHeader } from '../../../src/components/ui/Feedback';
import { api } from '../../../src/services/api';
import {
  cancelAllAppointmentReminders,
  getScheduledReminderCount,
  requestNotificationPermissions,
  syncAppointmentReminders,
} from '../../../src/services/notifications';
import { useBranchStore } from '../../../src/store/useBranchStore';
import { useSessionStore } from '../../../src/store/useSessionStore';
import { colors, spacing, typography } from '../../../src/theme/tokens';
import { formatKzt } from '../../../src/utils/formatters';

export default function PatientProfileScreen() {
  const router = useRouter();
  const { session, notificationsEnabled, setNotificationsEnabled, logout } = useSessionStore();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);

  const [notifNotice, setNotifNotice] = useState<string | null>(null);
  const [scheduledCount, setScheduledCount] = useState<number>(0);
  const [togglingNotif, setTogglingNotif] = useState(false);

  const checksQuery = useQuery({
    queryKey: ['payment-checks', selectedBranch?.id, session?.patient_id],
    queryFn: () => api.getPaymentChecks(selectedBranch?.id, session?.patient_id ?? undefined),
    enabled: Boolean(selectedBranch?.id && session?.patient_id),
  });

  const journalQuery = useQuery({
    queryKey: ['journal', 'profile-reminders', selectedBranch?.id, session?.patient_id],
    queryFn: ({ signal }) =>
      api.getJournal(
        {
          branch_id: selectedBranch?.id,
          patient_id: session?.patient_id ?? undefined,
          rec_status: 1,
        },
        signal,
      ),
    enabled: Boolean(selectedBranch?.id && session?.patient_id),
  });

  useEffect(() => {
    void getScheduledReminderCount().then(setScheduledCount);
  }, [notificationsEnabled]);

  useEffect(() => {
    if (notificationsEnabled && journalQuery.data) {
      void syncAppointmentReminders(journalQuery.data, true).then((count) => {
        setScheduledCount(count);
      });
    }
  }, [notificationsEnabled, journalQuery.data]);

  const handleToggleNotifications = async (nextValue: boolean) => {
    if (togglingNotif) return;
    setTogglingNotif(true);
    setNotifNotice(null);
    try {
      if (nextValue) {
        const granted = await requestNotificationPermissions();
        if (!granted) {
          setNotificationsEnabled(false);
          setNotifNotice(
            'Доступ к уведомлениям отклонён в настройках устройства. Разрешите уведомления в системных настройках, чтобы получать локальные напоминания.',
          );
          return;
        }
        setNotificationsEnabled(true);
        const count = await syncAppointmentReminders(journalQuery.data ?? [], true);
        setScheduledCount(count);
        setNotifNotice(
          count > 0
            ? `Локальные напоминания включены: запланировано ${count} напоминаний за 1–2 часа до приёма.`
            : 'Локальные напоминания включены. Новые предстоящие записи будут автоматически добавляться в расписание уведомлений на этом устройстве.',
        );
      } else {
        setNotificationsEnabled(false);
        await cancelAllAppointmentReminders();
        setScheduledCount(0);
        setNotifNotice('Локальные напоминания на устройстве отключены.');
      }
    } finally {
      setTogglingNotif(false);
    }
  };

  const handleLogout = async () => {
    await api.logout();
    logout();
    router.replace('/(auth)/role-select');
  };

  return (
    <ScreenContainer>
      <Text style={styles.title}>Профиль пациента</Text>

      <Card style={styles.profileCard}>
        <Avatar name={session?.display_name || 'Пациент'} size={56} />
        <View style={{ flex: 1, gap: 4 }}>
          <Text style={styles.name}>{session?.display_name || 'Пациент'}</Text>
          <Text style={styles.meta}>{session?.phone_masked || 'Телефон не указан'}</Text>
          <Badge label="Demo Mode · Пациент" tone="warning" />
        </View>
      </Card>

      <SectionHeader title="Активный филиал" />
      <BranchSelector />

      <SectionHeader title="Локальные напоминания" />
      <Card style={{ gap: spacing.xs }}>
        <View style={styles.settingRow}>
          <View style={styles.settingLeft}>
            <Bell size={20} color={colors.primary} />
            <View style={{ flex: 1 }}>
              <Text style={styles.settingTitle}>Напоминания о приёмах на устройстве</Text>
              <Text style={styles.meta}>
                Локальные уведомления (не серверный push) за 1–2 часа до приёма
                {notificationsEnabled ? ` · Запланировано: ${scheduledCount}` : ''}
              </Text>
            </View>
          </View>
          <Switch
            value={notificationsEnabled}
            disabled={togglingNotif}
            onValueChange={(v) => void handleToggleNotifications(v)}
            trackColor={{ false: colors.borderStrong, true: colors.primary }}
            thumbColor={colors.surface}
          />
        </View>
        {notifNotice ? <Text style={styles.notifNotice}>{notifNotice}</Text> : null}
      </Card>

      <SectionHeader title="Платежи и чеки" />
      <Card style={{ gap: spacing.xs }}>
        <View style={styles.settingLeft}>
          <CreditCard size={18} color={colors.info} />
          <Text style={styles.settingTitle}>Интеграции MyDoc: Kaspi и WebKassa</Text>
        </View>
        <Text style={styles.meta}>
          {checksQuery.data?.integrations_notice ||
            'Оплата выполняется через действующие интеграции MyDoc (Kaspi / WebKassa). Онлайн-списание в приложении не имитируется.'}
        </Text>
        {(checksQuery.data?.data ?? []).slice(0, 3).map((chk) => (
          <View key={chk.id} style={styles.checkRow}>
            <Text style={styles.meta}>Чек №{chk.number}</Text>
            <Text style={styles.checkAmount}>{formatKzt(chk.money)}</Text>
          </View>
        ))}
        <Button
          title="Платежи и бонусы"
          variant="outline"
          onPress={() => router.push('/(patient)/wallet')}
          leftIcon={<CreditCard size={16} color={colors.textPrimary} />}
        />
        <Button
          title="Уведомления"
          variant="ghost"
          onPress={() => router.push('/(patient)/notifications')}
          leftIcon={<Bell size={16} color={colors.textPrimary} />}
        />
      </Card>

      <View style={styles.actions}>
        <Button
          title="Переключиться в режим врача"
          variant="secondary"
          onPress={() => void handleLogout()}
          leftIcon={<RefreshCw size={18} color={colors.primaryDark} />}
        />
        <Button
          title="Выйти из аккаунта"
          variant="outline"
          onPress={() => void handleLogout()}
          leftIcon={<LogOut size={18} color={colors.danger} />}
        />
      </View>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  title: {
    ...typography.h1,
    color: colors.textPrimary,
  },
  profileCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  name: {
    ...typography.h2,
    color: colors.textPrimary,
  },
  meta: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  settingRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.sm,
  },
  settingLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    flex: 1,
  },
  settingTitle: {
    ...typography.bodyMedium,
    fontWeight: '600',
    color: colors.textPrimary,
  },
  notifNotice: {
    ...typography.caption,
    color: colors.primaryDark,
    marginTop: 4,
  },
  checkRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingTop: 6,
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  checkAmount: {
    ...typography.captionMedium,
    color: colors.primaryDark,
  },
  actions: {
    gap: spacing.sm,
    marginTop: spacing.xs,
  },
});
