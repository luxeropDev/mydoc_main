import React, { useMemo, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, CalendarClock, CheckCircle2, Sparkles, Trash2 } from 'lucide-react-native';
import { Badge, StatusPill } from '../../src/components/ui/Badge';
import { Button } from '../../src/components/ui/Button';
import { Card } from '../../src/components/ui/Card';
import { ErrorState, LoadingSkeleton, ScreenContainer } from '../../src/components/ui/Feedback';
import { api, ApiError } from '../../src/services/api';
import {
  cancelAppointmentReminder,
  scheduleAppointmentReminder,
} from '../../src/services/notifications';
import { useBranchStore } from '../../src/store/useBranchStore';
import { useSessionStore } from '../../src/store/useSessionStore';
import { colors, radii, spacing, typography } from '../../src/theme/tokens';
import { formatDateRu, formatKzt, statusColorKey } from '../../src/utils/formatters';

export default function AppointmentDetailScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const params = useLocalSearchParams<{ id?: string; branchId?: string }>();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const notificationsEnabled = useSessionStore((s) => s.notificationsEnabled);

  const [confirmCancel, setConfirmCancel] = useState(false);
  const [cancelError, setCancelError] = useState<string | null>(null);

  // Reschedule state
  const [showReschedule, setShowReschedule] = useState(false);
  const [rescheduleDate, setRescheduleDate] = useState<string | undefined>(undefined);
  const [rescheduleSlot, setRescheduleSlot] = useState<string | null>(null);
  const [rescheduleError, setRescheduleError] = useState<string | null>(null);
  const [rescheduleSuccess, setRescheduleSuccess] = useState<string | null>(null);

  const apptId = Number(params.id || 0);
  const branchId = Number(params.branchId || selectedBranch?.id || 0);

  const journalQuery = useQuery({
    queryKey: ['journal', 'detail', branchId, apptId],
    queryFn: ({ signal }) =>
      api.getJournal({ branch_id: branchId || undefined, rec_status: 1 }, signal),
    enabled: apptId > 0,
  });

  const item = (journalQuery.data ?? []).find((x) => x.id === apptId) ?? null;

  const serviceIdsCsv = useMemo(() => {
    if (!item?.details?.length) return '';
    return item.details.map((d) => String(d.service_id)).join(',');
  }, [item]);

  const effectiveBranchId = item?.branch_id || branchId;

  const availabilityQuery = useQuery({
    queryKey: [
      'booking-availability',
      'reschedule',
      effectiveBranchId,
      serviceIdsCsv,
      item?.master_id,
      rescheduleDate ?? '',
    ],
    queryFn: ({ signal }) =>
      api.getBookingAvailability(
        effectiveBranchId,
        serviceIdsCsv,
        item!.master_id,
        rescheduleDate,
        signal,
      ),
    enabled: Boolean(showReschedule && effectiveBranchId && serviceIdsCsv && item?.master_id),
    staleTime: 0,
  });

  const activeDate = rescheduleDate ?? availabilityQuery.data?.date ?? undefined;
  const availableDates = availabilityQuery.data?.available_dates ?? [];
  const availableSlots = availabilityQuery.data?.slots ?? [];

  const rescheduleMutation = useMutation({
    mutationFn: () => {
      if (!item || !activeDate || !rescheduleSlot) {
        throw new Error('Выберите новую дату и свободное время.');
      }
      return api.rescheduleAppointment(item.id, {
        day: activeDate,
        time_from: rescheduleSlot,
        master_id: item.master_id,
        service_ids: serviceIdsCsv,
        branch_id: effectiveBranchId || undefined,
      });
    },
    onSuccess: async (updated) => {
      setRescheduleError(null);
      setShowReschedule(false);
      setRescheduleSlot(null);
      setRescheduleSuccess(
        `Запись успешно перенесена на ${formatDateRu(updated.day || activeDate)}, ${updated.time_from || rescheduleSlot}.`,
      );
      if (notificationsEnabled && item) {
        await scheduleAppointmentReminder({
          appointmentId: item.id,
          day: updated.day || activeDate,
          timeFrom: updated.time_from || rescheduleSlot,
          doctorName: item.doctor_name,
          serviceName: item.details?.[0]?.service_name ?? null,
        });
      }
      await queryClient.invalidateQueries({ queryKey: ['journal'] });
      await queryClient.invalidateQueries({ queryKey: ['booking-availability'] });
      await queryClient.invalidateQueries({ queryKey: ['doctor-schedule'] });
    },
    onError: (err: Error) => {
      if (err instanceof ApiError && err.code === 'SLOT_ALREADY_TAKEN') {
        setRescheduleError(`${err.message} Пожалуйста, выберите другой свободный слот.`);
        setRescheduleSlot(null);
        void availabilityQuery.refetch();
      } else {
        setRescheduleError(err.message);
      }
    },
  });

  const cancelMutation = useMutation({
    mutationFn: () =>
      api.cancelAppointment(apptId, effectiveBranchId || undefined, 'Отмена из мобильного приложения MyDoc'),
    onSuccess: async () => {
      await cancelAppointmentReminder(apptId);
      await queryClient.invalidateQueries({ queryKey: ['journal'] });
      await queryClient.invalidateQueries({ queryKey: ['booking-availability'] });
      await queryClient.invalidateQueries({ queryKey: ['doctor-schedule'] });
      router.back();
    },
    onError: (err: Error) => setCancelError(err.message),
  });

  const handleOpenReschedule = () => {
    setRescheduleError(null);
    setRescheduleSuccess(null);
    setConfirmCancel(false);
    setRescheduleDate(undefined);
    setRescheduleSlot(null);
    setShowReschedule((prev) => !prev);
  };

  return (
    <ScreenContainer edges={['top', 'bottom']}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={styles.backBtn} hitSlop={8}>
          <ArrowLeft size={20} color={colors.textPrimary} />
          <Text style={styles.backText}>Назад</Text>
        </Pressable>
        <Badge label={`Запись #${apptId}`} tone="neutral" />
      </View>

      <Text style={styles.title}>Детали приёма</Text>

      {journalQuery.isLoading ? (
        <LoadingSkeleton count={2} height={110} />
      ) : journalQuery.isError ? (
        <ErrorState
          message={(journalQuery.error as Error).message}
          onRetry={() => journalQuery.refetch()}
        />
      ) : !item ? (
        <ErrorState
          title="Запись не найдена"
          message="Возможно, запись уже отменена или относится к другому филиалу."
        />
      ) : (
        <>
          {rescheduleSuccess ? (
            <Card style={styles.successBanner}>
              <CheckCircle2 size={18} color={colors.success} />
              <Text style={styles.successText}>{rescheduleSuccess}</Text>
            </Card>
          ) : null}

          <Card style={{ gap: spacing.sm }}>
            <View style={styles.rowBetween}>
              <Text style={styles.dateTitle}>{formatDateRu(item.day)}</Text>
              <StatusPill label={item.status_label} tone={statusColorKey(item.status)} />
            </View>
            <Text style={styles.meta}>
              Время: {item.time_from || '--:--'} {item.time_to ? `– ${item.time_to}` : ''}
            </Text>
            <Text style={styles.meta}>
              Врач: {item.doctor_name || `ID #${item.master_id}`}
            </Text>
            {item.comment ? <Text style={styles.meta}>Комментарий: {item.comment}</Text> : null}

            <View style={styles.divider} />
            <Text style={styles.sectionLabel}>Услуги</Text>
            {(item.details ?? []).map((d) => (
              <View key={d.detail_id} style={styles.rowBetween}>
                <Text style={styles.serviceName}>
                  {d.service_name || `Услуга #${d.service_id}`}
                </Text>
                <Text style={styles.price}>{formatKzt(d.cost)}</Text>
              </View>
            ))}
          </Card>

          <Button
            title="Заполнить Smart Visit для этого приёма"
            onPress={() =>
              router.push({
                pathname: '/(patient)/smart-visit-form',
                params: {
                  appointmentId: String(item.id),
                  doctorId: String(item.master_id),
                  doctorName: item.doctor_name ?? '',
                  visitDate: item.day ?? '',
                },
              })
            }
            leftIcon={<Sparkles size={18} color={colors.textOnPrimary} />}
          />

          {serviceIdsCsv ? (
            <Button
              title={showReschedule ? 'Скрыть выбор нового времени' : 'Перенести запись'}
              variant="secondary"
              onPress={handleOpenReschedule}
              disabled={rescheduleMutation.isPending || cancelMutation.isPending}
              leftIcon={<CalendarClock size={18} color={colors.primaryDark} />}
            />
          ) : null}

          {showReschedule ? (
            <Card style={styles.rescheduleCard}>
              <Text style={styles.rescheduleTitle}>Перенос записи #{item.id}</Text>
              <Text style={styles.meta}>
                Выберите новую доступную дату и время. Изменение выполняется напрямую в MyDoc API (PATCH /appointments/{item.id}).
              </Text>

              {availabilityQuery.isLoading ? (
                <LoadingSkeleton count={2} height={48} />
              ) : availabilityQuery.isError ? (
                <ErrorState
                  message={(availabilityQuery.error as Error).message}
                  onRetry={() => availabilityQuery.refetch()}
                />
              ) : availableDates.length === 0 ? (
                <Text style={styles.meta}>
                  Нет доступных дат для переноса у данного врача. Попробуйте позже.
                </Text>
              ) : (
                <>
                  <Text style={styles.sectionLabel}>1. Выберите дату</Text>
                  <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.dateRow}>
                    {availableDates.slice(0, 14).map((d) => {
                      const active = activeDate === d;
                      return (
                        <Pressable
                          key={d}
                          onPress={() => {
                            setRescheduleDate(d);
                            setRescheduleSlot(null);
                            setRescheduleError(null);
                          }}
                          style={[styles.dateChip, active && styles.dateChipActive]}
                        >
                          <Text style={[styles.dateChipText, active && styles.dateChipTextActive]}>
                            {formatDateRu(d)}
                          </Text>
                        </Pressable>
                      );
                    })}
                  </ScrollView>

                  <Text style={styles.sectionLabel}>2. Выберите время</Text>
                  {availableSlots.length === 0 ? (
                    <Text style={styles.meta}>
                      На выбранную дату нет свободных слотов. Выберите другую дату.
                    </Text>
                  ) : (
                    <View style={styles.slotGrid}>
                      {availableSlots.map((slot) => {
                        const active = rescheduleSlot === slot.from_time;
                        return (
                          <Pressable
                            key={slot.from_time}
                            onPress={() => {
                              setRescheduleSlot(slot.from_time);
                              setRescheduleError(null);
                            }}
                            style={[styles.slotChip, active && styles.slotChipActive]}
                          >
                            <Text style={[styles.slotChipText, active && styles.slotChipTextActive]}>
                              {slot.from_time}
                            </Text>
                          </Pressable>
                        );
                      })}
                    </View>
                  )}
                </>
              )}

              {rescheduleError ? <Text style={styles.errorText}>{rescheduleError}</Text> : null}

              <View style={styles.cancelActions}>
                <Button
                  title="Отмена"
                  variant="outline"
                  onPress={() => {
                    setShowReschedule(false);
                    setRescheduleError(null);
                  }}
                  disabled={rescheduleMutation.isPending}
                  style={{ flex: 1 }}
                />
                <Button
                  title="Подтвердить перенос"
                  loading={rescheduleMutation.isPending}
                  disabled={!activeDate || !rescheduleSlot || rescheduleMutation.isPending}
                  onPress={() => rescheduleMutation.mutate()}
                  style={{ flex: 1 }}
                />
              </View>
            </Card>
          ) : null}

          {cancelError ? <Text style={styles.errorText}>{cancelError}</Text> : null}

          {!confirmCancel ? (
            <Button
              title="Отменить запись (MyDoc API)"
              variant="outline"
              disabled={rescheduleMutation.isPending || cancelMutation.isPending}
              onPress={() => {
                setShowReschedule(false);
                setConfirmCancel(true);
              }}
              leftIcon={<Trash2 size={18} color={colors.danger} />}
            />
          ) : (
            <Card style={styles.cancelBox}>
              <Text style={styles.cancelTitle}>Подтвердите отмену записи #{item.id}</Text>
              <Text style={styles.meta}>
                Запись будет отменена в MyDoc (soft delete, слот освободится).
              </Text>
              <View style={styles.cancelActions}>
                <Button
                  title="Нет, оставить"
                  variant="outline"
                  onPress={() => setConfirmCancel(false)}
                  disabled={cancelMutation.isPending}
                  style={{ flex: 1 }}
                />
                <Button
                  title="Отменить"
                  variant="danger"
                  loading={cancelMutation.isPending}
                  disabled={cancelMutation.isPending}
                  onPress={() => cancelMutation.mutate()}
                  style={{ flex: 1 }}
                />
              </View>
            </Card>
          )}
        </>
      )}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  topBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  backBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingVertical: 6,
  },
  backText: {
    ...typography.bodyMedium,
    color: colors.textPrimary,
  },
  title: {
    ...typography.h1,
    color: colors.textPrimary,
  },
  successBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    backgroundColor: colors.successBg,
    borderColor: colors.success,
  },
  successText: {
    ...typography.captionMedium,
    color: colors.success,
    flex: 1,
  },
  rowBetween: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.sm,
  },
  dateTitle: {
    ...typography.h3,
    color: colors.textPrimary,
  },
  meta: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  divider: {
    height: 1,
    backgroundColor: colors.border,
    marginVertical: 4,
  },
  sectionLabel: {
    ...typography.captionMedium,
    color: colors.primaryDark,
  },
  serviceName: {
    ...typography.body,
    color: colors.textPrimary,
    flex: 1,
  },
  price: {
    ...typography.bodyMedium,
    fontWeight: '700',
    color: colors.primaryDark,
  },
  rescheduleCard: {
    gap: spacing.sm,
    borderColor: colors.primaryLight,
  },
  rescheduleTitle: {
    ...typography.h3,
    color: colors.primaryDark,
  },
  dateRow: {
    gap: spacing.xs,
    paddingVertical: 4,
  },
  dateChip: {
    paddingHorizontal: spacing.sm,
    paddingVertical: 8,
    borderRadius: radii.md,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.background,
  },
  dateChipActive: {
    backgroundColor: colors.primary,
    borderColor: colors.primary,
  },
  dateChipText: {
    ...typography.captionMedium,
    color: colors.textPrimary,
  },
  dateChipTextActive: {
    color: colors.textOnPrimary,
  },
  slotGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing.xs,
  },
  slotChip: {
    paddingHorizontal: spacing.md,
    paddingVertical: 9,
    borderRadius: radii.md,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.background,
  },
  slotChipActive: {
    backgroundColor: colors.primary,
    borderColor: colors.primary,
  },
  slotChipText: {
    ...typography.captionMedium,
    color: colors.textPrimary,
  },
  slotChipTextActive: {
    color: colors.textOnPrimary,
  },
  cancelBox: {
    gap: spacing.sm,
    borderColor: colors.danger,
    backgroundColor: colors.dangerBg,
  },
  cancelTitle: {
    ...typography.h3,
    color: colors.danger,
  },
  cancelActions: {
    flexDirection: 'row',
    gap: spacing.sm,
  },
  errorText: {
    ...typography.caption,
    color: colors.danger,
  },
});
