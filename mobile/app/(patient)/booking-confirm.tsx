import React, { useMemo, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertCircle, ArrowLeft, CheckCircle2 } from 'lucide-react-native';
import { Badge } from '../../src/components/ui/Badge';
import { Button } from '../../src/components/ui/Button';
import { Card } from '../../src/components/ui/Card';
import { ErrorState, LoadingSkeleton, ScreenContainer } from '../../src/components/ui/Feedback';
import { Input } from '../../src/components/ui/Input';
import { api, ApiError } from '../../src/services/api';
import { scheduleAppointmentReminder } from '../../src/services/notifications';
import { useBookingStore } from '../../src/store/useBookingStore';
import { useBranchStore } from '../../src/store/useBranchStore';
import { useSessionStore } from '../../src/store/useSessionStore';
import { colors, radii, spacing, typography } from '../../src/theme/tokens';
import type { CreateAppointmentPayload } from '../../src/types/api';
import { formatDateRu, formatKzt } from '../../src/utils/formatters';

export default function BookingConfirmScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const session = useSessionStore((s) => s.session);
  const notificationsEnabled = useSessionStore((s) => s.notificationsEnabled);
  const {
    selectedService,
    selectedDoctor,
    selectedDate,
    selectedSlot,
    setLastCreatedAppointment,
  } = useBookingStore();

  const hasBoundPatientId = Boolean(session?.role === 'patient' && session.patient_id);
  const isDoctorRole = session?.role === 'doctor';
  const [selectedSourceId, setSelectedSourceId] = useState<number | null>(null);

  // Patient fields (Scenario B — ONLY allowed for doctor/admin role, never for patient sessions)
  const [clName, setClName] = useState('');
  const [clDob, setClDob] = useState('');
  const [clSex, setClSex] = useState<'0' | '1'>('0');
  const [clPhone, setClPhone] = useState('7777');
  const [clResident, setClResident] = useState<0 | 1>(1);
  const [clIin, setClIin] = useState('');
  const [clPassport, setClPassport] = useState('');
  const [formError, setFormError] = useState<string | null>(null);
  // One key per confirmation screen: a double tap or a retry after a network error can never
  // create a second appointment in MyDoc (the BFF replays the first result).
  const [idempotencyKey] = useState(
    () => `bk-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`,
  );

  const countriesQuery = useQuery({
    queryKey: ['countries'],
    queryFn: api.getCountries,
    staleTime: 10 * 60 * 1000,
  });

  const sourcesQuery = useQuery({
    queryKey: ['patient-sources'],
    queryFn: api.getPatientSources,
    staleTime: 5 * 60 * 1000,
  });

  const kzCountry = useMemo(() => {
    const list = countriesQuery.data ?? [];
    return list.find((c) => c.code === 'KZ') ?? list[0] ?? null;
  }, [countriesQuery.data]);

  const sources = sourcesQuery.data ?? [];
  const activeSourceId = selectedSourceId ?? sources[0]?.id ?? null;

  const createMutation = useMutation({
    mutationFn: (payload: CreateAppointmentPayload) => api.createAppointment(payload, idempotencyKey),
    onSuccess: (created) => {
      setFormError(null);
      setLastCreatedAppointment(created);
      if (notificationsEnabled) {
        void scheduleAppointmentReminder({
          appointmentId: created.id,
          day: created.day || selectedDate,
          timeFrom: created.time_from || selectedSlot?.from_time,
          doctorName: selectedDoctor?.fullname ?? null,
          serviceName: selectedService?.name ?? null,
        });
      }
      queryClient.invalidateQueries({ queryKey: ['journal'] });
      queryClient.invalidateQueries({ queryKey: ['booking-availability'] });
      queryClient.invalidateQueries({ queryKey: ['doctor-schedule'] });
      router.replace('/(patient)/booking-success');
    },
    onError: (err: Error) => {
      if (err instanceof ApiError && (err.code === 'SLOT_ALREADY_TAKEN' || err.code === 'NO_SUITABLE_WINDOW')) {
        setFormError(`${err.message} Вернитесь назад и выберите другой свободный слот.`);
      } else {
        setFormError(err.message);
      }
    },
  });

  const handleSubmit = () => {
    setFormError(null);
    if (!selectedBranch || !selectedService || !selectedDoctor || !selectedDate || !selectedSlot) {
      setFormError('Неполные данные записи. Пожалуйста, начните выбор заново.');
      return;
    }
    if (!kzCountry) {
      setFormError('Не удалось загрузить справочник стран из MyDoc.');
      return;
    }
    if (!activeSourceId) {
      setFormError(
        'Список источников пациентов (/patientsources) пуст. Создание записи без доступного источника запрещено.',
      );
      return;
    }

    if (session?.role === 'patient') {
      if (!hasBoundPatientId || !session.patient_id) {
        setFormError(
          'Сессия не привязана к карте пациента MyDoc (карта не подтверждена по телефону). Запись от имени другого лица запрещена.',
        );
        return;
      }
      createMutation.mutate({
        branch_id: selectedBranch.id,
        master_id: selectedDoctor.id,
        service_ids: String(selectedService.id),
        day: selectedDate,
        time_from: selectedSlot.from_time,
        country_id: kzCountry.id,
        source: activeSourceId,
        cl_id: session.patient_id,
      });
      return;
    }

    // Validate Scenario B
    if (clName.trim().length < 2) {
      setFormError('Укажите ФИО пациента.');
      return;
    }
    if (!/^\d{2}\.\d{2}\.\d{4}$/.test(clDob.trim())) {
      setFormError('Дата рождения должна быть в формате ДД.ММ.ГГГГ (например, 15.05.1992).');
      return;
    }
    const phoneDigits = clPhone.replace(/\D+/g, '');
    if (phoneDigits.length < 10) {
      setFormError('Укажите корректный номер телефона с кодом страны (например, 77771234567).');
      return;
    }
    if (clResident === 1 && !/^\d{12}$/.test(clIin.trim())) {
      setFormError('Для резидента РК требуется ИИН из 12 цифр.');
      return;
    }
    if (clResident === 0 && clPassport.trim().length < 4) {
      setFormError('Для нерезидента требуется указать номер паспорта.');
      return;
    }

    createMutation.mutate({
      branch_id: selectedBranch.id,
      master_id: selectedDoctor.id,
      service_ids: String(selectedService.id),
      day: selectedDate,
      time_from: selectedSlot.from_time,
      country_id: kzCountry.id,
      source: activeSourceId,
      cl_name: clName.trim(),
      cl_dob: clDob.trim(),
      cl_sex: clSex,
      cl_phone: phoneDigits,
      cl_resident: clResident,
      cl_iin: clResident === 1 ? clIin.trim() : undefined,
      cl_passport: clResident === 0 ? clPassport.trim() : undefined,
    });
  };

  return (
    <ScreenContainer edges={['top', 'bottom']}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={styles.backBtn} hitSlop={8}>
          <ArrowLeft size={20} color={colors.textPrimary} />
          <Text style={styles.backText}>Время</Text>
        </Pressable>
        <Badge label="Шаг 7–8 из 8" tone="primary" />
      </View>

      <Text style={styles.title}>Подтверждение записи</Text>

      <Card style={styles.summaryCard}>
        <Text style={styles.summaryBranch}>{selectedBranch?.name}</Text>
        <Text style={styles.summaryTitle}>{selectedService?.name}</Text>
        <Text style={styles.summaryLine}>Врач: {selectedDoctor?.fullname}</Text>
        <Text style={styles.summaryLine}>
          Дата и время: {formatDateRu(selectedDate)}, {selectedSlot?.from_time}
        </Text>
        <Text style={styles.summaryPrice}>
          Стоимость: {formatKzt(selectedDoctor?.cost ?? selectedService?.cost)}
        </Text>
      </Card>

      {sourcesQuery.isLoading || countriesQuery.isLoading ? (
        <LoadingSkeleton count={1} height={60} />
      ) : sourcesQuery.isError ? (
        <ErrorState
          message={(sourcesQuery.error as Error).message}
          onRetry={() => sourcesQuery.refetch()}
        />
      ) : sources.length === 0 ? (
        <ErrorState
          title="Источники пациентов недоступны"
          message="MyDoc API вернул пустой список /patientsources. Отправка POST /appointments без валидного source невозможна."
          onRetry={() => sourcesQuery.refetch()}
        />
      ) : (
        <Card style={styles.formCard}>
          <Text style={styles.sectionLabel}>Источник записи (из /patientsources)</Text>
          <View style={styles.chipRow}>
            {sources.slice(0, 6).map((src) => {
              const active = activeSourceId === src.id;
              return (
                <Pressable
                  key={src.id}
                  onPress={() => setSelectedSourceId(src.id)}
                  style={[styles.chip, active && styles.chipActive]}
                >
                  <Text style={[styles.chipText, active && styles.chipTextActive]}>{src.name}</Text>
                </Pressable>
              );
            })}
          </View>

          <Text style={[styles.sectionLabel, { marginTop: spacing.xs }]}>Данные пациента</Text>
          {hasBoundPatientId && session?.patient_id ? (
            <View style={styles.patientOptionActive}>
              <View style={{ flex: 1, gap: 2 }}>
                <Text style={styles.patientName}>{session.display_name}</Text>
                <Text style={styles.helperText}>
                  Профиль из сессии Demo Auth · ID #{session.patient_id} · {session.phone_masked}
                </Text>
              </View>
              <CheckCircle2 size={18} color={colors.primary} />
            </View>
          ) : !isDoctorRole ? (
            <View style={styles.errorBox}>
              <AlertCircle size={16} color={colors.danger} />
              <Text style={styles.errorText}>
                Для оформления онлайн-записи из кабинета пациента необходим привязанный ID пациента в сессии (DEMO_PATIENT_ID). Оформление записи с чужими персональными данными запрещено.
              </Text>
            </View>
          ) : (
            <View style={{ gap: spacing.sm }}>
              <Input
                label="ФИО пациента"
                value={clName}
                onChangeText={setClName}
                placeholder="Нурланова Айгерим Сериковна"
              />
              <Input
                label="Дата рождения (ДД.ММ.ГГГГ)"
                value={clDob}
                onChangeText={setClDob}
                placeholder="15.05.1992"
                keyboardType="numbers-and-punctuation"
              />
              <Input
                label="Телефон (с кодом страны)"
                value={clPhone}
                onChangeText={setClPhone}
                placeholder="77771234567"
                keyboardType="phone-pad"
              />

              <View style={styles.inlineGroup}>
                <View style={{ flex: 1, gap: 6 }}>
                  <Text style={styles.fieldLabel}>Пол</Text>
                  <View style={styles.segment}>
                    <Pressable
                      onPress={() => setClSex('0')}
                      style={[styles.segBtn, clSex === '0' && styles.segActive]}
                    >
                      <Text style={[styles.segText, clSex === '0' && styles.segTextActive]}>Жен</Text>
                    </Pressable>
                    <Pressable
                      onPress={() => setClSex('1')}
                      style={[styles.segBtn, clSex === '1' && styles.segActive]}
                    >
                      <Text style={[styles.segText, clSex === '1' && styles.segTextActive]}>Муж</Text>
                    </Pressable>
                  </View>
                </View>

                <View style={{ flex: 1, gap: 6 }}>
                  <Text style={styles.fieldLabel}>Резидент РК</Text>
                  <View style={styles.segment}>
                    <Pressable
                      onPress={() => setClResident(1)}
                      style={[styles.segBtn, clResident === 1 && styles.segActive]}
                    >
                      <Text style={[styles.segText, clResident === 1 && styles.segTextActive]}>Да</Text>
                    </Pressable>
                    <Pressable
                      onPress={() => setClResident(0)}
                      style={[styles.segBtn, clResident === 0 && styles.segActive]}
                    >
                      <Text style={[styles.segText, clResident === 0 && styles.segTextActive]}>Нет</Text>
                    </Pressable>
                  </View>
                </View>
              </View>

              {clResident === 1 ? (
                <Input
                  label="ИИН (12 цифр)"
                  value={clIin}
                  onChangeText={setClIin}
                  placeholder="920515400123"
                  keyboardType="number-pad"
                />
              ) : (
                <Input
                  label="Номер паспорта"
                  value={clPassport}
                  onChangeText={setClPassport}
                  placeholder="N1234567"
                />
              )}
            </View>
          )}

          {formError ? (
            <View style={styles.errorBox}>
              <AlertCircle size={16} color={colors.danger} />
              <Text style={styles.errorText}>{formError}</Text>
            </View>
          ) : null}

          <Button
            title="Подтвердить и записаться"
            onPress={handleSubmit}
            loading={createMutation.isPending}
            disabled={createMutation.isPending || sources.length === 0 || (!isDoctorRole && !hasBoundPatientId)}
          />
        </Card>
      )}
    </ScreenContainer>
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
  summaryCard: {
    gap: 4,
    backgroundColor: colors.primarySoft,
    borderColor: colors.primaryLight,
  },
  summaryBranch: {
    ...typography.micro,
    color: colors.primaryDark,
  },
  summaryTitle: {
    ...typography.h3,
    color: colors.textPrimary,
  },
  summaryLine: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  summaryPrice: {
    ...typography.bodyMedium,
    fontWeight: '700',
    color: colors.primaryDark,
    marginTop: 4,
  },
  formCard: {
    gap: spacing.md,
  },
  sectionLabel: {
    ...typography.h3,
    color: colors.textPrimary,
  },
  fieldLabel: {
    ...typography.captionMedium,
    color: colors.textPrimary,
  },
  chipRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing.xs,
  },
  chip: {
    paddingHorizontal: spacing.sm,
    paddingVertical: 6,
    borderRadius: radii.full,
    backgroundColor: colors.background,
    borderWidth: 1,
    borderColor: colors.border,
  },
  chipActive: {
    backgroundColor: colors.primary,
    borderColor: colors.primary,
  },
  chipText: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  chipTextActive: {
    color: colors.textOnPrimary,
    fontWeight: '600',
  },
  segment: {
    flexDirection: 'row',
    backgroundColor: colors.surfaceMuted,
    borderRadius: radii.md,
    padding: 3,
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
  inlineGroup: {
    flexDirection: 'row',
    gap: spacing.sm,
  },
  patientOptionActive: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: spacing.sm,
    borderRadius: radii.md,
    borderWidth: 1,
    borderColor: colors.primary,
    backgroundColor: colors.primarySoft,
  },
  patientName: {
    ...typography.bodyMedium,
    color: colors.textPrimary,
  },
  helperText: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  errorBox: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: spacing.xs,
    backgroundColor: colors.dangerBg,
    padding: spacing.sm,
    borderRadius: radii.sm,
  },
  errorText: {
    ...typography.caption,
    color: colors.danger,
    flex: 1,
  },
});
