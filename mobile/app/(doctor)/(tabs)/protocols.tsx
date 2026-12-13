import React, { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import { ChevronRight, FilePlus2 } from 'lucide-react-native';
import { BranchSelector } from '../../../src/components/domain/BranchSelector';
import { Badge, LocalDisclaimerBanner } from '../../../src/components/ui/Badge';
import { Button } from '../../../src/components/ui/Button';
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
import { getTodayAlmatyIso } from '../../../src/utils/formatters';
import {
  FALLBACK_TEMPLATES,
  LOCAL_PROTOCOL_NOTICE,
  PROTOCOL_STATUS_META,
  SYNC_STATUS_LABEL,
} from '../../../src/utils/protocols';
import type { ProtocolStatus, ProtocolTemplateCode } from '../../../src/types/api';

const STATUS_FILTERS: Array<{ key: ProtocolStatus | 'all'; label: string }> = [
  { key: 'all', label: 'Все' },
  { key: 'draft', label: 'Черновики' },
  { key: 'prepared', label: 'Подготовлены' },
  { key: 'completed_local', label: 'Завершены' },
];

export default function DoctorProtocolsListScreen() {
  const router = useRouter();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const [statusFilter, setStatusFilter] = useState<ProtocolStatus | 'all'>('all');
  const [typeFilter, setTypeFilter] = useState<ProtocolTemplateCode | 'all'>('all');

  const query = useQuery({
    queryKey: ['protocols', selectedBranch?.id, statusFilter, typeFilter],
    queryFn: () =>
      api.listProtocols({
        branch_id: selectedBranch?.id,
        status: statusFilter === 'all' ? undefined : statusFilter,
        template_code: typeFilter === 'all' ? undefined : typeFilter,
      }),
    enabled: Boolean(selectedBranch?.id),
  });

  const items = query.data ?? [];

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text style={styles.title}>Протоколы приёма</Text>
        <Badge label="Локально" tone="warning" />
      </View>

      <LocalDisclaimerBanner text={`${LOCAL_PROTOCOL_NOTICE}: метода сохранения протоколов нет в MyDoc API v1.1.`} />

      <BranchSelector compact />

      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chips}>
        {STATUS_FILTERS.map((f) => (
          <Pressable
            key={f.key}
            onPress={() => setStatusFilter(f.key)}
            style={[styles.chip, statusFilter === f.key && styles.chipActive]}
            accessibilityRole="button"
            accessibilityState={{ selected: statusFilter === f.key }}
          >
            <Text style={[styles.chipText, statusFilter === f.key && styles.chipTextActive]}>{f.label}</Text>
          </Pressable>
        ))}
      </ScrollView>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chips}>
        {[{ code: 'all' as const, label: 'Все типы' }, ...FALLBACK_TEMPLATES].map((t) => (
          <Pressable
            key={t.code}
            onPress={() => setTypeFilter(t.code)}
            style={[styles.chip, typeFilter === t.code && styles.chipActive]}
            accessibilityRole="button"
            accessibilityState={{ selected: typeFilter === t.code }}
          >
            <Text style={[styles.chipText, typeFilter === t.code && styles.chipTextActive]}>{t.label}</Text>
          </Pressable>
        ))}
      </ScrollView>

      <Button
        title="Создать новый локальный протокол"
        onPress={() =>
          router.push({
            pathname: '/(doctor)/protocol-editor',
            params: { visitDate: getTodayAlmatyIso() },
          })
        }
        leftIcon={<FilePlus2 size={18} color={colors.textOnPrimary} />}
      />

      {query.isLoading ? (
        <LoadingSkeleton count={3} height={96} />
      ) : query.isError ? (
        <ErrorState message={(query.error as Error).message} onRetry={() => query.refetch()} />
      ) : items.length === 0 ? (
        <EmptyState
          title={statusFilter === 'all' && typeFilter === 'all' ? 'Локальных протоколов пока нет' : 'Нет протоколов с такими фильтрами'}
          description="Создайте черновик протокола вручную или перейдите к нему прямо из Smart Visit Brief."
        />
      ) : (
        <View style={{ gap: spacing.sm }}>
          {items.map((proto) => {
            const st = PROTOCOL_STATUS_META[proto.status] ?? PROTOCOL_STATUS_META.draft;
            return (
              <Card
                key={proto.id}
                onPress={() =>
                  router.push({
                    pathname: '/(doctor)/protocol-editor',
                    params: { protocolId: proto.id },
                  })
                }
                style={{ gap: 6 }}
              >
                <View style={styles.rowBetween}>
                  <Text style={styles.patientName}>{proto.patient_name}</Text>
                  <Badge label={st.label} tone={st.tone} />
                </View>
                <View style={styles.rowBetween}>
                  <Text style={styles.template}>{proto.template_type}</Text>
                  {proto.ai_assisted ? <Badge label="AI-черновик" tone="lavender" /> : null}
                </View>
                <Text style={styles.meta} numberOfLines={2}>
                  {proto.fields.conclusion || proto.fields.complaints || 'Черновик без текста'}
                </Text>
                <View style={styles.footer}>
                  <Text style={styles.micro}>
                    {proto.visit_date} · {proto.doctor_name} · {SYNC_STATUS_LABEL}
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
  rowBetween: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.xs,
  },
  patientName: {
    ...typography.h3,
    color: colors.textPrimary,
    flex: 1,
  },
  template: {
    ...typography.captionMedium,
    color: colors.primaryDark,
  },
  meta: {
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
  chips: {
    gap: spacing.xs,
  },
  chip: {
    paddingHorizontal: spacing.md,
    paddingVertical: 8,
    borderRadius: 999,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    minHeight: 36,
    justifyContent: 'center',
  },
  chipActive: {
    backgroundColor: colors.mint,
    borderColor: colors.mint,
  },
  chipText: {
    ...typography.captionMedium,
    color: colors.textPrimary,
  },
  chipTextActive: {
    color: colors.textOnPrimary,
  },
  micro: {
    ...typography.micro,
    color: colors.textMuted,
    flex: 1,
  },
});
