import React, { useEffect, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import { Check, ChevronLeft, Star, Stethoscope } from 'lucide-react-native';
import { DateSelector, TimeSlotSelector } from '../../src/components/domain/DomainCards';
import { Button } from '../../src/components/ui/Button';
import { Card } from '../../src/components/ui/Card';
import {
  Avatar,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  ScreenContainer,
} from '../../src/components/ui/Feedback';
import { api } from '../../src/services/api';
import { useBookingStore } from '../../src/store/useBookingStore';
import { useBranchStore } from '../../src/store/useBranchStore';
import { colors, radii, shadows, spacing, typography } from '../../src/theme/tokens';
import { formatDateRu, formatDurationMinutes, formatKzt } from '../../src/utils/formatters';

export default function BookingSlotsScreen() {
  const router = useRouter();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const {
    selectedService,
    selectedDoctor,
    selectedDate,
    selectedSlot,
    setDate,
    setSlot,
  } = useBookingStore();

  const [requestedDate, setRequestedDate] = useState<string | undefined>(selectedDate ?? undefined);

  const availabilityQuery = useQuery({
    queryKey: [
      'booking-availability',
      selectedBranch?.id,
      selectedService?.id,
      selectedDoctor?.id,
      requestedDate ?? 'first',
    ],
    queryFn: () =>
      api.getBookingAvailability(
        selectedBranch!.id,
        String(selectedService!.id),
        selectedDoctor!.id,
        requestedDate,
      ),
    enabled: Boolean(selectedBranch?.id && selectedService?.id && selectedDoctor?.id),
  });

  const avail = availabilityQuery.data;

  useEffect(() => {
    if (avail?.date && avail.date !== selectedDate) {
      setDate(avail.date);
    }
  }, [avail?.date, selectedDate, setDate]);

  const handleChooseDate = (iso: string) => {
    setRequestedDate(iso);
    setDate(iso);
  };

  const price = selectedDoctor?.cost ?? selectedService?.cost;

  return (
    <View style={styles.root}>
      <ScreenContainer edges={['top']} contentStyle={{ paddingBottom: 110 }}>
        <View style={styles.headerRow}>
          <Pressable onPress={() => router.back()} style={styles.backCircle} accessibilityLabel="Назад">
            <ChevronLeft size={22} color={colors.textPrimary} />
          </Pressable>
          <View style={{ flex: 1 }}>
            <Text style={styles.stepLabel}>Шаг 2 из 3</Text>
            <Text style={styles.title}>Врач и время</Text>
          </View>
        </View>

        <View style={styles.progressTrack}>
          <View style={[styles.progressFill, { width: '68%' }]} />
        </View>

        {selectedService ? (
          <Card style={styles.serviceSummary}>
            <View style={styles.serviceIconBox}>
              <Stethoscope size={20} color={colors.lavender} />
            </View>
            <View style={{ flex: 1, gap: 2 }}>
              <Text style={styles.contextTitle}>{selectedService.name}</Text>
              <Text style={styles.contextMeta}>
                {formatDurationMinutes(selectedDoctor?.duration ?? selectedService.duration)} ·{' '}
                {selectedBranch?.short_name || selectedBranch?.name}
              </Text>
            </View>
            {price != null ? <Text style={styles.contextPrice}>{formatKzt(price)}</Text> : null}
          </Card>
        ) : null}

        {selectedDoctor ? (
          <Card style={styles.selectedDocCard}>
            <View style={styles.docHeader}>
              <Avatar name={selectedDoctor.fullname} size={50} tone="mint" />
              <View style={{ flex: 1, gap: 2 }}>
                <Text style={styles.docName}>{selectedDoctor.fullname}</Text>
                <Text style={styles.docPos}>{selectedDoctor.position || 'Специалист'}</Text>
                {selectedDoctor.rating != null && Number(selectedDoctor.rating) > 0 ? (
                  <View style={styles.metaRow}>
                    <Star size={13} color={colors.textPrimary} fill={colors.textPrimary} />
                    <Text style={styles.docMeta}>
                      {selectedDoctor.rating}
                      {selectedDoctor.reviews_count > 0
                        ? ` · ${selectedDoctor.reviews_count} отзывов`
                        : ''}
                    </Text>
                  </View>
                ) : null}
              </View>
              <View style={styles.checkBadge}>
                <Check size={15} color={colors.textOnPrimary} />
              </View>
            </View>
          </Card>
        ) : null}

        {availabilityQuery.isLoading ? (
          <LoadingSkeleton count={3} height={74} />
        ) : availabilityQuery.isError ? (
          <ErrorState
            message={(availabilityQuery.error as Error).message}
            onRetry={() => availabilityQuery.refetch()}
          />
        ) : !avail || (avail.available_dates ?? []).length === 0 ? (
          <EmptyState
            title="Нет свободных слотов"
            description="У выбранного врача сейчас нет свободных окон в расписании MyDoc. Выберите другого врача или филиал."
            actionLabel="К выбору врача"
            onAction={() => router.back()}
          />
        ) : (
          <>
            <View style={styles.sectionRow}>
              <Text style={styles.sectionTitle}>Доступные даты</Text>
              <Text style={styles.slotsCount}>
                {avail.slots.length} свободных окон
              </Text>
            </View>

            <DateSelector
              dates={avail.available_dates}
              selectedDate={avail.date}
              onSelect={handleChooseDate}
            />

            <Text style={styles.sectionTitle}>Свободное время</Text>
            {avail.slots.length === 0 ? (
              <EmptyState
                title="На эту дату нет свободного времени"
                description="Выберите другую доступную дату из списка выше."
              />
            ) : (
              <TimeSlotSelector
                slots={avail.slots}
                selectedSlot={selectedSlot}
                onSelect={setSlot}
              />
            )}
          </>
        )}
      </ScreenContainer>

      {/* Sticky Bottom Summary Bar (PDF Page 2) */}
      <View style={styles.stickyBar}>
        <View style={{ flex: 1 }}>
          <Text style={styles.stickyDate} numberOfLines={1}>
            {avail?.date ? formatDateRu(avail.date) : 'Выберите дату'}
            {selectedSlot ? ` · ${selectedSlot.from_time}` : ''}
          </Text>
          <Text style={styles.stickyPrice}>
            {price != null ? formatKzt(price) : 'Уточняется'}
          </Text>
        </View>
        <Button
          title="Продолжить"
          disabled={!selectedSlot || !avail?.date}
          onPress={() => router.push('/(patient)/booking-confirm')}
          fullWidth={false}
          style={styles.stickyBtn}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: colors.background,
  },
  headerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  backCircle: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
    ...shadows.subtle,
  },
  stepLabel: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  title: {
    ...typography.h1,
    color: colors.textPrimary,
  },
  progressTrack: {
    height: 5,
    borderRadius: radii.full,
    backgroundColor: colors.primaryLight,
    overflow: 'hidden',
  },
  progressFill: {
    height: '100%',
    borderRadius: radii.full,
    backgroundColor: colors.primary,
  },
  serviceSummary: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  serviceIconBox: {
    width: 44,
    height: 44,
    borderRadius: radii.md,
    backgroundColor: colors.lavenderLight,
    alignItems: 'center',
    justifyContent: 'center',
  },
  contextTitle: {
    ...typography.h3,
    color: colors.textPrimary,
  },
  contextMeta: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  contextPrice: {
    ...typography.h3,
    color: colors.primary,
  },
  selectedDocCard: {
    borderWidth: 1.5,
    borderColor: colors.primary,
  },
  docHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  docName: {
    ...typography.h3,
    color: colors.textPrimary,
  },
  docPos: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  metaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    marginTop: 2,
  },
  docMeta: {
    ...typography.captionMedium,
    color: colors.textPrimary,
  },
  checkBadge: {
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  sectionRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginTop: spacing.xs,
  },
  sectionTitle: {
    ...typography.h2,
    color: colors.textPrimary,
  },
  slotsCount: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  stickyBar: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: colors.surface,
    borderTopWidth: 1,
    borderTopColor: colors.border,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm + 2,
    paddingBottom: spacing.lg,
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  stickyDate: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  stickyPrice: {
    ...typography.h2,
    color: colors.textPrimary,
  },
  stickyBtn: {
    minWidth: 165,
    minHeight: 50,
  },
});
