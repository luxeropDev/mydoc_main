import React, { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import { Sparkles } from 'lucide-react-native';
import { BranchSelector } from '../../../src/components/domain/BranchSelector';
import { AppointmentCard } from '../../../src/components/domain/DomainCards';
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
import { useSessionStore } from '../../../src/store/useSessionStore';
import { colors, radii, spacing, typography } from '../../../src/theme/tokens';
import { formatDateRu, getNowAlmatyMinute } from '../../../src/utils/formatters';

type HistoryTab = 'visits' | 'exams' | 'smart_visit';

export default function PatientHistoryScreen() {
  const router = useRouter();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const session = useSessionStore((s) => s.session);
  const [tab, setTab] = useState<HistoryTab>('visits');

  const journalQuery = useQuery({
    queryKey: ['journal', 'patient-history', selectedBranch?.id, session?.patient_id],
    queryFn: () =>
      api.getJournal({
        branch_id: selectedBranch?.id,
        patient_id: session?.patient_id ?? undefined,
        rec_status: 1,
      }),
    enabled: Boolean(selectedBranch?.id),
  });

  const examsQuery = useQuery({
    queryKey: ['patient-seeing', selectedBranch?.id, session?.patient_id],
    queryFn: () =>
      api.getPatientSeeing({
        branch_id: selectedBranch?.id,
        patient_id: session?.patient_id ?? undefined,
      }),
    enabled: Boolean(selectedBranch?.id) && tab === 'exams',
  });

  const smartVisitsQuery = useQuery({
    queryKey: ['smart-visits', 'history', selectedBranch?.id],
    queryFn: () => api.listSmartVisits({ branch_id: selectedBranch?.id }),
    enabled: Boolean(selectedBranch?.id) && tab === 'smart_visit',
  });

  const visits = journalQuery.data ?? [];
  // Split by the current Asia/Almaty minute and order chronologically (journal is ordered by update time).
  const nowMinute = getNowAlmatyMinute();
  const key = (v: (typeof visits)[number]) => `${v.day ?? ''} ${v.time_from ?? '23:59'}`;
  const upcoming = visits.filter((v) => !v.day || key(v) >= nowMinute).sort((a, b) => key(a).localeCompare(key(b)));
  const past = visits.filter((v) => v.day && key(v) < nowMinute).sort((a, b) => key(b).localeCompare(key(a)));

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text style={styles.title}>Медицинская история</Text>
      </View>

      <BranchSelector compact />

      <View style={styles.segment}>
        <TabChip label="Записи" active={tab === 'visits'} onPress={() => setTab('visits')} />
        <TabChip label="Осмотры" active={tab === 'exams'} onPress={() => setTab('exams')} />
        <TabChip label="Smart Visit" active={tab === 'smart_visit'} onPress={() => setTab('smart_visit')} />
      </View>

      {tab === 'visits' ? (
        journalQuery.isLoading ? (
          <LoadingSkeleton count={3} height={110} />
        ) : journalQuery.isError ? (
          <ErrorState
            message={(journalQuery.error as Error).message}
            onRetry={() => journalQuery.refetch()}
          />
        ) : visits.length === 0 ? (
          <EmptyState
            title="Записей пока нет"
            description="Записи, созданные в этом филиале MyDoc, появятся здесь автоматически."
            actionLabel="Записаться на приём"
            onAction={() => router.push('/(patient)/(tabs)/booking')}
          />
        ) : (
          <View style={{ gap: spacing.md }}>
            {upcoming.length > 0 ? (
              <View style={{ gap: spacing.sm }}>
                <Text style={styles.groupTitle}>Предстоящие ({upcoming.length})</Text>
                {upcoming.map((item) => (
                  <AppointmentCard
                    key={item.id}
                    item={item}
                    onPress={() =>
                      router.push({
                        pathname: '/(patient)/appointment-detail',
                        params: { id: String(item.id), branchId: String(item.branch_id) },
                      })
                    }
                  />
                ))}
              </View>
            ) : null}

            {past.length > 0 ? (
              <View style={{ gap: spacing.sm }}>
                <Text style={styles.groupTitle}>Прошедшие ({past.length})</Text>
                {past.map((item) => (
                  <AppointmentCard
                    key={item.id}
                    item={item}
                    onPress={() =>
                      router.push({
                        pathname: '/(patient)/appointment-detail',
                        params: { id: String(item.id), branchId: String(item.branch_id) },
                      })
                    }
                  />
                ))}
              </View>
            ) : null}
          </View>
        )
      ) : null}

      {tab === 'exams' ? (
        examsQuery.isLoading ? (
          <LoadingSkeleton count={2} height={100} />
        ) : examsQuery.isError ? (
          <ErrorState
            message={(examsQuery.error as Error).message}
            onRetry={() => examsQuery.refetch()}
          />
        ) : (examsQuery.data?.data ?? []).length === 0 ? (
          <EmptyState
            title="Доступных осмотров нет"
            description={
              examsQuery.data?.api_available === false
                ? 'Ресурс /patient-seeing (status=1) сейчас не возвращает данные для тестового подписчика.'
                : 'Завершённые осмотры из MyDoc (status=1) появятся здесь после приёма врача.'
            }
          />
        ) : (
          <View style={{ gap: spacing.sm }}>
            {(examsQuery.data?.data ?? []).map((exam) => (
              <Card key={exam.id} style={{ gap: spacing.xs }}>
                <View style={styles.rowBetween}>
                  <Text style={styles.examTitle}>Осмотр #{exam.id}</Text>
                  <Badge label="MyDoc · status=1" tone="success" />
                </View>
                <Text style={styles.metaText}>
                  Дата: {exam.create_date || 'Не указана'} · Врач ID #{exam.user_id}
                </Text>
                {exam.details.map((d) => (
                  <View key={d.detail_id} style={styles.examDetail}>
                    <Text style={styles.detailGroup}>{d.group_name}</Text>
                    <Text style={styles.detailData}>{d.data || '—'}</Text>
                  </View>
                ))}
              </Card>
            ))}
          </View>
        )
      ) : null}

      {tab === 'smart_visit' ? (
        smartVisitsQuery.isLoading ? (
          <LoadingSkeleton count={2} height={90} />
        ) : (smartVisitsQuery.data ?? []).length === 0 ? (
          <EmptyState
            title="Анкет Smart Visit пока нет"
            description="Подготовьте структурированное резюме жалоб и вопросов до визита к врачу."
            actionLabel="Заполнить анкету"
            onAction={() => router.push('/(patient)/smart-visit-form')}
          />
        ) : (
          <View style={{ gap: spacing.sm }}>
            {(smartVisitsQuery.data ?? []).map((sv) => (
              <Card
                key={sv.id}
                onPress={() =>
                  router.push({ pathname: '/(patient)/smart-visit-result', params: { id: sv.id } })
                }
                style={{ gap: 6 }}
              >
                <View style={styles.rowBetween}>
                  <View style={styles.rowIcon}>
                    <Sparkles size={15} color={colors.primary} />
                    <Text style={styles.examTitle} numberOfLines={1}>
                      {sv.brief.reason_for_visit}
                    </Text>
                  </View>
                  <Badge label="Локально" tone="info" />
                </View>
                <Text style={styles.metaText} numberOfLines={2}>
                  {sv.brief.patient_complaints}
                </Text>
                <Text style={styles.metaText}>
                  {sv.visit_date ? formatDateRu(sv.visit_date) : sv.created_at}
                </Text>
              </Card>
            ))}
          </View>
        )
      ) : null}
    </ScreenContainer>
  );
}

function TabChip({ label, active, onPress }: { label: string; active: boolean; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} style={[styles.segBtn, active && styles.segActive]}>
      <Text style={[styles.segText, active && styles.segTextActive]}>{label}</Text>
    </Pressable>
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
  segment: {
    flexDirection: 'row',
    backgroundColor: colors.surfaceMuted,
    borderRadius: radii.md,
    padding: 4,
  },
  segBtn: {
    flex: 1,
    paddingVertical: 9,
    borderRadius: radii.sm,
    alignItems: 'center',
  },
  segActive: {
    backgroundColor: colors.surface,
  },
  segText: {
    ...typography.captionMedium,
    color: colors.textSecondary,
  },
  segTextActive: {
    color: colors.primaryDark,
  },
  groupTitle: {
    ...typography.h3,
    color: colors.textPrimary,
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
  examTitle: {
    ...typography.h3,
    color: colors.textPrimary,
    flexShrink: 1,
  },
  metaText: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  examDetail: {
    backgroundColor: colors.background,
    borderRadius: radii.sm,
    padding: spacing.sm,
    marginTop: 4,
  },
  detailGroup: {
    ...typography.captionMedium,
    color: colors.primaryDark,
  },
  detailData: {
    ...typography.caption,
    color: colors.textPrimary,
    marginTop: 2,
  },
});
