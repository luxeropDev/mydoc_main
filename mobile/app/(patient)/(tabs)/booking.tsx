import React, { useMemo, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import { BranchSelector } from '../../../src/components/domain/BranchSelector';
import { ServiceCard } from '../../../src/components/domain/DomainCards';
import { Badge } from '../../../src/components/ui/Badge';
import {
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  ScreenContainer,
} from '../../../src/components/ui/Feedback';
import { SearchField } from '../../../src/components/ui/Input';
import { api } from '../../../src/services/api';
import { useBookingStore } from '../../../src/store/useBookingStore';
import { useBranchStore } from '../../../src/store/useBranchStore';
import { colors, radii, spacing, typography } from '../../../src/theme/tokens';
import type { BookingServiceItem } from '../../../src/types/api';

export default function BookingServicesScreen() {
  const router = useRouter();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const { setCategory, setService } = useBookingStore();

  const [selectedCatId, setSelectedCatId] = useState<number | null>(null);
  const [search, setSearch] = useState('');

  // Reset local category filter whenever branch changes
  React.useEffect(() => {
    setSelectedCatId(null);
    setSearch('');
  }, [selectedBranch?.id]);

  const servicesQuery = useQuery({
    queryKey: ['booking-services', selectedBranch?.id],
    queryFn: () => api.getBookingServices(selectedBranch!.id),
    enabled: Boolean(selectedBranch?.id),
  });

  const categories = servicesQuery.data?.categories ?? [];
  const allServices = servicesQuery.data?.services ?? [];

  const filteredServices = useMemo(() => {
    const q = search.trim().toLowerCase();
    return allServices.filter((svc) => {
      if (selectedCatId !== null && svc.cat_id !== selectedCatId) return false;
      if (q && !svc.name.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [allServices, selectedCatId, search]);

  const handleSelectService = (svc: BookingServiceItem) => {
    const cat = categories.find((c) => c.id === svc.cat_id) ?? null;
    setCategory(cat);
    setService(svc);
    router.push('/(patient)/booking-doctors');
  };

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text style={styles.title}>Онлайн-запись</Text>
        <Badge label="Шаг 1–3 из 8" tone="primary" />
      </View>

      <BranchSelector />

      <SearchField
        value={search}
        onChangeText={setSearch}
        placeholder="Поиск услуги (например, УЗИ, терапевт)..."
      />

      {categories.length > 0 ? (
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.catList}
        >
          <Pressable
            onPress={() => setSelectedCatId(null)}
            style={[styles.catChip, selectedCatId === null && styles.catChipActive]}
          >
            <Text style={[styles.catText, selectedCatId === null && styles.catTextActive]}>
              Все ({allServices.length})
            </Text>
          </Pressable>
          {categories.map((cat) => {
            const active = selectedCatId === cat.id;
            return (
              <Pressable
                key={cat.id}
                onPress={() => setSelectedCatId(cat.id)}
                style={[styles.catChip, active && styles.catChipActive]}
              >
                <Text style={[styles.catText, active && styles.catTextActive]}>
                  {cat.name}
                </Text>
              </Pressable>
            );
          })}
        </ScrollView>
      ) : null}

      {!selectedBranch ? (
        <EmptyState
          title="Выберите филиал"
          description="Для загрузки доступных услуг сначала выберите филиал клиники."
        />
      ) : servicesQuery.isLoading ? (
        <LoadingSkeleton count={4} height={88} />
      ) : servicesQuery.isError ? (
        <ErrorState
          message={(servicesQuery.error as Error).message}
          onRetry={() => servicesQuery.refetch()}
        />
      ) : filteredServices.length === 0 ? (
        <EmptyState
          title="Нет доступных онлайн-услуг"
          description="В выбранном филиале по данному фильтру сейчас нет услуг со свободными окнами. Попробуйте сменить филиал или сбросить фильтр."
          actionLabel={search || selectedCatId !== null ? 'Сбросить фильтр' : undefined}
          onAction={
            search || selectedCatId !== null
              ? () => {
                  setSearch('');
                  setSelectedCatId(null);
                }
              : undefined
          }
        />
      ) : (
        <View style={styles.list}>
          {filteredServices.map((svc) => (
            <ServiceCard key={svc.id} service={svc} onPress={() => handleSelectService(svc)} />
          ))}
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
  catList: {
    gap: spacing.xs,
    paddingVertical: 2,
  },
  catChip: {
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.xs + 2,
    borderRadius: radii.full,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  catChipActive: {
    backgroundColor: colors.primary,
    borderColor: colors.primary,
  },
  catText: {
    ...typography.captionMedium,
    color: colors.textSecondary,
  },
  catTextActive: {
    color: colors.textOnPrimary,
  },
  list: {
    gap: spacing.sm,
  },
});
