import React, { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { ChevronLeft, Lock, Sparkles } from 'lucide-react-native';
import { Button } from '../../src/components/ui/Button';
import { ScreenContainer } from '../../src/components/ui/Feedback';
import { Input } from '../../src/components/ui/Input';
import { api } from '../../src/services/api';
import { useBranchStore } from '../../src/store/useBranchStore';
import { useSessionStore } from '../../src/store/useSessionStore';
import { colors, radii, shadows, spacing, typography } from '../../src/theme/tokens';

const QUICK_SYMPTOMS = [
  'Боль в животе',
  'Тяжесть после еды',
  'Слабость',
  'Тошнота',
  'Головная боль',
  'Плановый осмотр',
];

const DURATION_OPTIONS = ['Дни', '2 недели', 'Месяц', 'Дольше'];

export default function SmartVisitFormScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const params = useLocalSearchParams<{
    appointmentId?: string;
    doctorId?: string;
    doctorName?: string;
    visitDate?: string;
  }>();

  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const session = useSessionStore((s) => s.session);

  const [step, setStep] = useState<1 | 2>(1);
  const [selectedTags, setSelectedTags] = useState<string[]>([]);
  const [symptoms, setSymptoms] = useState('');
  const [duration, setDuration] = useState('');
  const [triggers, setTriggers] = useState('');
  const [medications, setMedications] = useState('');
  const [notes, setNotes] = useState('');
  const [questions, setQuestions] = useState('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const toggleTag = (tag: string) => {
    setSelectedTags((prev) =>
      prev.includes(tag) ? prev.filter((t) => t !== tag) : [...prev, tag],
    );
  };

  const submitMutation = useMutation({
    mutationFn: () =>
      api.createSmartVisit({
        branch_id: selectedBranch?.id ?? 1,
        appointment_id: params.appointmentId ? Number(params.appointmentId) : null,
        patient_id: session?.patient_id ?? null,
        patient_name: session?.display_name || 'Пациент',
        doctor_id: params.doctorId ? Number(params.doctorId) : null,
        doctor_name: params.doctorName || null,
        visit_date: params.visitDate || null,
        answers: {
          visit_reason: selectedTags.join(', ') || 'Консультация врача',
          symptoms_own_words: symptoms,
          duration,
          triggers_and_relief: triggers,
          current_medications: medications,
          important_notes: notes,
          questions_for_doctor: questions,
        },
      }),
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: ['smart-visits'] });
      router.replace({
        pathname: '/(patient)/smart-visit-result',
        params: { id: created.id },
      });
    },
    onError: (err: Error) => setErrorMsg(err.message),
  });

  const handleNextOrSubmit = () => {
    setErrorMsg(null);
    if (step === 1) {
      setStep(2);
      return;
    }
    if (selectedTags.length === 0 && !symptoms.trim() && !questions.trim()) {
      setErrorMsg('Выберите хотя бы один вариант или опишите жалобы своими словами.');
      return;
    }
    submitMutation.mutate();
  };

  return (
    <View style={styles.root}>
      <ScreenContainer edges={['top']} contentStyle={{ paddingBottom: 110 }}>
        <View pointerEvents="none" style={styles.decorLavender} />

        {/* Header Row (PDF Page 6) */}
        <View style={styles.topBar}>
          <Pressable
            onPress={() => (step === 2 ? setStep(1) : router.back())}
            style={styles.backCircle}
            accessibilityLabel="Назад"
          >
            <ChevronLeft size={22} color={colors.textPrimary} />
          </Pressable>
          <View style={styles.svPill}>
            <Sparkles size={14} color={colors.lavender} />
            <Text style={styles.svPillText}>Smart Visit</Text>
          </View>
          <Text style={styles.stepCounter}>{step} / 2</Text>
        </View>

        <Text style={styles.title}>
          {step === 1 ? 'Что вас беспокоит?' : 'Дополнительные детали'}
        </Text>
        <Text style={styles.subtitle}>
          {step === 1
            ? 'Врач прочитает ответы до приёма — на консультации останется больше времени для вас'
            : 'Укажите лекарства, аллергии и вопросы, которые важно не забыть обсудить с врачом'}
        </Text>

        {/* Segmented Lavender Progress Bar (PDF Page 6) */}
        <View style={styles.progressRow}>
          <View style={[styles.progressSeg, styles.progressSegActive]} />
          <View style={[styles.progressSeg, styles.progressSegActive]} />
          <View style={[styles.progressSeg, step === 2 && styles.progressSegActive]} />
          <View style={[styles.progressSeg, step === 2 && styles.progressSegActive]} />
        </View>

        {step === 1 ? (
          <>
            <Text style={styles.sectionLabel}>Быстрый выбор</Text>
            <View style={styles.chipWrap}>
              {QUICK_SYMPTOMS.map((tag) => {
                const active = selectedTags.includes(tag);
                return (
                  <Pressable
                    key={tag}
                    onPress={() => toggleTag(tag)}
                    style={[styles.tagChip, active && styles.tagChipActive]}
                  >
                    <Text style={[styles.tagText, active && styles.tagTextActive]}>{tag}</Text>
                  </Pressable>
                );
              })}
            </View>

            <Input
              label="Опишите своими словами"
              value={symptoms}
              onChangeText={setSymptoms}
              placeholder="Например: тяжесть справа под рёбрами, чаще вечером после ужина"
              multiline
              numberOfLines={4}
            />

            <Text style={styles.sectionLabel}>Как давно?</Text>
            <View style={styles.durationRow}>
              {DURATION_OPTIONS.map((opt) => {
                const active = duration === opt;
                return (
                  <Pressable
                    key={opt}
                    onPress={() => setDuration(active ? '' : opt)}
                    style={[styles.durChip, active && styles.durChipActive]}
                  >
                    <Text style={[styles.durText, active && styles.durTextActive]}>{opt}</Text>
                  </Pressable>
                );
              })}
            </View>
          </>
        ) : (
          <View style={{ gap: spacing.md }}>
            <Input
              label="Что усиливает или облегчает состояние"
              value={triggers}
              onChangeText={setTriggers}
              placeholder="Например: после еды, при нагрузке, в покое"
              multiline
              numberOfLines={2}
            />
            <Input
              label="Принимаемые лекарства и БАДы"
              value={medications}
              onChangeText={setMedications}
              placeholder="Названия препаратов, если принимаете сейчас"
              multiline
              numberOfLines={2}
            />
            <Input
              label="Аллергии и важные замечания"
              value={notes}
              onChangeText={setNotes}
              placeholder="Аллергии, перенесённые обследования"
              multiline
              numberOfLines={2}
            />
            <Input
              label="Вопросы к врачу"
              value={questions}
              onChangeText={setQuestions}
              placeholder="Что вы хотите обязательно уточнить на приёме?"
              multiline
              numberOfLines={2}
            />
          </View>
        )}

        {errorMsg ? <Text style={styles.errorText}>{errorMsg}</Text> : null}

        {/* Lock Safety Notice (PDF Page 6) */}
        <View style={styles.safetyBox}>
          <Lock size={16} color={colors.textSecondary} />
          <Text style={styles.safetyText}>
            Ответы видит только ваш врач. Анкета структурирует жалобы и не ставит диагноз.
          </Text>
        </View>
      </ScreenContainer>

      {/* Bottom Sticky Actions (PDF Page 6) */}
      <View style={styles.stickyFooter}>
        <Button
          title={step === 1 ? 'Пропустить' : 'Назад'}
          variant="outline"
          onPress={() => (step === 1 ? setStep(2) : setStep(1))}
          style={styles.footerBtnLeft}
        />
        <Button
          title={step === 1 ? 'Далее' : 'Сформировать резюме'}
          onPress={handleNextOrSubmit}
          loading={submitMutation.isPending}
          style={styles.footerBtnRight}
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
  decorLavender: {
    position: 'absolute',
    top: -40,
    right: -40,
    width: 190,
    height: 190,
    borderRadius: 95,
    backgroundColor: colors.lavenderLight,
    opacity: 0.75,
  },
  topBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.sm,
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
  svPill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    backgroundColor: colors.surface,
    paddingHorizontal: spacing.md,
    paddingVertical: 8,
    borderRadius: radii.full,
    ...shadows.subtle,
  },
  svPillText: {
    ...typography.captionMedium,
    color: colors.lavender,
  },
  stepCounter: {
    ...typography.bodyMedium,
    color: colors.lavender,
  },
  title: {
    ...typography.display,
    color: colors.textPrimary,
    marginTop: spacing.xs,
  },
  subtitle: {
    ...typography.body,
    color: colors.textSecondary,
  },
  progressRow: {
    flexDirection: 'row',
    gap: 8,
    marginVertical: spacing.xxs,
  },
  progressSeg: {
    flex: 1,
    height: 5,
    borderRadius: radii.full,
    backgroundColor: colors.lavenderLight,
  },
  progressSegActive: {
    backgroundColor: colors.lavender,
  },
  sectionLabel: {
    ...typography.h3,
    color: colors.textPrimary,
    marginTop: spacing.xxs,
  },
  chipWrap: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing.xs,
  },
  tagChip: {
    paddingHorizontal: spacing.md,
    paddingVertical: 10,
    borderRadius: radii.full,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.borderStrong,
  },
  tagChipActive: {
    backgroundColor: colors.lavender,
    borderColor: colors.lavender,
  },
  tagText: {
    ...typography.captionMedium,
    color: colors.textPrimary,
  },
  tagTextActive: {
    color: colors.textOnPrimary,
  },
  durationRow: {
    flexDirection: 'row',
    gap: spacing.xs,
  },
  durChip: {
    flex: 1,
    minHeight: 44,
    borderRadius: radii.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.borderStrong,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 6,
  },
  durChipActive: {
    backgroundColor: colors.lavender,
    borderColor: colors.lavender,
  },
  durText: {
    ...typography.captionMedium,
    color: colors.textPrimary,
  },
  durTextActive: {
    color: colors.textOnPrimary,
  },
  errorText: {
    ...typography.caption,
    color: colors.danger,
  },
  safetyBox: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    backgroundColor: colors.surface,
    borderRadius: radii.lg,
    borderWidth: 1,
    borderColor: colors.border,
    padding: spacing.md,
  },
  safetyText: {
    ...typography.caption,
    color: colors.textSecondary,
    flex: 1,
  },
  stickyFooter: {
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
    gap: spacing.sm,
  },
  footerBtnLeft: {
    flex: 0.42,
  },
  footerBtnRight: {
    flex: 0.58,
  },
});
