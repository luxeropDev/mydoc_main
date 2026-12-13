import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import { ChevronRight, Sparkles } from 'lucide-react-native';
import { BranchSelector } from '../../../src/components/domain/BranchSelector';
import { Badge } from '../../../src/components/ui/Badge';
import { Card } from '../../../src/components/ui/Card';
import {
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  ScreenContainer,
} from '../../../src/components/ui/Feedback';
import { api } from '../../../src/services/api';
import { useBranchStore } from '../../../src/store/useBranchStore';
import { colors, spacing, typography } from '../../../src/theme/tokens';

const STATUS_LABEL: Record<string, { label: string; tone: 'warning' | 'info' | 'success' }> = {
  submitted: { label: 'Новая анкета', tone: 'warning' },
  reviewed: { label: 'Просмотрено', tone: 'info' },
  confirmed: { label: 'Подтверждено врачом', tone: 'success' },
};

export default function DoctorSmartVisitListScreen() {
  const router = useRouter();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);

  const query = useQuery({
    queryKey: ['smart-visits', 'doctor', selectedBranch?.id],
    queryFn: () => api.listSmartVisits({ branch_id: selectedBranch?.id }),
    enabled: Boolean(selectedBranch?.id),
  });

  const items = query.data ?? [];

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text style={styles.title}>Smart Visit Briefs</Text>
        <Badge label="До приёма" tone="primary" />
      </View>

      <Text style={styles.subtitle}>
        Структурированные анкеты пациентов, заполненные до визита. Исходные слова пациента всегда доступны для сверки.
      </Text>

      <BranchSelector compact />

      {query.isLoading ? (
        <LoadingSkeleton count={3} height={96} />
      ) : query.isError ? (
        <ErrorState message={(query.error as Error).message} onRetry={() => query.refetch()} />
      ) : items.length === 0 ? (
        <EmptyState
          title="Анкет Smart Visit пока нет"
          description="Когда пациент заполнит анкету подготовки к приёму в этом филиале, она сразу появится здесь."
        />
      ) : (
        <View style={{ gap: spacing.sm }}>
          {items.map((sv) => {
            const st = STATUS_LABEL[sv.status] ?? STATUS_LABEL.submitted;
            return (
              <Card
                key={sv.id}
                onPress={() =>
                  router.push({
                    pathname: '/(doctor)/smart-visit-brief',
                    params: { id: sv.id },
                  })
                }
                style={{ gap: 6 }}
              >
                <View style={styles.rowBetween}>
                  <View style={styles.rowIcon}>
                    <Sparkles size={16} color={colors.primary} />
                    <Text style={styles.patientName}>{sv.patient_name}</Text>
                  </View>
                  <Badge label={st.label} tone={st.tone} />
                </View>
                <Text style={styles.reason}>{sv.brief.reason_for_visit}</Text>
                <Text style={styles.complaints} numberOfLines={2}>
                  {sv.brief.patient_complaints}
                </Text>
                <View style={styles.footer}>
                  <Text style={styles.meta}>
                    {sv.visit_date || sv.created_at}
                    {sv.appointment_id ? ` · Запись #${sv.appointment_id}` : ''}
                  </Text>
                  <ChevronRight size={16} color={colors.textMuted} />
                </View>
              </Card>
            );
          })}
        </View>
      )}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  title: {
    ...typography.h1,
    color: colors.textPrimary,
  },
  subtitle: {
    ...typography.caption,
    color: colors.textSecondary,
    lineHeight: 19,
  },
  rowBetween: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.xs,
  },
  rowIcon: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    flex: 1,
  },
  patientName: {
    ...typography.h3,
    color: colors.textPrimary,
  },
  reason: {
    ...typography.bodyMedium,
    fontWeight: '600',
    color: colors.primaryDark,
  },
  complaints: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  footer: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingTop: 6,
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  meta: {
    ...typography.micro,
    color: colors.textMuted,
  },
});
