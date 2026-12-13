import React, { useMemo, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import { SafeAreaView } from 'react-native-safe-area-context';
import { BranchSelector } from '../../../src/components/domain/BranchSelector';
import { Badge, StatusPill } from '../../../src/components/ui/Badge';
import { Card } from '../../../src/components/ui/Card';
import {
  Avatar,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
} from '../../../src/components/ui/Feedback';
import { api } from '../../../src/services/api';
import { useBranchStore } from '../../../src/store/useBranchStore';
import { useSessionStore } from '../../../src/store/useSessionStore';
import { colors, radii, shadows, spacing, typography } from '../../../src/theme/tokens';
import {
  formatDateRu,
  getTodayAlmatyIso,
  statusColorKey,
} from '../../../src/utils/formatters';

function getGreeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return 'Доброе утро,';
  if (hour < 18) return 'Добрый день,';
  return 'Добрый вечер,';
}

export default function DoctorScheduleScreen() {
  const router = useRouter();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const { session, selectedDoctorId, selectedDoctorName, setActiveDoctor } = useSessionStore();
  const [dateFilter, setDateFilter] = useState<'all' | 'today'>('all');

  const todayIso = getTodayAlmatyIso();

  const staffQuery = useQuery({
    queryKey: ['doctor-staff', selectedBranch?.id],
    queryFn: () => api.getDoctorStaff(selectedBranch!.id),
    enabled: Boolean(selectedBranch?.id),
  });

  const scheduleQuery = useQuery({
    queryKey: ['doctor-schedule', selectedBranch?.id, selectedDoctorId, dateFilter],
    queryFn: () =>
      api.getDoctorSchedule({
        branch_id: selectedBranch!.id,
        master_id: selectedDoctorId ?? undefined,
        day: dateFilter === 'today' ? todayIso : undefined,
      }),
    enabled: Boolean(selectedBranch?.id),
  });

  const smartVisitsQuery = useQuery({
    queryKey: ['smart-visits', 'doctor-count', selectedBranch?.id],
    queryFn: () => api.listSmartVisits({ branch_id: selectedBranch?.id }),
    enabled: Boolean(selectedBranch?.id),
  });

  const protocolsQuery = useQuery({
    queryKey: ['protocols', 'doctor-count', selectedBranch?.id],
    queryFn: () => api.listProtocols({ branch_id: selectedBranch?.id }),
    enabled: Boolean(selectedBranch?.id),
  });

  const appointments = scheduleQuery.data?.appointments ?? [];
  const worktime = scheduleQuery.data?.worktime ?? [];
  const smartVisits = smartVisitsQuery.data ?? [];
  const protocols = protocolsQuery.data ?? [];

  const smartVisitByAppt = useMemo(() => {
    const map = new Map<number, string>();
    smartVisits.forEach((sv) => {
      if (sv.appointment_id) map.set(sv.appointment_id, sv.id);
    });
    return map;
  }, [smartVisits]);

  const doctorDisplayName = selectedDoctorName || session?.display_name || 'Врач';

  return (
    <View style={styles.root}>
      <ScrollView
        showsVerticalScrollIndicator={false}
        contentContainerStyle={styles.scrollContent}
      >
        {/* Deep Mint Doctor Header (PDF Page 4) */}
        <View style={styles.mintHeader}>
          <SafeAreaView edges={['top']} style={styles.mintHeaderInner}>
            <View style={styles.headerTopRow}>
              <BranchSelector variant="doctor" />
              <Avatar name={doctorDisplayName} size={42} tone="mint" />
            </View>

            <View style={styles.greetingWrap}>
              <Text style={styles.greeting}>{getGreeting()}</Text>
              <Text style={styles.doctorName} numberOfLines={2}>
                {doctorDisplayName}
              </Text>
            </View>

            <View style={styles.kpiRow}>
              <View style={styles.kpiCardGlass}>
                <Text style={styles.kpiValWhite}>{appointments.length}</Text>
                <Text style={styles.kpiLabelWhite}>приёмов</Text>
              </View>
              <Pressable
                onPress={() => router.push('/(doctor)/(tabs)/smart-visit')}
                style={styles.kpiCardGlass}
              >
                <Text style={styles.kpiValWhite}>{smartVisits.length}</Text>
                <Text style={styles.kpiLabelWhite}>анкеты</Text>
              </Pressable>
              <Pressable
                onPress={() => router.push('/(doctor)/(tabs)/protocols')}
                style={styles.kpiCardHighlight}
              >
                <Text style={styles.kpiValCrimson}>{protocols.length}</Text>
                <Text style={styles.kpiLabelCrimson}>протокола</Text>
              </Pressable>
            </View>
          </SafeAreaView>
        </View>

        <View style={styles.body}>
          {/* Date filter chips */}
          <View style={styles.filterRow}>
            <Pressable
              onPress={() => setDateFilter('all')}
              style={[styles.filterChip, dateFilter === 'all' && styles.filterChipActive]}
            >
              <Text style={[styles.filterText, dateFilter === 'all' && styles.filterTextActive]}>
                Все даты
              </Text>
            </Pressable>
            <Pressable
              onPress={() => setDateFilter('today')}
              style={[styles.filterChip, dateFilter === 'today' && styles.filterChipActive]}
            >
              <Text style={[styles.filterText, dateFilter === 'today' && styles.filterTextActive]}>
                Сегодня · {formatDateRu(todayIso)}
              </Text>
            </Pressable>
          </View>

          {/* Doctor staff filter */}
          {(staffQuery.data ?? []).length > 0 ? (
            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              contentContainerStyle={styles.staffRow}
            >
              <Pressable
                onPress={() => setActiveDoctor(null, null)}
                style={[styles.staffChip, selectedDoctorId === null && styles.staffChipActive]}
              >
                <Text
                  style={[styles.staffText, selectedDoctorId === null && styles.staffTextActive]}
                >
                  Все врачи филиала
                </Text>
              </Pressable>
              {(staffQuery.data ?? []).map((doc) => {
                const active = selectedDoctorId === doc.id;
                return (
                  <Pressable
                    key={doc.id}
                    onPress={() => setActiveDoctor(doc.id, doc.fullname)}
                    style={[styles.staffChip, active && styles.staffChipActive]}
                  >
                    <Text style={[styles.staffText, active && styles.staffTextActive]}>
                      {doc.fullname}
                    </Text>
                  </Pressable>
                );
              })}
            </ScrollView>
          ) : null}

          {!selectedBranch ? (
            <EmptyState
              title="Выберите филиал"
              description="Выберите клинику в верхней панели для загрузки расписания."
            />
          ) : scheduleQuery.isLoading ? (
            <LoadingSkeleton count={3} height={110} />
          ) : scheduleQuery.isError ? (
            <ErrorState
              message={(scheduleQuery.error as Error).message}
              onRetry={() => scheduleQuery.refetch()}
            />
          ) : appointments.length === 0 ? (
            <EmptyState
              title="Записей не найдено"
              description="MyDoc API не вернул активных записей по выбранному фильтру."
              actionLabel={dateFilter === 'today' ? 'Показать все даты' : undefined}
              onAction={dateFilter === 'today' ? () => setDateFilter('all') : undefined}
            />
          ) : (
            <View style={styles.timeline}>
              {appointments.map((appt) => {
                const firstService =
                  appt.details?.[0]?.service_name ||
                  (appt.details?.[0] ? `Услуга #${appt.details[0].service_id}` : 'Консультация');
                const hasSmartVisit = smartVisitByAppt.has(appt.id);
                return (
                  <View key={appt.id} style={styles.timelineRow}>
                    <View style={styles.timeCol}>
                      <Text style={styles.timeText}>{appt.time_from || '--:--'}</Text>
                      <Text style={styles.timeDay}>{appt.day ? appt.day.slice(5) : ''}</Text>
                    </View>
                    <Card
                      style={styles.timelineCard}
                      onPress={() =>
                        router.push({
                          pathname: '/(doctor)/patient-card',
                          params: {
                            patientId: String(appt.patient_id),
                            appointmentId: String(appt.id),
                            visitDate: appt.day ?? todayIso,
                          },
                        })
                      }
                    >
                      <View style={styles.cardTop}>
                        <Text style={styles.patientTitle} numberOfLines={1}>
                          Пациент #{appt.patient_id}
                        </Text>
                        <StatusPill
                          label={appt.status_label}
                          tone={statusColorKey(appt.status)}
                        />
                      </View>
                      <Text style={styles.serviceMeta} numberOfLines={2}>
                        {firstService}
                        {appt.doctor_name ? ` · ${appt.doctor_name}` : ''}
                      </Text>
                      <View style={styles.pillRow}>
                        {hasSmartVisit ? (
                          <Badge label="Анкета Smart Visit" tone="lavender" />
                        ) : null}
                        {appt.status === 5 ? (
                          <Badge label="Предоплата" tone="primary" />
                        ) : null}
                        <Badge label={`MyDoc №${appt.id}`} tone="neutral" />
                      </View>
                    </Card>
                  </View>
                );
              })}
            </View>
          )}

          {worktime.length > 0 ? (
            <View style={styles.wtSection}>
              <Text style={styles.wtHeading}>График смен (/worktime · {worktime.length})</Text>
              <View style={{ gap: spacing.xs }}>
                {worktime.slice(0, 4).map((wt) => (
                  <View key={wt.id} style={styles.wtRow}>
                    <Text style={styles.wtDay}>{formatDateRu(wt.day)}</Text>
                    <Text style={styles.wtTime}>
                      {wt.time_from || '--:--'} – {wt.time_to || '--:--'}
                    </Text>
                  </View>
                ))}
              </View>
            </View>
          ) : null}
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: colors.background,
  },
  scrollContent: {
    paddingBottom: spacing.xxl,
  },
  mintHeader: {
    backgroundColor: colors.mint,
    borderBottomLeftRadius: 28,
    borderBottomRightRadius: 28,
    paddingHorizontal: spacing.md,
    paddingBottom: spacing.lg,
  },
  mintHeaderInner: {
    gap: spacing.md,
    paddingTop: spacing.xs,
  },
  headerTopRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.sm,
  },
  greetingWrap: {
    gap: 2,
  },
  greeting: {
    ...typography.body,
    color: 'rgba(255, 255, 255, 0.78)',
  },
  doctorName: {
    ...typography.display,
    color: colors.textOnPrimary,
  },
  kpiRow: {
    flexDirection: 'row',
    gap: spacing.sm,
  },
  kpiCardGlass: {
    flex: 1,
    backgroundColor: 'rgba(255, 255, 255, 0.14)',
    borderRadius: radii.lg,
    padding: spacing.md,
    gap: 2,
  },
  kpiCardHighlight: {
    flex: 1,
    backgroundColor: colors.surface,
    borderRadius: radii.lg,
    padding: spacing.md,
    gap: 2,
  },
  kpiValWhite: {
    ...typography.h1,
    color: colors.textOnPrimary,
  },
  kpiLabelWhite: {
    ...typography.caption,
    color: 'rgba(255, 255, 255, 0.85)',
  },
  kpiValCrimson: {
    ...typography.h1,
    color: colors.primary,
  },
  kpiLabelCrimson: {
    ...typography.captionMedium,
    color: colors.primary,
  },
  body: {
    padding: spacing.md,
    gap: spacing.md,
  },
  filterRow: {
    flexDirection: 'row',
    gap: spacing.xs,
  },
  filterChip: {
    paddingHorizontal: spacing.md,
    paddingVertical: 9,
    borderRadius: radii.full,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  filterChipActive: {
    backgroundColor: colors.primary,
    borderColor: colors.primary,
  },
  filterText: {
    ...typography.captionMedium,
    color: colors.textSecondary,
  },
  filterTextActive: {
    color: colors.textOnPrimary,
  },
  staffRow: {
    gap: spacing.xs,
  },
  staffChip: {
    paddingHorizontal: spacing.md,
    paddingVertical: 7,
    borderRadius: radii.full,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  staffChipActive: {
    backgroundColor: colors.mint,
    borderColor: colors.mint,
  },
  staffText: {
    ...typography.captionMedium,
    color: colors.textSecondary,
  },
  staffTextActive: {
    color: colors.textOnPrimary,
  },
  timeline: {
    gap: spacing.sm + 2,
  },
  timelineRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: spacing.sm,
  },
  timeCol: {
    width: 52,
    paddingTop: spacing.sm,
    alignItems: 'flex-start',
  },
  timeText: {
    ...typography.bodyMedium,
    color: colors.textPrimary,
  },
  timeDay: {
    ...typography.micro,
    color: colors.textMuted,
  },
  timelineCard: {
    flex: 1,
    gap: spacing.xs,
  },
  cardTop: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.xs,
  },
  patientTitle: {
    ...typography.h3,
    color: colors.textPrimary,
    flex: 1,
  },
  serviceMeta: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  pillRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
    marginTop: 2,
  },
  wtSection: {
    gap: spacing.xs,
    marginTop: spacing.xs,
  },
  wtHeading: {
    ...typography.h3,
    color: colors.mint,
  },
  wtRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: colors.surface,
    borderRadius: radii.md,
    borderWidth: 1,
    borderStyle: 'dashed',
    borderColor: '#C5DAD4',
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
    ...shadows.subtle,
  },
  wtDay: {
    ...typography.captionMedium,
    color: colors.textPrimary,
  },
  wtTime: {
    ...typography.captionMedium,
    color: colors.mint,
  },
});
