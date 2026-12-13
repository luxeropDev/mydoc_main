import React, { useEffect, useMemo, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import { ChevronRight, X } from 'lucide-react-native';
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
import { colors, radii, spacing, typography } from '../../../src/theme/tokens';

type SearchMode = 'auto' | 'fio' | 'iin' | 'phone';

interface ParsedSearch {
  effectiveType: 'none' | 'fio' | 'iin' | 'phone';
  value: string;
  validationError: string | null;
}

function classifyPatientQuery(rawInput: string, mode: SearchMode): ParsedSearch {
  const trimmed = rawInput.trim();
  if (!trimmed) {
    return { effectiveType: 'none', value: '', validationError: null };
  }

  const digitsOnly = trimmed.replace(/\D+/g, '');
  const hasLetters = /[a-zA-Zа-яА-ЯёЁәіңғүұқөһӘІҢҒҮҰҚӨҺ]/.test(trimmed);

  if (mode === 'iin') {
    if (!/^\d{12}$/.test(digitsOnly)) {
      return {
        effectiveType: 'iin',
        value: '',
        validationError: 'ИИН должен состоять ровно из 12 цифр.',
      };
    }
    return { effectiveType: 'iin', value: digitsOnly, validationError: null };
  }

  if (mode === 'phone') {
    if (digitsOnly.length < 10 || digitsOnly.length > 15) {
      return {
        effectiveType: 'phone',
        value: '',
        validationError: 'Введите корректный номер телефона (10–15 цифр, например +7 777 123 45 67).',
      };
    }
    return { effectiveType: 'phone', value: digitsOnly, validationError: null };
  }

  if (mode === 'fio') {
    return { effectiveType: 'fio', value: trimmed, validationError: null };
  }

  // Auto-detection
  if (hasLetters) {
    return { effectiveType: 'fio', value: trimmed, validationError: null };
  }
  if (/^\d{12}$/.test(digitsOnly) && !trimmed.startsWith('+')) {
    return { effectiveType: 'iin', value: digitsOnly, validationError: null };
  }
  if (trimmed.startsWith('+') || (digitsOnly.length >= 10 && digitsOnly.length <= 11 && /^[78]/.test(digitsOnly))) {
    if (digitsOnly.length < 10 || digitsOnly.length > 15) {
      return {
        effectiveType: 'phone',
        value: '',
        validationError: 'Введите полный номер телефона (10–15 цифр).',
      };
    }
    return { effectiveType: 'phone', value: digitsOnly, validationError: null };
  }
  if (digitsOnly.length > 0 && digitsOnly.length < 12) {
    return {
      effectiveType: 'iin',
      value: '',
      validationError: 'Для поиска по ИИН введите 12 цифр, для телефона начните с +7 или 8.',
    };
  }
  return { effectiveType: 'fio', value: trimmed, validationError: null };
}

export default function DoctorPatientsScreen() {
  const router = useRouter();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [mode, setMode] = useState<SearchMode>('auto');

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(search), 350);
    return () => clearTimeout(timer);
  }, [search]);

  const parsed = useMemo(
    () => classifyPatientQuery(debouncedSearch, mode),
    [debouncedSearch, mode],
  );

  const canQuery = Boolean(selectedBranch?.id) && !parsed.validationError;

  const patientsQuery = useQuery({
    queryKey: [
      'patients',
      'doctor-list',
      selectedBranch?.id,
      parsed.effectiveType,
      parsed.value,
    ],
    queryFn: ({ signal }) =>
      api.getPatients(
        {
          branch_id: selectedBranch?.id,
          fio: parsed.effectiveType === 'fio' ? parsed.value : undefined,
          iin: parsed.effectiveType === 'iin' ? parsed.value : undefined,
          phone: parsed.effectiveType === 'phone' ? parsed.value : undefined,
          limit: 30,
        },
        signal,
      ),
    enabled: canQuery,
  });

  const patients = patientsQuery.data ?? [];

  const detectedLabel =
    parsed.effectiveType === 'iin'
      ? 'Поиск по ИИН'
      : parsed.effectiveType === 'phone'
        ? 'Поиск по телефону'
        : parsed.effectiveType === 'fio'
          ? 'Поиск по ФИО'
          : 'Все пациенты филиала';

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text style={styles.title}>Пациенты</Text>
        <Badge label="MyDoc API" tone="primary" />
      </View>

      <BranchSelector compact />

      <View style={styles.searchWrap}>
        <View style={{ flex: 1 }}>
          <SearchField
            value={search}
            onChangeText={setSearch}
            placeholder={
              mode === 'iin'
                ? 'Введите ИИН (12 цифр)...'
                : mode === 'phone'
                  ? 'Введите телефон (+7 777...)...'
                  : 'ФИО, ИИН (12 цифр) или телефон...'
            }
          />
        </View>
        {search.length > 0 ? (
          <Pressable
            onPress={() => {
              setSearch('');
              setDebouncedSearch('');
            }}
            style={styles.clearBtn}
            hitSlop={8}
            accessibilityLabel="Очистить поиск"
          >
            <X size={18} color={colors.textSecondary} />
          </Pressable>
        ) : null}
      </View>

      <View style={styles.modeRow}>
        {(
          [
            { key: 'auto', label: 'Авто' },
            { key: 'fio', label: 'ФИО' },
            { key: 'iin', label: 'ИИН' },
            { key: 'phone', label: 'Телефон' },
          ] as const
        ).map((item) => {
          const active = mode === item.key;
          return (
            <Pressable
              key={item.key}
              onPress={() => setMode(item.key)}
              style={[styles.modeChip, active && styles.modeChipActive]}
            >
              <Text style={[styles.modeChipText, active && styles.modeChipTextActive]}>
                {item.label}
              </Text>
            </Pressable>
          );
        })}
        <View style={{ flex: 1 }} />
        <Text style={styles.detectedLabel}>{detectedLabel}</Text>
      </View>

      {parsed.validationError ? (
        <Card muted>
          <Text style={styles.hintText}>{parsed.validationError}</Text>
        </Card>
      ) : !selectedBranch ? (
        <EmptyState
          title="Выберите филиал"
          description="Данные пациентов загружаются по выбранному филиалу."
        />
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
          description="Попробуйте изменить ФИО, ИИН или номер телефона, либо выберите другой филиал."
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
                  {p.phone ? <Text style={styles.meta}>Тел.: {p.phone}</Text> : null}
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
  searchWrap: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
  },
  clearBtn: {
    width: 40,
    height: 40,
    borderRadius: radii.md,
    backgroundColor: colors.surfaceMuted,
    alignItems: 'center',
    justifyContent: 'center',
  },
  modeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: spacing.xs,
  },
  modeChip: {
    paddingHorizontal: spacing.sm,
    paddingVertical: 5,
    borderRadius: radii.full,
    backgroundColor: colors.surfaceMuted,
    borderWidth: 1,
    borderColor: colors.border,
  },
  modeChipActive: {
    backgroundColor: colors.primary,
    borderColor: colors.primary,
  },
  modeChipText: {
    ...typography.micro,
    color: colors.textSecondary,
  },
  modeChipTextActive: {
    color: colors.textOnPrimary,
  },
  detectedLabel: {
    ...typography.micro,
    color: colors.primaryDark,
  },
  hintText: {
    ...typography.caption,
    color: colors.warning,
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
