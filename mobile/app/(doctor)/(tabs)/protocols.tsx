import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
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

const PROTO_STATUS: Record<string, { label: string; tone: 'warning' | 'info' | 'success' }> = {
  draft: { label: 'Черновик', tone: 'warning' },
  prepared: { label: 'Подготовлен', tone: 'info' },
  completed: { label: 'Завершён (Demo)', tone: 'success' },
};

export default function DoctorProtocolsListScreen() {
  const router = useRouter();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);

  const query = useQuery({
    queryKey: ['protocols', selectedBranch?.id],
    queryFn: () => api.listProtocols({ branch_id: selectedBranch?.id }),
    enabled: Boolean(selectedBranch?.id),
  });

  const items = query.data ?? [];

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text style={styles.title}>Протоколы приёма</Text>
        <Badge label="Локально" tone="warning" />
      </View>

      <LocalDisclaimerBanner />

      <BranchSelector compact />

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
          title="Локальных протоколов пока нет"
          description="Создайте черновик протокола вручную или перейдите к нему прямо из Smart Visit Brief."
        />
      ) : (
        <View style={{ gap: spacing.sm }}>
          {items.map((proto) => {
            const st = PROTO_STATUS[proto.status] ?? PROTO_STATUS.draft;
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
                <Text style={styles.template}>{proto.template_type}</Text>
                <Text style={styles.meta} numberOfLines={2}>
                  {proto.fields.conclusion || proto.fields.complaints || 'Черновик без текста'}
                </Text>
                <View style={styles.footer}>
                  <Text style={styles.micro}>
                    {proto.visit_date} · {proto.doctor_name} · Не отправлен в MyDoc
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
  micro: {
    ...typography.micro,
    color: colors.textMuted,
    flex: 1,
  },
});
