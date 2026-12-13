import React, { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import { ChevronRight } from 'lucide-react-native';
import { BranchSelector } from '../../../src/components/domain/BranchSelector';
import { Badge } from '../../../src/components/ui/Badge';
import { Card } from '../../../src/components/ui/Card';
import {
  Avatar,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  ScreenContainer,
} from '../../../src/components/ui/Feedback';
import { SearchField } from '../../../src/components/ui/Input';
import { api } from '../../../src/services/api';
import { useBranchStore } from '../../../src/store/useBranchStore';
import { colors, spacing, typography } from '../../../src/theme/tokens';

export default function DoctorPatientsScreen() {
  const router = useRouter();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const [search, setSearch] = useState('');

  const patientsQuery = useQuery({
    queryKey: ['patients', 'doctor-list', selectedBranch?.id, search.trim()],
    queryFn: () =>
      api.getPatients({
        branch_id: selectedBranch?.id,
        fio: search.trim() || undefined,
        limit: 30,
      }),
    enabled: Boolean(selectedBranch?.id),
  });

  const patients = patientsQuery.data ?? [];

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text style={styles.title}>Пациенты</Text>
        <Badge label="MyDoc API" tone="primary" />
      </View>

      <BranchSelector compact />

      <SearchField
        value={search}
        onChangeText={setSearch}
        placeholder="Поиск по ФИО пациента..."
      />

      {!selectedBranch ? (
        <EmptyState title="Выберите филиал" description="Данные пациентов загружаются по выбранному филиалу." />
      ) : patientsQuery.isLoading ? (
        <LoadingSkeleton count={4} height={78} />
      ) : patientsQuery.isError ? (
        <ErrorState
          message={(patientsQuery.error as Error).message}
          onRetry={() => patientsQuery.refetch()}
        />
      ) : patients.length === 0 ? (
        <EmptyState
          title="Пациенты не найдены"
          description="Попробуйте изменить поисковый запрос или выбрать другой филиал."
        />
      ) : (
        <View style={{ gap: spacing.sm }}>
          {patients.map((p) => (
            <Card
              key={p.id}
              onPress={() =>
                router.push({
                  pathname: '/(doctor)/patient-card',
                  params: { patientId: String(p.id), patientName: p.fio },
                })
              }
            >
              <View style={styles.row}>
                <Avatar name={p.fio} size={44} />
                <View style={{ flex: 1, gap: 2 }}>
                  <Text style={styles.name}>{p.fio}</Text>
                  <Text style={styles.meta}>
                    ID #{p.id}
                    {p.dob ? ` · Д.р. ${p.dob}` : ''}
                    {p.iin_masked ? ` · ИИН ${p.iin_masked}` : ''}
                  </Text>
                </View>
                <ChevronRight size={18} color={colors.textMuted} />
              </View>
            </Card>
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
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  name: {
    ...typography.h3,
    color: colors.textPrimary,
  },
  meta: {
    ...typography.caption,
    color: colors.textSecondary,
  },
});
