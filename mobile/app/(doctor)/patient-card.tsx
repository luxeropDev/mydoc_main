import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, FileEdit, FlaskConical, Sparkles } from 'lucide-react-native';
import { AppointmentCard } from '../../src/components/domain/DomainCards';
import { Badge } from '../../src/components/ui/Badge';
import { Button } from '../../src/components/ui/Button';
import { Card } from '../../src/components/ui/Card';
import {
  Avatar,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  ScreenContainer,
  SectionHeader,
} from '../../src/components/ui/Feedback';
import { api } from '../../src/services/api';
import { useBranchStore } from '../../src/store/useBranchStore';
import { colors, radii, spacing, typography } from '../../src/theme/tokens';
import { getTodayAlmatyIso } from '../../src/utils/formatters';
import { PROTOCOL_STATUS_META, SYNC_STATUS_LABEL } from '../../src/utils/protocols';

export default function DoctorPatientCardScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{
    patientId?: string;
    patientName?: string;
    appointmentId?: string;
    visitDate?: string;
  }>();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const patientId = Number(params.patientId || 0);

  const patientQuery = useQuery({
    queryKey: ['patient-detail', patientId],
    queryFn: () => api.getPatients({ id: patientId, limit: 1 }),
    enabled: patientId > 0,
  });

  const journalQuery = useQuery({
    queryKey: ['journal', 'patient-card', selectedBranch?.id, patientId],
    queryFn: () =>
      api.getJournal({
        branch_id: selectedBranch?.id,
        patient_id: patientId,
        rec_status: 1,
      }),
    enabled: patientId > 0,
  });

  const examsQuery = useQuery({
    queryKey: ['patient-seeing', 'card', selectedBranch?.id, patientId],
    queryFn: () =>
      api.getPatientSeeing({
        branch_id: selectedBranch?.id,
        patient_id: patientId,
      }),
    enabled: patientId > 0,
  });

  const smartVisitsQuery = useQuery({
    queryKey: ['smart-visits', 'card', selectedBranch?.id],
    queryFn: () => api.listSmartVisits({ branch_id: selectedBranch?.id }),
    enabled: Boolean(selectedBranch?.id),
  });

  const protocolsQuery = useQuery({
    queryKey: ['protocols', 'patient-card', selectedBranch?.id, patientId],
    queryFn: () => api.listProtocols({ branch_id: selectedBranch?.id, patient_id: patientId }),
    enabled: patientId > 0 && Boolean(selectedBranch?.id),
  });

  const patient = patientQuery.data?.[0];
  const displayName = patient?.fio || params.patientName || `Пациент #${patientId}`;
  const visits = journalQuery.data ?? [];
  const exams = examsQuery.data?.data ?? [];
  const relatedBriefs = (smartVisitsQuery.data ?? []).filter(
    (sv) => sv.patient_id === patientId || (params.appointmentId && sv.appointment_id === Number(params.appointmentId)),
  );

  return (
    <ScreenContainer edges={['top', 'bottom']}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={styles.backBtn} hitSlop={8}>
          <ArrowLeft size={20} color={colors.textPrimary} />
          <Text style={styles.backText}>Назад</Text>
        </Pressable>
        <Badge label={`ID #${patientId}`} tone="neutral" />
      </View>

      <Card style={styles.patientHero}>
        <Avatar name={displayName} size={54} />
        <View style={{ flex: 1, gap: 4 }}>
          <Text style={styles.name}>{displayName}</Text>
          <Text style={styles.meta}>
            {patient?.dob ? `Дата рождения: ${patient.dob}` : 'Дата рождения не указана'}
          </Text>
          {patient?.iin_masked ? (
            <Text style={styles.meta}>ИИН: {patient.iin_masked}</Text>
          ) : null}
        </View>
      </Card>

      <Button
        title="Открыть редактор локального протокола"
        onPress={() =>
          router.push({
            pathname: '/(doctor)/protocol-editor',
            params: {
              patientId: String(patientId),
              patientName: displayName,
              appointmentId: params.appointmentId ?? '',
              visitDate: params.visitDate || getTodayAlmatyIso(),
            },
          })
        }
        leftIcon={<FileEdit size={18} color={colors.textOnPrimary} />}
      />
      <Button
        title="Анализы, документы, УЗИ"
        variant="outline"
        onPress={() =>
          router.push({
            pathname: '/(doctor)/patient-records',
            params: { patientId: String(patientId), patientName: displayName },
          })
        }
        leftIcon={<FlaskConical size={18} color={colors.textPrimary} />}
      />

      <SectionHeader title="Протоколы пациента (локально)" />
      {protocolsQuery.isLoading ? (
        <LoadingSkeleton count={1} height={64} />
      ) : (protocolsQuery.data ?? []).length === 0 ? (
        <Text style={styles.meta}>В этом филиале протоколов для пациента ещё нет.</Text>
      ) : (
        (protocolsQuery.data ?? []).map((proto) => {
          const st = PROTOCOL_STATUS_META[proto.status] ?? PROTOCOL_STATUS_META.draft;
          return (
            <Card
              key={proto.id}
              onPress={() => router.push({ pathname: '/(doctor)/protocol-editor', params: { protocolId: proto.id } })}
              style={{ gap: 4 }}
            >
              <View style={styles.rowBetween}>
                <Text style={styles.cardTitle}>{proto.template_type}</Text>
                <Badge label={st.label} tone={st.tone} />
              </View>
              <Text style={styles.meta}>
                {proto.visit_date} · {proto.doctor_name} · {SYNC_STATUS_LABEL}
              </Text>
            </Card>
          );
        })
      )}

      {relatedBriefs.length > 0 ? (
        <>
          <SectionHeader title="Smart Visit Brief" />
          {relatedBriefs.map((sv) => (
            <Card
              key={sv.id}
              onPress={() =>
                router.push({
                  pathname: '/(doctor)/smart-visit-brief',
                  params: { id: sv.id },
                })
              }
              style={styles.svCard}
            >
              <View style={styles.rowBetween}>
                <View style={styles.rowIcon}>
                  <Sparkles size={16} color={colors.primary} />
                  <Text style={styles.cardTitle}>{sv.brief.reason_for_visit}</Text>
                </View>
                <Badge label="Открыть Brief" tone="primary" />
              </View>
              <Text style={styles.meta} numberOfLines={2}>
                {sv.brief.patient_complaints}
              </Text>
            </Card>
          ))}
        </>
      ) : null}

      <SectionHeader title={`История обращений (${visits.length})`} />
      {journalQuery.isLoading ? (
        <LoadingSkeleton count={2} height={96} />
      ) : journalQuery.isError ? (
        <ErrorState
          message={(journalQuery.error as Error).message}
          onRetry={() => journalQuery.refetch()}
        />
      ) : visits.length === 0 ? (
        <EmptyState
          title="Нет записей в журнале"
          description="У этого пациента пока нет обращений в выбранном филиале."
        />
      ) : (
        <View style={{ gap: spacing.sm }}>
          {visits.slice(0, 6).map((v) => (
            <AppointmentCard key={v.id} item={v} />
          ))}
        </View>
      )}

      <SectionHeader title={`Осмотры MyDoc status=1 (${exams.length})`} />
      {examsQuery.isLoading ? (
        <LoadingSkeleton count={1} height={84} />
      ) : exams.length === 0 ? (
        <EmptyState
          title="Осмотры недоступны"
          description={
            examsQuery.data?.api_available === false
              ? 'Эндпоинт /patient-seeing не возвращает данные на текущем тестовом токене.'
              : 'Завершённые осмотры (status=1) для данного пациента отсутствуют.'
          }
        />
      ) : (
        <View style={{ gap: spacing.sm }}>
          {exams.map((exam) => (
            <Card key={exam.id} style={{ gap: 6 }}>
              <View style={styles.rowBetween}>
                <Text style={styles.cardTitle}>Осмотр #{exam.id}</Text>
                <Badge label="MyDoc · status=1" tone="success" />
              </View>
              <Text style={styles.meta}>{exam.create_date || 'Дата не указана'}</Text>
              {exam.details.map((d) => (
                <View key={d.detail_id} style={styles.detailBox}>
                  <Text style={styles.detailTitle}>{d.group_name}</Text>
                  <Text style={styles.detailText}>{d.data || '—'}</Text>
                </View>
              ))}
            </Card>
          ))}
        </View>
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
  patientHero: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  name: {
    ...typography.h2,
    color: colors.textPrimary,
  },
  meta: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  svCard: {
    gap: 6,
    borderColor: colors.primaryLight,
    backgroundColor: colors.primarySoft,
  },
  rowBetween: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.xs,
  },
  rowIcon: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    flex: 1,
  },
  cardTitle: {
    ...typography.h3,
    color: colors.textPrimary,
    flexShrink: 1,
  },
  detailBox: {
    backgroundColor: colors.background,
    padding: spacing.sm,
    borderRadius: radii.sm,
  },
  detailTitle: {
    ...typography.captionMedium,
    color: colors.primaryDark,
  },
  detailText: {
    ...typography.caption,
    color: colors.textPrimary,
    marginTop: 2,
  },
});
