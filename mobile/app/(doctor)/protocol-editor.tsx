import React, { useEffect, useMemo, useState } from 'react';
import { Alert, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, usePreventRemove, useRouter } from 'expo-router';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, Check, ChevronLeft, Eye, Save, Sparkles, X } from 'lucide-react-native';
import { BranchSelector } from '../../src/components/domain/BranchSelector';
import { Badge, LocalDisclaimerBanner } from '../../src/components/ui/Badge';
import { Button } from '../../src/components/ui/Button';
import { Card } from '../../src/components/ui/Card';
import { Avatar, LoadingSkeleton, ScreenContainer } from '../../src/components/ui/Feedback';
import { Input } from '../../src/components/ui/Input';
import { ApiError, api } from '../../src/services/api';
import { useBranchStore } from '../../src/store/useBranchStore';
import { useSessionStore } from '../../src/store/useSessionStore';
import { colors, radii, shadows, spacing, typography } from '../../src/theme/tokens';
import type {
  AIProtocolDraft,
  AIStructureResponse,
  ProtocolFields,
  ProtocolStatus,
  ProtocolTemplateCode,
} from '../../src/types/api';
import { getTodayAlmatyIso } from '../../src/utils/formatters';
import {
  EMPTY_PROTOCOL_FIELDS,
  FALLBACK_TEMPLATES,
  LOCAL_PROTOCOL_NOTICE,
  PROTOCOL_STATUS_META,
  SYNC_STATUS_LABEL,
} from '../../src/utils/protocols';

const FIELD_ORDER: Array<keyof ProtocolFields> = [
  'complaints',
  'anamnesis',
  'objective_exam',
  'results',
  'conclusion',
  'recommendations',
  'follow_up',
];

// AI draft keys -> protocol fields.
const AI_TO_PROTOCOL: Record<keyof AIProtocolDraft, keyof ProtocolFields> = {
  complaints: 'complaints',
  anamnesis: 'anamnesis',
  objective_exam: 'objective_exam',
  examination_results: 'results',
  doctor_conclusion: 'conclusion',
  recommendations: 'recommendations',
};

const FALLBACK_LABELS: Record<keyof ProtocolFields, string> = {
  complaints: 'Жалобы',
  anamnesis: 'Анамнез',
  objective_exam: 'Объективный осмотр',
  results: 'Результаты обследований',
  conclusion: 'Заключение врача',
  recommendations: 'Рекомендации',
  follow_up: 'Повторный визит',
};

interface ReviewItem {
  target: keyof ProtocolFields;
  value: string;
  apply: boolean;
}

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
    prefillNotes?: string;
  }>();

  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const { session, selectedDoctorId, selectedDoctorName } = useSessionStore();

  const [savedId, setSavedId] = useState<string | null>(params.protocolId || null);
  const [status, setStatus] = useState<ProtocolStatus>('draft');
  const [patientName, setPatientName] = useState(params.patientName || '');
  const [doctorName, setDoctorName] = useState(selectedDoctorName || session?.display_name || 'Врач');
  const [visitDate, setVisitDate] = useState(params.visitDate || getTodayAlmatyIso());
  const [templateCode, setTemplateCode] = useState<ProtocolTemplateCode>('consultation');
  const [fields, setFields] = useState<ProtocolFields>({
    ...EMPTY_PROTOCOL_FIELDS,
    complaints: params.prefillComplaints || '',
    anamnesis: params.prefillAnamnesis || '',
  });
  const [aiAssisted, setAiAssisted] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // AI assistant state
  const [notes, setNotes] = useState(params.prefillNotes || '');
  const [aiResult, setAiResult] = useState<AIStructureResponse | null>(null);
  const [review, setReview] = useState<ReviewItem[]>([]);
  const [aiError, setAiError] = useState<string | null>(null);

  const templatesQuery = useQuery({
    queryKey: ['protocol-templates'],
    queryFn: api.getProtocolTemplates,
    staleTime: 30 * 60 * 1000,
  });
  const templates = templatesQuery.data?.length ? templatesQuery.data : FALLBACK_TEMPLATES;
  const activeTemplate = templates.find((t) => t.code === templateCode) ?? templates[0];

  const aiStatusQuery = useQuery({
    queryKey: ['ai-status'],
    queryFn: api.getAIStatus,
    staleTime: 60 * 1000,
    retry: 0,
  });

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
      setTemplateCode(p.template_code);
      setStatus(p.status);
      setAiAssisted(p.ai_assisted);
      setFields(p.fields);
      setDirty(false);
    }
  }, [existingQuery.data]);

  // Protect against accidental data loss (back button, gesture, hardware back).
  usePreventRemove(dirty, ({ repeat }) => {
    Alert.alert('Несохранённые изменения', 'Выйти без сохранения? Изменения протокола будут потеряны.', [
      { text: 'Остаться', style: 'cancel' },
      {
        text: 'Выйти',
        style: 'destructive',
        onPress: () => {
          setDirty(false);
          repeat();
        },
      },
    ]);
  });

  const updateField = (key: keyof ProtocolFields, value: string) => {
    setFields((prev) => ({ ...prev, [key]: value }));
    setDirty(true);
  };

  const saveMutation = useMutation({
    mutationFn: async (nextStatus: ProtocolStatus) => {
      if (!selectedBranch?.id) {
        throw new Error('Выберите филиал перед сохранением протокола.');
      }
      if (savedId) {
        return api.updateProtocol(savedId, {
          template_code: templateCode,
          status: nextStatus,
          ai_assisted: aiAssisted,
          fields,
        });
      }
      return api.createProtocol({
        branch_id: selectedBranch.id,
        appointment_id: params.appointmentId ? Number(params.appointmentId) : null,
        smart_visit_id: params.smartVisitId || null,
        patient_id: params.patientId ? Number(params.patientId) : null,
        patient_name: patientName.trim(),
        doctor_id: selectedDoctorId,
        doctor_name: doctorName.trim() || 'Врач',
        visit_date: visitDate.trim() || getTodayAlmatyIso(),
        template_code: templateCode,
        status: nextStatus,
        ai_assisted: aiAssisted,
        fields,
      });
    },
    onSuccess: (res) => {
      setErrorMsg(null);
      setSavedId(res.id);
      setStatus(res.status);
      setDirty(false);
      setFeedback(
        res.status === 'completed_local'
          ? 'Протокол завершён и сохранён локально. В MyDoc не отправлен.'
          : 'Черновик сохранён локально. В MyDoc не отправлен.',
      );
      queryClient.invalidateQueries({ queryKey: ['protocols'] });
      queryClient.invalidateQueries({ queryKey: ['protocol', res.id] });
    },
    onError: (err: Error) => setErrorMsg(err.message),
  });

  const handleSave = (nextStatus: ProtocolStatus) => {
    setFeedback(null);
    setErrorMsg(null);
    if (!patientName.trim()) {
      setErrorMsg('Укажите ФИО пациента.');
      return;
    }
    if (nextStatus === 'completed_local') {
      Alert.alert(
        'Завершить протокол?',
        'Протокол станет доступен пациенту в приложении. Он сохраняется локально и НЕ отправляется в MyDoc.',
        [
          { text: 'Отмена', style: 'cancel' },
          { text: 'Завершить', onPress: () => saveMutation.mutate(nextStatus) },
        ],
      );
      return;
    }
    saveMutation.mutate(nextStatus);
  };

  const aiMutation = useMutation({
    mutationFn: () => api.structureProtocolWithAI({ protocol_type: templateCode, source_text: notes.trim() }),
    onSuccess: (res) => {
      setAiError(null);
      setAiResult(res);
      const items: ReviewItem[] = [];
      (Object.keys(AI_TO_PROTOCOL) as Array<keyof AIProtocolDraft>).forEach((k) => {
        const value = (res.draft[k] || '').trim();
        if (!value) return;
        const target = AI_TO_PROTOCOL[k];
        // Never overwrite text the doctor already typed unless they explicitly opt in.
        items.push({ target, value, apply: !fields[target].trim() });
      });
      setReview(items);
    },
    onError: (err: Error) => {
      setAiResult(null);
      setReview([]);
      const code = err instanceof ApiError ? err.code : '';
      setAiError(
        code === 'AI_TIMEOUT' || code === 'AI_PROVIDER_ERROR' || code === 'NETWORK_ERROR' || code === 'TIMEOUT_ERROR'
          ? `${err.message} Вы можете заполнить протокол вручную.`
          : err.message,
      );
    },
  });

  const aiConfigured = aiStatusQuery.data?.configured ?? false;
  const aiUnavailableMsg =
    aiStatusQuery.isError
      ? 'Не удалось проверить AI-ассистента. Протокол можно заполнить вручную.'
      : aiStatusQuery.data && !aiStatusQuery.data.configured
        ? aiStatusQuery.data.message
        : null;

  const runAI = () => {
    setAiError(null);
    if (notes.trim().length < 10) {
      setAiError('Введите заметки (не менее 10 символов).');
      return;
    }
    aiMutation.mutate();
  };

  const applyReview = () => {
    const chosen = review.filter((r) => r.apply && r.value.trim());
    if (!chosen.length) {
      setAiError('Не выбрано ни одного поля для применения.');
      return;
    }
    setFields((prev) => {
      const next = { ...prev };
      chosen.forEach((r) => {
        next[r.target] = r.value.trim();
      });
      return next;
    });
    setAiAssisted(true);
    setDirty(true);
    setAiResult(null);
    setReview([]);
    setFeedback(`AI-черновик применён к ${chosen.length} полям. Проверьте текст и сохраните протокол.`);
  };

  const discardReview = () => {
    setAiResult(null);
    setReview([]);
  };

  const labelFor = (key: keyof ProtocolFields) => activeTemplate?.fields?.[key] ?? FALLBACK_LABELS[key];
  const visibleFields = useMemo(
    () => FIELD_ORDER.filter((k) => Boolean(activeTemplate?.fields?.[k]) || Boolean(fields[k].trim())),
    [activeTemplate, fields],
  );
  const statusMeta = PROTOCOL_STATUS_META[status];

  return (
    <View style={styles.root}>
      <ScreenContainer edges={['top']} contentStyle={{ paddingBottom: 150 }}>
        <View style={styles.topBar}>
          <Pressable onPress={() => router.back()} style={styles.backCircle} accessibilityLabel="Назад">
            <ChevronLeft size={22} color={colors.textPrimary} />
          </Pressable>
          <Text style={styles.title} numberOfLines={1}>
            Протокол приёма
          </Text>
          <Badge label={statusMeta.label} tone={statusMeta.tone} />
        </View>

        <LocalDisclaimerBanner text={`${LOCAL_PROTOCOL_NOTICE}. Метода сохранения протоколов нет в MyDoc API v1.1.`} />

        <Card style={styles.patientCard}>
          <Avatar name={patientName || 'Пациент'} size={46} tone="blush" />
          <View style={{ flex: 1, gap: 2 }}>
            <Text style={styles.patientName}>{patientName || 'Новый пациент'}</Text>
            <Text style={styles.patientMeta}>
              {params.patientId ? `Карта MyDoc #${params.patientId} · ` : ''}
              {visitDate} · {doctorName}
            </Text>
            <Text style={styles.syncMeta}>
              {selectedBranch?.name ? `${selectedBranch.name} · ` : ''}
              {SYNC_STATUS_LABEL}
              {aiAssisted ? ' · с помощью AI' : ''}
            </Text>
          </View>
        </Card>

        {/* The branch is fixed once the protocol exists; for a new one the doctor confirms it here
            (deep links / app restarts may open the editor before any branch was chosen). */}
        {!savedId ? <BranchSelector compact /> : null}

        {existingQuery.isLoading ? (
          <LoadingSkeleton count={4} height={70} />
        ) : (
          <>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.tplRow}>
              {templates.map((tpl) => {
                const active = templateCode === tpl.code;
                return (
                  <Pressable
                    key={tpl.code}
                    onPress={() => {
                      setTemplateCode(tpl.code);
                      setDirty(true);
                    }}
                    style={[styles.tplChip, active && styles.tplChipActive]}
                    accessibilityRole="button"
                    accessibilityState={{ selected: active }}
                  >
                    <Text style={[styles.tplText, active && styles.tplTextActive]}>{tpl.label}</Text>
                  </Pressable>
                );
              })}
            </ScrollView>

            {params.prefillComplaints ? (
              <View style={styles.svPrefillBanner}>
                <Sparkles size={16} color={colors.lavender} />
                <Text style={styles.svPrefillText}>Жалобы из анкеты Smart Visit уже подставлены</Text>
              </View>
            ) : null}

            {/* MyDoc AI — Protocol Assistant */}
            <Card style={styles.aiCard}>
              <View style={styles.aiHeader}>
                <Sparkles size={18} color={colors.lavender} />
                <Text style={styles.aiTitle}>MyDoc AI · помощник протокола</Text>
              </View>
              <Text style={styles.aiHint}>
                Вставьте свои заметки — AI разнесёт их по полям протокола. AI не ставит диагноз и не назначает
                лечение: пустые поля остаются пустыми. Не указывайте ИИН и телефоны.
              </Text>
              <Input
                value={notes}
                onChangeText={setNotes}
                placeholder="Например: жалобы на периодическую головную боль несколько дней…"
                multiline
                numberOfLines={4}
                editable={!aiMutation.isPending}
              />
              {aiUnavailableMsg ? <Text style={styles.aiWarn}>{aiUnavailableMsg}</Text> : null}
              <Button
                title={aiMutation.isPending ? 'AI обрабатывает заметки…' : 'AI: структурировать'}
                variant="lavender"
                loading={aiMutation.isPending}
                disabled={!aiConfigured || aiMutation.isPending}
                onPress={runAI}
                leftIcon={<Sparkles size={16} color={colors.textOnPrimary} />}
              />
              {aiMutation.isPending ? (
                <Text style={styles.aiHint}>Локальная модель может отвечать до 1–2 минут.</Text>
              ) : null}
              {aiError ? <Text style={styles.errorText}>{aiError}</Text> : null}
            </Card>

            {aiResult ? (
              <Card style={styles.reviewCard}>
                <View style={styles.rowBetween}>
                  <Badge label="Создано с помощью AI" tone="lavender" />
                  <Badge label="Черновик" tone="warning" />
                </View>
                <View style={styles.warnRow}>
                  <AlertTriangle size={16} color={colors.warning} />
                  <Text style={styles.warnText}>Проверьте и подтвердите содержимое перед применением.</Text>
                </View>
                {review.length === 0 ? (
                  <Text style={styles.aiHint}>
                    В заметках не найдено информации для полей протокола. Заполните протокол вручную.
                  </Text>
                ) : (
                  review.map((item, idx) => {
                    const hasExisting = Boolean(fields[item.target].trim());
                    return (
                      <View key={item.target} style={styles.reviewItem}>
                        <Pressable
                          style={styles.applyRow}
                          onPress={() =>
                            setReview((prev) => prev.map((r, i) => (i === idx ? { ...r, apply: !r.apply } : r)))
                          }
                          accessibilityRole="checkbox"
                          accessibilityState={{ checked: item.apply }}
                        >
                          <View style={[styles.checkbox, item.apply && styles.checkboxOn]}>
                            {item.apply ? <Check size={14} color={colors.textOnPrimary} /> : null}
                          </View>
                          <Text style={styles.reviewLabel}>{labelFor(item.target)}</Text>
                        </Pressable>
                        {hasExisting ? (
                          <Text style={styles.aiWarn}>
                            В протоколе уже есть текст: при применении он будет заменён.
                          </Text>
                        ) : null}
                        <Input
                          value={item.value}
                          onChangeText={(t) =>
                            setReview((prev) => prev.map((r, i) => (i === idx ? { ...r, value: t } : r)))
                          }
                          multiline
                          numberOfLines={2}
                        />
                      </View>
                    );
                  })
                )}
                {aiResult.clarification_needed.length ? (
                  <View style={styles.clarifyBox}>
                    <Text style={styles.reviewLabel}>Требует уточнения</Text>
                    {aiResult.clarification_needed.map((c) => (
                      <Text key={c} style={styles.aiHint}>
                        • {c}
                      </Text>
                    ))}
                  </View>
                ) : null}
                <Text style={styles.micro}>
                  Модель: {aiResult.provider} · {aiResult.model}
                </Text>
                <View style={styles.reviewActions}>
                  <Button
                    title="Отменить"
                    variant="outline"
                    onPress={discardReview}
                    leftIcon={<X size={16} color={colors.textPrimary} />}
                    style={{ flex: 1 }}
                  />
                  <Button
                    title="Применить к протоколу"
                    variant="lavender"
                    disabled={review.length === 0}
                    onPress={applyReview}
                    leftIcon={<Check size={16} color={colors.textOnPrimary} />}
                    style={{ flex: 1.4 }}
                  />
                </View>
              </Card>
            ) : null}

            <Card style={{ gap: spacing.md }}>
              <Input
                label="Пациент"
                value={patientName}
                onChangeText={(t) => {
                  setPatientName(t);
                  setDirty(true);
                }}
                placeholder="ФИО пациента"
                editable={!savedId}
              />
              {visibleFields.map((key) => (
                <Input
                  key={key}
                  label={labelFor(key)}
                  value={fields[key]}
                  onChangeText={(t) => updateField(key, t)}
                  placeholder={`${labelFor(key)}…`}
                  multiline={key !== 'follow_up'}
                  numberOfLines={key === 'follow_up' ? 1 : 3}
                />
              ))}
            </Card>

            {errorMsg ? <Text style={styles.errorText}>{errorMsg}</Text> : null}
            {feedback ? <Text style={styles.successText}>{feedback}</Text> : null}
          </>
        )}
      </ScreenContainer>

      <View style={styles.stickyFooter}>
        <View style={styles.footerRow}>
          <Button
            title="Просмотр"
            variant="outline"
            disabled={!savedId || dirty}
            onPress={() =>
              savedId ? router.push({ pathname: '/(doctor)/protocol-preview', params: { id: savedId } }) : undefined
            }
            leftIcon={<Eye size={16} color={colors.textPrimary} />}
            style={{ flex: 1 }}
          />
          <Button
            title={status === 'completed_local' ? 'Сохранить' : 'Черновик'}
            variant="secondary"
            loading={saveMutation.isPending && saveMutation.variables !== 'completed_local'}
            onPress={() => handleSave(status === 'completed_local' ? 'completed_local' : 'draft')}
            leftIcon={<Save size={16} color={colors.textPrimary} />}
            style={{ flex: 1 }}
          />
        </View>
        {status !== 'completed_local' ? (
          <Button
            title="Завершить протокол (локально)"
            variant="mint"
            loading={saveMutation.isPending && saveMutation.variables === 'completed_local'}
            onPress={() => handleSave('completed_local')}
            leftIcon={<Check size={16} color={colors.textOnPrimary} />}
          />
        ) : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.background },
  topBar: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: spacing.sm },
  backCircle: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
    ...shadows.subtle,
  },
  title: { ...typography.h2, color: colors.textPrimary, flex: 1 },
  patientCard: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  patientName: { ...typography.h3, color: colors.textPrimary },
  patientMeta: { ...typography.caption, color: colors.textSecondary },
  syncMeta: { ...typography.micro, color: colors.warning },
  tplRow: { gap: spacing.xs },
  tplChip: {
    paddingHorizontal: spacing.md,
    paddingVertical: 10,
    borderRadius: radii.full,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  tplChipActive: { backgroundColor: colors.mint, borderColor: colors.mint },
  tplText: { ...typography.captionMedium, color: colors.textPrimary },
  tplTextActive: { color: colors.textOnPrimary },
  svPrefillBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
    backgroundColor: colors.lavenderLight,
    borderRadius: radii.md,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm + 2,
  },
  svPrefillText: { ...typography.captionMedium, color: colors.lavender, flex: 1 },
  aiCard: { gap: spacing.sm, borderWidth: 1, borderColor: colors.lavenderLight },
  aiHeader: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs },
  aiTitle: { ...typography.h3, color: colors.lavenderDark },
  aiHint: { ...typography.caption, color: colors.textSecondary },
  aiWarn: { ...typography.caption, color: colors.warning },
  reviewCard: { gap: spacing.sm, backgroundColor: colors.lavenderLight },
  rowBetween: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  warnRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs },
  warnText: { ...typography.captionMedium, color: colors.warning, flex: 1 },
  reviewItem: { gap: 6 },
  applyRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm, minHeight: 36 },
  checkbox: {
    width: 22,
    height: 22,
    borderRadius: 6,
    borderWidth: 2,
    borderColor: colors.lavender,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.surface,
  },
  checkboxOn: { backgroundColor: colors.lavender },
  reviewLabel: { ...typography.captionMedium, color: colors.textPrimary },
  clarifyBox: { gap: 4, backgroundColor: colors.surface, borderRadius: radii.md, padding: spacing.sm },
  reviewActions: { flexDirection: 'row', gap: spacing.sm },
  micro: { ...typography.micro, color: colors.textMuted },
  errorText: { ...typography.caption, color: colors.danger },
  successText: { ...typography.captionMedium, color: colors.mint, textAlign: 'center' },
  stickyFooter: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: colors.surface,
    borderTopWidth: 1,
    borderTopColor: colors.border,
    paddingHorizontal: spacing.md,
    paddingTop: spacing.sm,
    paddingBottom: spacing.lg,
    gap: spacing.xs,
  },
  footerRow: { flexDirection: 'row', gap: spacing.sm },
});
