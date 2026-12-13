import React, { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import { ChevronLeft, Gift, Receipt } from 'lucide-react-native';
import { BranchSelector } from '../../src/components/domain/BranchSelector';
import { Badge, LocalDisclaimerBanner } from '../../src/components/ui/Badge';
import { Card } from '../../src/components/ui/Card';
import { EmptyState, ErrorState, LoadingSkeleton, ScreenContainer, SectionHeader } from '../../src/components/ui/Feedback';
import { api } from '../../src/services/api';
import { useBranchStore } from '../../src/store/useBranchStore';
import { useSessionStore } from '../../src/store/useSessionStore';
import { colors, radii, shadows, spacing, typography } from '../../src/theme/tokens';
import { formatDateRu, formatKzt } from '../../src/utils/formatters';

type Tab = 'payments' | 'bonuses';

export default function PatientWalletScreen() {
  const router = useRouter();
  const [tab, setTab] = useState<Tab>('payments');
  const session = useSessionStore((s) => s.session);
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const branchId = selectedBranch?.id;
  const bound = Boolean(session?.patient_id);

  // Real MyDoc data (GET /paymentchecks), read-only.
  const checksQuery = useQuery({
    queryKey: ['payment-checks', branchId, session?.patient_id],
    queryFn: () => api.getPaymentChecks(branchId, session?.patient_id ?? undefined),
    enabled: Boolean(branchId && bound && tab === 'payments'),
  });
  const demoPaymentsQuery = useQuery({
    queryKey: ['local-records', 'payments', branchId, 'self'],
    queryFn: () => api.getLocalRecords('payments', branchId!),
    enabled: Boolean(branchId && bound && tab === 'payments'),
  });
  const bonusesQuery = useQuery({
    queryKey: ['local-records', 'bonuses', branchId, 'self'],
    queryFn: () => api.getLocalRecords('bonuses', branchId!),
    enabled: Boolean(branchId && bound && tab === 'bonuses'),
  });

  return (
    <ScreenContainer>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={styles.backCircle} accessibilityLabel="Назад">
          <ChevronLeft size={22} color={colors.textPrimary} />
        </Pressable>
        <Text style={styles.title}>Платежи и бонусы</Text>
      </View>

      <BranchSelector compact />

      <View style={styles.segment} accessibilityRole="tablist">
        {(['payments', 'bonuses'] as Tab[]).map((t) => (
          <Pressable
            key={t}
            onPress={() => setTab(t)}
            style={[styles.segmentItem, tab === t && styles.segmentActive]}
            accessibilityRole="tab"
            accessibilityState={{ selected: tab === t }}
          >
            <Text style={[styles.segmentText, tab === t && styles.segmentTextActive]}>
              {t === 'payments' ? 'Платежи' : 'Бонусы'}
            </Text>
          </Pressable>
        ))}
      </View>

      {!bound ? (
        <EmptyState
          title="Профиль пациента не подтверждён"
          description="Финансовые данные доступны только после привязки к карте пациента MyDoc."
        />
      ) : !branchId ? (
        <EmptyState title="Выберите филиал" description="Платежи и бонусы разных клиник не смешиваются." />
      ) : tab === 'payments' ? (
        <>
          <LocalDisclaimerBanner text="Оплата проводится через действующие интеграции клиники (Kaspi / WebKassa). Онлайн-списание в приложении не выполняется и не имитируется." />

          <SectionHeader title="Чеки из MyDoc" />
          {checksQuery.isLoading ? (
            <LoadingSkeleton count={1} height={60} />
          ) : checksQuery.isError ? (
            <ErrorState message={(checksQuery.error as Error).message} onRetry={() => checksQuery.refetch()} />
          ) : (checksQuery.data?.data ?? []).length === 0 ? (
            <Text style={styles.meta}>В MyDoc нет чеков по вашей карте в этом филиале.</Text>
          ) : (
            (checksQuery.data?.data ?? []).map((c) => (
              <Card key={c.id} style={styles.row}>
                <Receipt size={20} color={colors.mint} />
                <View style={{ flex: 1 }}>
                  <Text style={styles.itemTitle}>Чек № {c.number}</Text>
                  <Text style={styles.meta}>MyDoc · реальные данные</Text>
                </View>
                <Text style={styles.amount}>{formatKzt(c.money)}</Text>
              </Card>
            ))
          )}

          <SectionHeader title="История операций (DEMO)" />
          {demoPaymentsQuery.isLoading ? (
            <LoadingSkeleton count={2} height={60} />
          ) : demoPaymentsQuery.isError ? (
            <ErrorState message={(demoPaymentsQuery.error as Error).message} onRetry={() => demoPaymentsQuery.refetch()} />
          ) : (
            (demoPaymentsQuery.data?.data ?? []).map((p) => (
              <Card key={p.id} style={styles.row}>
                <Receipt size={20} color={colors.peachText} />
                <View style={{ flex: 1, gap: 2 }}>
                  <Text style={styles.itemTitle}>{p.title}</Text>
                  <Text style={styles.meta}>
                    {formatDateRu(p.record_date)} · {p.category}
                  </Text>
                  <Badge label="DEMO · не реальная операция" tone="warning" />
                </View>
                <Text style={styles.amount}>{formatKzt(p.amount ?? 0)}</Text>
              </Card>
            ))
          )}
        </>
      ) : (
        <>
          <LocalDisclaimerBanner text="DEMO — бонусная программа реализована локально (метода нет в MyDoc API v1.1). Баланс отдельный для каждого филиала." />
          {bonusesQuery.isLoading ? (
            <LoadingSkeleton count={3} height={60} />
          ) : bonusesQuery.isError ? (
            <ErrorState message={(bonusesQuery.error as Error).message} onRetry={() => bonusesQuery.refetch()} />
          ) : (
            <>
              <View style={styles.balanceCard}>
                <Gift size={22} color={colors.textOnPrimary} />
                <Text style={styles.balanceLabel}>Баланс в филиале «{selectedBranch?.name}»</Text>
                <Text style={styles.balanceValue}>{Math.round(bonusesQuery.data?.balance ?? 0)} бонусов</Text>
                <Text style={styles.balanceNote}>DEMO</Text>
              </View>
              {(bonusesQuery.data?.data ?? []).map((b) => (
                <Card key={b.id} style={styles.row}>
                  <View style={{ flex: 1, gap: 2 }}>
                    <Text style={styles.itemTitle}>{b.title}</Text>
                    <Text style={styles.meta}>
                      {formatDateRu(b.record_date)} · {b.category === 'accrual' ? 'Начисление' : 'Списание'}
                    </Text>
                  </View>
                  <Text style={[styles.amount, { color: (b.amount ?? 0) >= 0 ? colors.mint : colors.danger }]}>
                    {(b.amount ?? 0) >= 0 ? '+' : ''}
                    {Math.round(b.amount ?? 0)}
                  </Text>
                </Card>
              ))}
            </>
          )}
        </>
      )}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  topBar: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  backCircle: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
    ...shadows.subtle,
  },
  title: { ...typography.h2, color: colors.textPrimary, flex: 1 },
  segment: { flexDirection: 'row', backgroundColor: colors.surfaceMuted, borderRadius: radii.full, padding: 4 },
  segmentItem: { flex: 1, alignItems: 'center', paddingVertical: 10, borderRadius: radii.full, minHeight: 40 },
  segmentActive: { backgroundColor: colors.surface },
  segmentText: { ...typography.captionMedium, color: colors.textSecondary },
  segmentTextActive: { color: colors.primary },
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  itemTitle: { ...typography.bodyMedium, color: colors.textPrimary },
  meta: { ...typography.caption, color: colors.textSecondary },
  amount: { ...typography.bodyMedium, color: colors.textPrimary },
  balanceCard: {
    backgroundColor: colors.mint,
    borderRadius: radii.lg,
    padding: spacing.lg,
    gap: 4,
  },
  balanceLabel: { ...typography.caption, color: colors.textOnPrimary, opacity: 0.9 },
  balanceValue: { ...typography.h1, color: colors.textOnPrimary },
  balanceNote: { ...typography.micro, color: colors.textOnPrimary, opacity: 0.8 },
});
