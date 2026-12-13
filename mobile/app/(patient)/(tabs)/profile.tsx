import React from 'react';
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
import { useBranchStore } from '../../../src/store/useBranchStore';
import { useSessionStore } from '../../../src/store/useSessionStore';
import { colors, spacing, typography } from '../../../src/theme/tokens';
import { formatKzt } from '../../../src/utils/formatters';

export default function PatientProfileScreen() {
  const router = useRouter();
  const { session, notificationsEnabled, setNotificationsEnabled, logout } = useSessionStore();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);

  const checksQuery = useQuery({
    queryKey: ['payment-checks', selectedBranch?.id, session?.patient_id],
    queryFn: () => api.getPaymentChecks(selectedBranch?.id, session?.patient_id ?? undefined),
    enabled: Boolean(selectedBranch?.id),
  });

  const handleLogout = () => {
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

      <SectionHeader title="Уведомления" />
      <Card style={styles.settingRow}>
        <View style={styles.settingLeft}>
          <Bell size={20} color={colors.primary} />
          <View style={{ flex: 1 }}>
            <Text style={styles.settingTitle}>Напоминания о приёмах</Text>
            <Text style={styles.meta}>Локальные настройки + WhatsApp Green API в MyDoc</Text>
          </View>
        </View>
        <Switch
          value={notificationsEnabled}
          onValueChange={setNotificationsEnabled}
          trackColor={{ false: colors.borderStrong, true: colors.primary }}
          thumbColor={colors.surface}
        />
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
      </Card>

      <View style={styles.actions}>
        <Button
          title="Переключиться в режим врача"
          variant="secondary"
          onPress={handleLogout}
          leftIcon={<RefreshCw size={18} color={colors.primaryDark} />}
        />
        <Button
          title="Выйти из аккаунта"
          variant="outline"
          onPress={handleLogout}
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
