import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, CheckCircle2 } from 'lucide-react-native';
import { Badge, LocalDisclaimerBanner } from '../../src/components/ui/Badge';
import { Button } from '../../src/components/ui/Button';
import { Card } from '../../src/components/ui/Card';
import { ErrorState, LoadingSkeleton, ScreenContainer } from '../../src/components/ui/Feedback';
import { api } from '../../src/services/api';
import { colors, spacing, typography } from '../../src/theme/tokens';

export default function SmartVisitResultScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id?: string }>();
  const recordId = params.id ?? '';

  const query = useQuery({
    queryKey: ['smart-visit', recordId],
    queryFn: () => api.getSmartVisit(recordId),
    enabled: Boolean(recordId),
  });

  const sv = query.data;

  return (
    <ScreenContainer edges={['top', 'bottom']}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={styles.backBtn} hitSlop={8}>
          <ArrowLeft size={20} color={colors.textPrimary} />
          <Text style={styles.backText}>Назад</Text>
        </Pressable>
        <Badge label="Smart Visit Brief" tone="success" />
      </View>

      <Text style={styles.title}>Ваша подготовка к приёму</Text>

      {query.isLoading ? (
        <LoadingSkeleton count={3} height={90} />
      ) : query.isError ? (
        <ErrorState message={(query.error as Error).message} onRetry={() => query.refetch()} />
      ) : !sv ? (
        <ErrorState title="Анкета не найдена" message="Не удалось загрузить данные Smart Visit." />
      ) : (
        <>
          <Card muted style={styles.readyBanner}>
            <CheckCircle2 size={20} color={colors.success} />
            <Text style={styles.readyText}>
              Детерминированный клинический структуризатор жалоб (Privacy-by-Design) подготовил черновик резюме без передачи данных во внешние LLM. Врач проверит и уточнит его на приёме.
            </Text>
          </Card>

          <Card style={{ gap: spacing.md }}>
            <BriefBlock title="1. Причина визита" body={sv.brief.reason_for_visit} />
            <BriefBlock title="2. Жалобы со слов пациента" body={sv.brief.patient_complaints} />
            <BriefBlock title="3. Длительность" body={sv.brief.duration_summary} />
            <BriefBlock title="4. Дополнительные обстоятельства" body={sv.brief.additional_context} />
            <BriefBlock title="5. Указанные препараты" body={sv.brief.reported_medications} />
            <BriefBlock title="6. Вопросы к врачу" body={sv.brief.questions_to_discuss} />
          </Card>

          <Card muted style={{ gap: spacing.sm }}>
            <Text style={styles.blockTitle}>Ваши исходные формулировки (сохранены без изменений)</Text>
            <Text style={styles.blockBody}>
              {sv.raw_answers.symptoms_own_words?.trim() || sv.raw_answers.visit_reason?.trim() || 'Не указаны'}
            </Text>
          </Card>

          <LocalDisclaimerBanner text={sv.auto_generated_notice} />

          <Button
            title="На главную"
            onPress={() => router.replace('/(patient)/(tabs)/home')}
          />
        </>
      )}
    </ScreenContainer>
  );
}

function BriefBlock({ title, body }: { title: string; body: string }) {
  return (
    <View style={{ gap: 2 }}>
      <Text style={styles.blockTitle}>{title}</Text>
      <Text style={styles.blockBody}>{body}</Text>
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
  title: {
    ...typography.h1,
    color: colors.textPrimary,
  },
  readyBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
  },
  readyText: {
    ...typography.captionMedium,
    color: colors.primaryDark,
    flex: 1,
  },
  blockTitle: {
    ...typography.captionMedium,
    color: colors.primaryDark,
  },
  blockBody: {
    ...typography.body,
    color: colors.textPrimary,
  },
});
