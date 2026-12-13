import React, { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, Sparkles, Trash2 } from 'lucide-react-native';
import { Badge, StatusPill } from '../../src/components/ui/Badge';
import { Button } from '../../src/components/ui/Button';
import { Card } from '../../src/components/ui/Card';
import { ErrorState, LoadingSkeleton, ScreenContainer } from '../../src/components/ui/Feedback';
import { api } from '../../src/services/api';
import { useBranchStore } from '../../src/store/useBranchStore';
import { colors, spacing, typography } from '../../src/theme/tokens';
import { formatDateRu, formatKzt, statusColorKey } from '../../src/utils/formatters';

export default function AppointmentDetailScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const params = useLocalSearchParams<{ id?: string; branchId?: string }>();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const [confirmCancel, setConfirmCancel] = useState(false);
  const [cancelError, setCancelError] = useState<string | null>(null);

  const apptId = Number(params.id || 0);
  const branchId = Number(params.branchId || selectedBranch?.id || 0);

  const journalQuery = useQuery({
    queryKey: ['journal', 'detail', branchId, apptId],
    queryFn: () => api.getJournal({ branch_id: branchId || undefined, rec_status: 1 }),
    enabled: apptId > 0,
  });

  const item = (journalQuery.data ?? []).find((x) => x.id === apptId) ?? null;

  const cancelMutation = useMutation({
    mutationFn: () => api.cancelAppointment(apptId, branchId || undefined, 'Отмена из мобильного приложения MyDoc'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['journal'] });
      queryClient.invalidateQueries({ queryKey: ['booking-availability'] });
      router.back();
    },
    onError: (err: Error) => setCancelError(err.message),
  });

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
        <ErrorState title="Запись не найдена" message="Возможно, запись уже отменена или относится к другому филиалу." />
      ) : (
        <>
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

          {cancelError ? <Text style={styles.errorText}>{cancelError}</Text> : null}

          {!confirmCancel ? (
            <Button
              title="Отменить запись (MyDoc API)"
              variant="outline"
              onPress={() => setConfirmCancel(true)}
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
                  style={{ flex: 1 }}
                />
                <Button
                  title="Отменить"
                  variant="danger"
                  loading={cancelMutation.isPending}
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
