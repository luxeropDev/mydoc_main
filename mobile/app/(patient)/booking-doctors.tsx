import React, { useMemo, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import { ChevronLeft, Stethoscope } from 'lucide-react-native';
import { DoctorCard } from '../../src/components/domain/DomainCards';
import { Card } from '../../src/components/ui/Card';
import {
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  ScreenContainer,
} from '../../src/components/ui/Feedback';
import { SearchField } from '../../src/components/ui/Input';
import { api } from '../../src/services/api';
import { useBookingStore } from '../../src/store/useBookingStore';
import { useBranchStore } from '../../src/store/useBranchStore';
import { colors, radii, shadows, spacing, typography } from '../../src/theme/tokens';
import type { BookingStaffMember } from '../../src/types/api';
import { formatDurationMinutes, formatPriceRange } from '../../src/utils/formatters';

export default function BookingDoctorsScreen() {
  const router = useRouter();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const { selectedService, selectedDoctor, setDoctor } = useBookingStore();
  const [search, setSearch] = useState('');

  const staffQuery = useQuery({
    queryKey: ['booking-staff', selectedBranch?.id, selectedService?.id],
    queryFn: () =>
      api.getBookingStaff(
        selectedBranch!.id,
        selectedService ? String(selectedService.id) : undefined,
      ),
    enabled: Boolean(selectedBranch?.id && selectedService?.id),
  });

  const doctors = useMemo(() => {
    const q = search.trim().toLowerCase();
    return (staffQuery.data ?? []).filter((d) => {
      if (!q) return true;
      return (
        d.fullname.toLowerCase().includes(q) ||
        (d.position ?? '').toLowerCase().includes(q)
      );
    });
  }, [staffQuery.data, search]);

  const handleSelectDoctor = (doctor: BookingStaffMember) => {
    setDoctor(doctor);
    router.push('/(patient)/booking-slots');
  };

  return (
    <ScreenContainer edges={['top', 'bottom']}>
      <View style={styles.headerRow}>
        <Pressable onPress={() => router.back()} style={styles.backCircle} accessibilityLabel="Назад">
          <ChevronLeft size={22} color={colors.textPrimary} />
        </Pressable>
        <View style={{ flex: 1 }}>
          <Text style={styles.stepLabel}>Шаг 2 из 3</Text>
          <Text style={styles.title}>Выберите врача</Text>
        </View>
      </View>

      <View style={styles.progressTrack}>
        <View style={[styles.progressFill, { width: '55%' }]} />
      </View>

      {selectedService ? (
        <Card style={styles.serviceSummary}>
          <View style={styles.serviceIconBox}>
            <Stethoscope size={20} color={colors.lavender} />
          </View>
          <View style={{ flex: 1, gap: 2 }}>
            <Text style={styles.contextTitle}>{selectedService.name}</Text>
            <Text style={styles.contextMeta}>
              {formatDurationMinutes(selectedService.duration)} · {selectedBranch?.short_name || selectedBranch?.name}
            </Text>
          </View>
          <Text style={styles.contextPrice}>
            {formatPriceRange(selectedService.minCost, selectedService.maxCost, selectedService.cost)}
          </Text>
        </Card>
      ) : null}

      <SearchField value={search} onChangeText={setSearch} placeholder="Поиск по ФИО или специальности..." />

      {staffQuery.isLoading ? (
        <LoadingSkeleton count={3} height={96} />
      ) : staffQuery.isError ? (
        <ErrorState
          message={(staffQuery.error as Error).message}
          onRetry={() => staffQuery.refetch()}
        />
      ) : doctors.length === 0 ? (
        <EmptyState
          title="Нет доступных врачей"
          description="По выбранной услуге в этом филиале нет специалистов со свободными окнами."
          actionLabel="Выбрать другую услугу"
          onAction={() => router.back()}
        />
      ) : (
        <View style={styles.list}>
          {doctors.map((doc, idx) => (
            <DoctorCard
              key={doc.id}
              doctor={doc}
              index={idx}
              selected={selectedDoctor?.id === doc.id}
              onPress={() => handleSelectDoctor(doc)}
            />
          ))}
        </View>
      )}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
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
  list: {
    gap: spacing.sm,
  },
});
