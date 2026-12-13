import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft } from 'lucide-react-native';
import { Badge, LocalDisclaimerBanner } from '../../src/components/ui/Badge';
import { Card } from '../../src/components/ui/Card';
import { ErrorState, LoadingSkeleton, ScreenContainer } from '../../src/components/ui/Feedback';
import { api } from '../../src/services/api';
import { colors, spacing, typography } from '../../src/theme/tokens';

export default function DoctorProtocolPreviewScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id?: string }>();
  const id = params.id ?? '';

  const query = useQuery({
    queryKey: ['protocol', id],
    queryFn: () => api.getProtocol(id),
    enabled: Boolean(id),
  });

  const proto = query.data;

  return (
    <ScreenContainer edges={['top', 'bottom']}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={styles.backBtn} hitSlop={8}>
          <ArrowLeft size={20} color={colors.textPrimary} />
          <Text style={styles.backText}>Редактор</Text>
        </Pressable>
        <Badge label="Предпросмотр" tone="info" />
      </View>

      <LocalDisclaimerBanner text={proto?.disclaimer} />

      {query.isLoading ? (
        <LoadingSkeleton count={3} height={90} />
      ) : query.isError ? (
        <ErrorState message={(query.error as Error).message} onRetry={() => query.refetch()} />
      ) : !proto ? (
        <ErrorState title="Протокол не найден" message="Не удалось загрузить документ." />
      ) : (
        <Card style={styles.docCard}>
          <Text style={styles.docHeading}>{proto.template_type}</Text>
          <Text style={styles.docMeta}>Дата приёма: {proto.visit_date}</Text>
          <Text style={styles.docMeta}>Пациент: {proto.patient_name}</Text>
          <Text style={styles.docMeta}>Врач: {proto.doctor_name}</Text>

          <View style={styles.divider} />

          <DocSection title="Жалобы" value={proto.fields.complaints} />
          <DocSection title="Анамнез" value={proto.fields.anamnesis} />
          <DocSection title="Объективный осмотр" value={proto.fields.objective_exam} />
          <DocSection title="Результаты" value={proto.fields.results} />
          <DocSection title="Заключение" value={proto.fields.conclusion} />
          <DocSection title="Рекомендации" value={proto.fields.recommendations} />
          <DocSection title="Follow-up" value={proto.fields.follow_up} />

          <View style={styles.divider} />
          <Text style={styles.signNote}>
            Статус: {proto.status} · Синхронизация с MyDoc МИС: отсутствует (локальный Demo-документ).
          </Text>
        </Card>
      )}
    </ScreenContainer>
  );
}

function DocSection({ title, value }: { title: string; value: string }) {
  return (
    <View style={{ gap: 2 }}>
      <Text style={styles.secTitle}>{title}</Text>
      <Text style={styles.secBody}>{value?.trim() ? value : '—'}</Text>
    </View>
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
  docCard: {
    padding: spacing.lg,
    gap: spacing.sm,
  },
  docHeading: {
    ...typography.h2,
    color: colors.textPrimary,
  },
  docMeta: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  divider: {
    height: 1,
    backgroundColor: colors.border,
    marginVertical: spacing.xs,
  },
  secTitle: {
    ...typography.captionMedium,
    color: colors.primaryDark,
  },
  secBody: {
    ...typography.body,
    color: colors.textPrimary,
  },
  signNote: {
    ...typography.micro,
    color: colors.warning,
  },
});
