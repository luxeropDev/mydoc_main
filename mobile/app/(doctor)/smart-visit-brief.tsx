import React, { useEffect, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, CheckCircle2, FileEdit } from 'lucide-react-native';
import { Badge, LocalDisclaimerBanner } from '../../src/components/ui/Badge';
import { Button } from '../../src/components/ui/Button';
import { Card } from '../../src/components/ui/Card';
import { ErrorState, LoadingSkeleton, ScreenContainer } from '../../src/components/ui/Feedback';
import { Input } from '../../src/components/ui/Input';
import { api } from '../../src/services/api';
import { colors, radii, spacing, typography } from '../../src/theme/tokens';
import type { SmartVisitStructuredBrief } from '../../src/types/api';
import { getTodayAlmatyIso } from '../../src/utils/formatters';

export default function DoctorSmartVisitBriefScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const params = useLocalSearchParams<{ id?: string }>();
  const recordId = params.id ?? '';

  const [viewMode, setViewMode] = useState<'brief' | 'raw'>('brief');
  const [editableBrief, setEditableBrief] = useState<SmartVisitStructuredBrief | null>(null);
  const [doctorNotes, setDoctorNotes] = useState('');
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  const query = useQuery({
    queryKey: ['smart-visit', recordId],
    queryFn: () => api.getSmartVisit(recordId),
    enabled: Boolean(recordId),
  });

  const sv = query.data;

  useEffect(() => {
    if (sv) {
      setEditableBrief(sv.brief);
      setDoctorNotes(sv.doctor_notes || '');
    }
  }, [sv]);

  const updateMutation = useMutation({
    mutationFn: (status: 'reviewed' | 'confirmed') =>
      api.updateSmartVisit(recordId, {
        brief: editableBrief ?? undefined,
        doctor_notes: doctorNotes,
        status,
      }),
    onSuccess: () => {
      setSavedMsg('Изменения сохранены и подтверждены врачом.');
      queryClient.invalidateQueries({ queryKey: ['smart-visits'] });
      queryClient.invalidateQueries({ queryKey: ['smart-visit', recordId] });
    },
  });

  const handleOpenProtocol = () => {
    if (!sv) return;
    const brief = editableBrief ?? sv.brief;
    const anamnesisParts = [
      brief.duration_summary ? `Длительность: ${brief.duration_summary}` : '',
      brief.additional_context ? brief.additional_context : '',
      brief.reported_medications ? `Препараты со слов пациента: ${brief.reported_medications}` : '',
    ].filter(Boolean);

    router.push({
      pathname: '/(doctor)/protocol-editor',
      params: {
        smartVisitId: sv.id,
        patientId: sv.patient_id ? String(sv.patient_id) : '',
        patientName: sv.patient_name,
        appointmentId: sv.appointment_id ? String(sv.appointment_id) : '',
        visitDate: sv.visit_date || getTodayAlmatyIso(),
        prefillComplaints: `${brief.reason_for_visit}\n${brief.patient_complaints}`,
        prefillAnamnesis: anamnesisParts.join('\n'),
      },
    });
  };

  return (
    <ScreenContainer edges={['top', 'bottom']}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={styles.backBtn} hitSlop={8}>
          <ArrowLeft size={20} color={colors.textPrimary} />
          <Text style={styles.backText}>Smart Visit</Text>
        </Pressable>
        <Badge
          label={sv?.status === 'confirmed' ? 'Подтверждено врачом' : 'Черновик · На проверке'}
          tone={sv?.status === 'confirmed' ? 'success' : 'warning'}
        />
      </View>

      {query.isLoading ? (
        <LoadingSkeleton count={3} height={95} />
      ) : query.isError ? (
        <ErrorState message={(query.error as Error).message} onRetry={() => query.refetch()} />
      ) : !sv || !editableBrief ? (
        <ErrorState title="Анкета не найдена" message="Не удалось загрузить Smart Visit Brief." />
      ) : (
        <>
          <View>
            <Text style={styles.title}>{sv.patient_name}</Text>
            <Text style={styles.meta}>
              {sv.visit_date || sv.created_at}
              {sv.appointment_id ? ` · Запись MyDoc #${sv.appointment_id}` : ''}
            </Text>
          </View>

          <LocalDisclaimerBanner text={sv.auto_generated_notice} />

          <View style={styles.segment}>
            <Pressable
              onPress={() => setViewMode('brief')}
              style={[styles.segBtn, viewMode === 'brief' && styles.segActive]}
            >
              <Text style={[styles.segText, viewMode === 'brief' && styles.segTextActive]}>
                Структурированное резюме
              </Text>
            </Pressable>
            <Pressable
              onPress={() => setViewMode('raw')}
              style={[styles.segBtn, viewMode === 'raw' && styles.segActive]}
            >
              <Text style={[styles.segText, viewMode === 'raw' && styles.segTextActive]}>
                Исходные ответы
              </Text>
            </Pressable>
          </View>

          {viewMode === 'raw' ? (
            <Card style={{ gap: spacing.md }}>
              <RawItem label="Причина обращения" value={sv.raw_answers.visit_reason} />
              <RawItem label="Жалобы своими словами" value={sv.raw_answers.symptoms_own_words} />
              <RawItem label="Длительность" value={sv.raw_answers.duration} />
              <RawItem label="Усиливает / облегчает" value={sv.raw_answers.triggers_and_relief} />
              <RawItem label="Принимаемые препараты" value={sv.raw_answers.current_medications} />
              <RawItem label="Важные замечания" value={sv.raw_answers.important_notes} />
              <RawItem label="Вопросы к врачу" value={sv.raw_answers.questions_for_doctor} />
            </Card>
          ) : (
            <Card style={{ gap: spacing.md }}>
              <Input
                label="1. Причина визита"
                value={editableBrief.reason_for_visit}
                onChangeText={(t) => setEditableBrief({ ...editableBrief, reason_for_visit: t })}
              />
              <Input
                label="2. Жалобы со слов пациента"
                value={editableBrief.patient_complaints}
                onChangeText={(t) => setEditableBrief({ ...editableBrief, patient_complaints: t })}
                multiline
                numberOfLines={3}
              />
              <Input
                label="3. Длительность"
                value={editableBrief.duration_summary}
                onChangeText={(t) => setEditableBrief({ ...editableBrief, duration_summary: t })}
              />
              <Input
                label="4. Дополнительные обстоятельства"
                value={editableBrief.additional_context}
                onChangeText={(t) => setEditableBrief({ ...editableBrief, additional_context: t })}
                multiline
                numberOfLines={2}
              />
              <Input
                label="5. Указанные препараты"
                value={editableBrief.reported_medications}
                onChangeText={(t) => setEditableBrief({ ...editableBrief, reported_medications: t })}
                multiline
                numberOfLines={2}
              />
              <Input
                label="6. Вопросы пациента к врачу"
                value={editableBrief.questions_to_discuss}
                onChangeText={(t) => setEditableBrief({ ...editableBrief, questions_to_discuss: t })}
                multiline
                numberOfLines={2}
              />

              {editableBrief.items_to_clarify.length > 0 ? (
                <View style={styles.clarifyBox}>
                  <Text style={styles.clarifyTitle}>7. Что стоит уточнить на приёме</Text>
                  {editableBrief.items_to_clarify.map((item, idx) => (
                    <Text key={idx} style={styles.clarifyItem}>
                      • {item}
                    </Text>
                  ))}
                </View>
              ) : null}

              <Input
                label="Заметки врача к резюме"
                value={doctorNotes}
                onChangeText={setDoctorNotes}
                placeholder="Личные заметки врача после уточнения..."
                multiline
                numberOfLines={2}
              />
            </Card>
          )}

          {savedMsg ? <Text style={styles.savedText}>{savedMsg}</Text> : null}

          <View style={{ gap: spacing.sm }}>
            <Button
              title="Подтвердить и сохранить правки"
              variant="secondary"
              loading={updateMutation.isPending}
              onPress={() => updateMutation.mutate('confirmed')}
              leftIcon={<CheckCircle2 size={18} color={colors.primaryDark} />}
            />
            <Button
              title="Перейти к локальному протоколу"
              onPress={handleOpenProtocol}
              leftIcon={<FileEdit size={18} color={colors.textOnPrimary} />}
            />
          </View>
        </>
      )}
    </ScreenContainer>
  );
}

function RawItem({ label, value }: { label: string; value: string }) {
  return (
    <View style={{ gap: 2 }}>
      <Text style={styles.rawLabel}>{label}</Text>
      <Text style={styles.rawValue}>{value?.trim() ? value : 'Пациент не заполнил это поле'}</Text>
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
  meta: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  segment: {
    flexDirection: 'row',
    backgroundColor: colors.surfaceMuted,
    borderRadius: radii.md,
    padding: 4,
  },
  segBtn: {
    flex: 1,
    paddingVertical: 9,
    borderRadius: radii.sm,
    alignItems: 'center',
  },
  segActive: {
    backgroundColor: colors.surface,
  },
  segText: {
    ...typography.captionMedium,
    color: colors.textSecondary,
  },
  segTextActive: {
    color: colors.primaryDark,
  },
  rawLabel: {
    ...typography.captionMedium,
    color: colors.primaryDark,
  },
  rawValue: {
    ...typography.body,
    color: colors.textPrimary,
  },
  clarifyBox: {
    backgroundColor: colors.primarySoft,
    padding: spacing.md,
    borderRadius: radii.md,
    gap: 4,
  },
  clarifyTitle: {
    ...typography.captionMedium,
    color: colors.primaryDark,
    marginBottom: 2,
  },
  clarifyItem: {
    ...typography.caption,
    color: colors.textPrimary,
  },
  savedText: {
    ...typography.captionMedium,
    color: colors.success,
    textAlign: 'center',
  },
});
