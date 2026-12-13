import React, { useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ChevronLeft, Eye, Save, Sparkles } from 'lucide-react-native';
import { Badge, LocalDisclaimerBanner } from '../../src/components/ui/Badge';
import { Button } from '../../src/components/ui/Button';
import { Card } from '../../src/components/ui/Card';
import { Avatar, LoadingSkeleton, ScreenContainer } from '../../src/components/ui/Feedback';
import { Input } from '../../src/components/ui/Input';
import { api } from '../../src/services/api';
import { useBranchStore } from '../../src/store/useBranchStore';
import { useSessionStore } from '../../src/store/useSessionStore';
import { colors, radii, shadows, spacing, typography } from '../../src/theme/tokens';
import type { ProtocolFields } from '../../src/types/api';
import { getTodayAlmatyIso } from '../../src/utils/formatters';

const TEMPLATES = [
  'УЗИ брюшной полости',
  'Консультативный приём',
  'Первичный осмотр',
  'Справка / заключение',
];

export default function DoctorProtocolEditorScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const params = useLocalSearchParams<{
    protocolId?: string;
    smartVisitId?: string;
    patientId?: string;
    patientName?: string;
    appointmentId?: string;
    visitDate?: string;
    prefillComplaints?: string;
    prefillAnamnesis?: string;
  }>();

  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const { session, selectedDoctorId, selectedDoctorName } = useSessionStore();

  const [savedId, setSavedId] = useState<string | null>(params.protocolId || null);
  const [patientName, setPatientName] = useState(params.patientName || '');
  const [doctorName, setDoctorName] = useState(
    selectedDoctorName || session?.display_name || 'Врач (Demo)',
  );
  const [visitDate, setVisitDate] = useState(params.visitDate || getTodayAlmatyIso());
  const [templateType, setTemplateType] = useState(TEMPLATES[0]);
  const [fields, setFields] = useState<ProtocolFields>({
    complaints: params.prefillComplaints || '',
    anamnesis: params.prefillAnamnesis || '',
    objective_exam: '',
    results: '',
    conclusion: '',
    recommendations: '',
    follow_up: '',
  });
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const existingQuery = useQuery({
    queryKey: ['protocol', params.protocolId],
    queryFn: () => api.getProtocol(params.protocolId!),
    enabled: Boolean(params.protocolId),
  });

  useEffect(() => {
    if (existingQuery.data) {
      const p = existingQuery.data;
      setSavedId(p.id);
      setPatientName(p.patient_name);
      setDoctorName(p.doctor_name);
      setVisitDate(p.visit_date);
      setTemplateType(p.template_type);
      setFields(p.fields);
    }
  }, [existingQuery.data]);

  const saveMutation = useMutation({
    mutationFn: async (status: 'draft' | 'prepared' | 'completed') => {
      if (savedId) {
        return api.updateProtocol(savedId, {
          template_type: templateType,
          status,
          fields,
        });
      }
      return api.createProtocol({
        branch_id: selectedBranch?.id ?? 1,
        appointment_id: params.appointmentId ? Number(params.appointmentId) : null,
        smart_visit_id: params.smartVisitId || null,
        patient_id: params.patientId ? Number(params.patientId) : null,
        patient_name: patientName.trim() || 'Пациент (Demo)',
        doctor_id: selectedDoctorId,
        doctor_name: doctorName.trim() || 'Врач (Demo)',
        visit_date: visitDate.trim() || getTodayAlmatyIso(),
        template_type: templateType,
        status,
        fields,
      });
    },
    onSuccess: (res) => {
      setErrorMsg(null);
      setSavedId(res.id);
      setFeedback(
        res.status === 'draft'
          ? 'Локальный черновик сохранён (не отправлено в MyDoc).'
          : 'Протокол сохранён локально как подготовленный (не отправлено в MyDoc).',
      );
      queryClient.invalidateQueries({ queryKey: ['protocols'] });
      queryClient.invalidateQueries({ queryKey: ['protocol', res.id] });
    },
    onError: (err: Error) => setErrorMsg(err.message),
  });

  const handleSave = (status: 'draft' | 'prepared' | 'completed') => {
    setFeedback(null);
    setErrorMsg(null);
    if (!patientName.trim()) {
      setErrorMsg('Укажите ФИО пациента.');
      return;
    }
    saveMutation.mutate(status);
  };

  return (
    <View style={styles.root}>
      <ScreenContainer edges={['top']} contentStyle={{ paddingBottom: 110 }}>
        {/* Header (PDF Page 5) */}
        <View style={styles.topBar}>
          <Pressable onPress={() => router.back()} style={styles.backCircle} accessibilityLabel="Назад">
            <ChevronLeft size={22} color={colors.textPrimary} />
          </Pressable>
          <Text style={styles.title} numberOfLines={1}>
            Протокол приёма
          </Text>
          <Badge label="Локальный черновик" tone="warning" />
        </View>

        <LocalDisclaimerBanner text="Локальный черновик · Не отправлено в MyDoc (метод сохранения протоколов отсутствует в API v1.1)" />

        {/* Patient Summary Card (PDF Page 5) */}
        <Card style={styles.patientCard}>
          <Avatar name={patientName || 'Пациент'} size={46} tone="blush" />
          <View style={{ flex: 1, gap: 2 }}>
            <Text style={styles.patientName}>{patientName || 'Новый пациент'}</Text>
            <Text style={styles.patientMeta}>
              {params.patientId ? `ID #${params.patientId} · ` : ''}
              {visitDate} · {doctorName}
            </Text>
          </View>
        </Card>

        {existingQuery.isLoading ? (
          <LoadingSkeleton count={4} height={70} />
        ) : (
          <>
            {/* Template Selector Pills in Deep Mint (PDF Page 5) */}
            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              contentContainerStyle={styles.tplRow}
            >
              {TEMPLATES.map((tpl) => {
                const active = templateType === tpl;
                return (
                  <Pressable
                    key={tpl}
                    onPress={() => setTemplateType(tpl)}
                    style={[styles.tplChip, active && styles.tplChipActive]}
                  >
                    <Text style={[styles.tplText, active && styles.tplTextActive]}>{tpl}</Text>
                  </Pressable>
                );
              })}
            </ScrollView>

            {params.prefillComplaints ? (
              <View style={styles.svPrefillBanner}>
                <Sparkles size={16} color={colors.lavender} />
                <Text style={styles.svPrefillText}>
                  Жалобы из анкеты Smart Visit уже подставлены
                </Text>
              </View>
            ) : null}

            <Card style={{ gap: spacing.md }}>
              <Input
                label="Пациент"
                value={patientName}
                onChangeText={setPatientName}
                placeholder="ФИО пациента"
              />
              <Input
                label="Жалобы"
                value={fields.complaints}
                onChangeText={(t) => setFields({ ...fields, complaints: t })}
                placeholder="Основные жалобы пациента..."
                multiline
                numberOfLines={3}
              />
              <Input
                label="Анамнез"
                value={fields.anamnesis}
                onChangeText={(t) => setFields({ ...fields, anamnesis: t })}
                placeholder="Анамнез заболевания и жизни..."
                multiline
                numberOfLines={3}
              />
              <Input
                label="Объективный осмотр"
                value={fields.objective_exam}
                onChangeText={(t) => setFields({ ...fields, objective_exam: t })}
                placeholder="Данные физикального или инструментального осмотра..."
                multiline
                numberOfLines={3}
              />
              <Input
                label="Результаты"
                value={fields.results}
                onChangeText={(t) => setFields({ ...fields, results: t })}
                placeholder="Результаты исследований..."
                multiline
                numberOfLines={2}
              />
              <Input
                label="Заключение"
                value={fields.conclusion}
                onChangeText={(t) => setFields({ ...fields, conclusion: t })}
                placeholder="Введите заключение..."
                multiline
                numberOfLines={3}
              />
              <Input
                label="Рекомендации"
                value={fields.recommendations}
                onChangeText={(t) => setFields({ ...fields, recommendations: t })}
                placeholder="Рекомендации по обследованию и наблюдению..."
                multiline
                numberOfLines={3}
              />
              <Input
                label="Повторный визит"
                value={fields.follow_up}
                onChangeText={(t) => setFields({ ...fields, follow_up: t })}
                placeholder="Например: повторный осмотр через 14 дней"
              />
            </Card>

            {errorMsg ? <Text style={styles.errorText}>{errorMsg}</Text> : null}
            {feedback ? <Text style={styles.successText}>{feedback}</Text> : null}
          </>
        )}
      </ScreenContainer>

      {/* Bottom Sticky Bar (PDF Page 5, honest local actions — NO fake e-signature) */}
      <View style={styles.stickyFooter}>
        <Button
          title="Просмотр"
          variant="outline"
          disabled={!savedId}
          onPress={() =>
            savedId
              ? router.push({
                  pathname: '/(doctor)/protocol-preview',
                  params: { id: savedId },
                })
              : undefined
          }
          leftIcon={<Eye size={16} color={colors.textPrimary} />}
          style={styles.footerBtnLeft}
        />
        <Button
          title="Сохранить черновик"
          variant="primary"
          loading={saveMutation.isPending}
          onPress={() => handleSave('draft')}
          leftIcon={<Save size={16} color={colors.textOnPrimary} />}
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
  title: {
    ...typography.h2,
    color: colors.textPrimary,
    flex: 1,
  },
  patientCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  patientName: {
    ...typography.h3,
    color: colors.textPrimary,
  },
  patientMeta: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  tplRow: {
    gap: spacing.xs,
  },
  tplChip: {
    paddingHorizontal: spacing.md,
    paddingVertical: 10,
    borderRadius: radii.full,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  tplChipActive: {
    backgroundColor: colors.mint,
    borderColor: colors.mint,
  },
  tplText: {
    ...typography.captionMedium,
    color: colors.textPrimary,
  },
  tplTextActive: {
    color: colors.textOnPrimary,
  },
  svPrefillBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
    backgroundColor: colors.lavenderLight,
    borderRadius: radii.md,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm + 2,
  },
  svPrefillText: {
    ...typography.captionMedium,
    color: colors.lavender,
    flex: 1,
  },
  errorText: {
    ...typography.caption,
    color: colors.danger,
  },
  successText: {
    ...typography.captionMedium,
    color: colors.mint,
    textAlign: 'center',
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
