import React, { useState } from 'react';
import { Modal, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useQuery } from '@tanstack/react-query';
import * as Print from 'expo-print';
import * as Sharing from 'expo-sharing';
import { Download, FileText, ImageIcon, X } from 'lucide-react-native';
import { AuthImage } from '../ui/AuthImage';
import { Badge, LocalDisclaimerBanner } from '../ui/Badge';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';
import { EmptyState, ErrorState, LoadingSkeleton } from '../ui/Feedback';
import { api } from '../../services/api';
import { colors, radii, spacing, typography } from '../../theme/tokens';
import type { LocalRecord, ProtocolRecord } from '../../types/api';
import { formatDateRu } from '../../utils/formatters';

export type RecordsTab = 'labs' | 'documents' | 'media';

const TABS: Array<{ key: RecordsTab; label: string; slug: 'lab-results' | 'documents' | 'media' }> = [
  { key: 'labs', label: 'Анализы', slug: 'lab-results' },
  { key: 'documents', label: 'Документы', slug: 'documents' },
  { key: 'media', label: 'Фото и УЗИ', slug: 'media' },
];

const LAB_STATUS: Record<string, { label: string; tone: 'success' | 'warning' | 'info' }> = {
  ready: { label: 'Готов', tone: 'success' },
  in_progress: { label: 'В работе', tone: 'warning' },
};

function escapeHtml(value: string): string {
  return value.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

const PROTOCOL_FIELD_LABELS: Array<[keyof ProtocolRecord['fields'], string]> = [
  ['complaints', 'Жалобы'],
  ['anamnesis', 'Анамнез'],
  ['objective_exam', 'Объективный осмотр'],
  ['results', 'Результаты'],
  ['conclusion', 'Заключение'],
  ['recommendations', 'Рекомендации'],
  ['follow_up', 'Повторный визит'],
];

function protocolToText(p: ProtocolRecord): string {
  return PROTOCOL_FIELD_LABELS.filter(([k]) => p.fields[k]?.trim())
    .map(([k, label]) => `${label}:\n${p.fields[k]}`)
    .join('\n\n');
}

async function sharePdf(title: string, body: string, footer: string): Promise<string | null> {
  const html = `<html><head><meta charset="utf-8"/></head><body style="font-family:-apple-system,Roboto,sans-serif;padding:24px;color:#2B1B24">
    <h2 style="margin:0 0 8px">${escapeHtml(title)}</h2>
    <p style="white-space:pre-wrap;line-height:1.5">${escapeHtml(body)}</p>
    <hr/><p style="font-size:11px;color:#8D7A84">${escapeHtml(footer)}</p></body></html>`;
  try {
    const { uri } = await Print.printToFileAsync({ html });
    if (await Sharing.isAvailableAsync()) {
      await Sharing.shareAsync(uri, { mimeType: 'application/pdf', dialogTitle: title, UTI: 'com.adobe.pdf' });
      return null;
    }
  } catch {
    // Expo Go (Android) does not allow sharing files written by expo-print outside its scoped
    // cache: fall back to the system print dialog, which offers "Save as PDF".
  }
  try {
    await Print.printAsync({ html });
    return null;
  } catch (err) {
    return err instanceof Error ? err.message : 'Не удалось сформировать PDF.';
  }
}

function DocumentModal({ doc, onClose }: { doc: LocalRecord | null; onClose: () => void }) {
  const [shareMsg, setShareMsg] = useState<string | null>(null);
  const protocolQuery = useQuery({
    queryKey: ['protocol', doc?.protocol_id],
    queryFn: () => api.getProtocol(doc!.protocol_id!),
    enabled: Boolean(doc?.protocol_id),
  });
  if (!doc) return null;
  const isProtocol = Boolean(doc.protocol_id);
  const body = isProtocol
    ? protocolQuery.data
      ? protocolToText(protocolQuery.data)
      : ''
    : doc.payload.body ?? '';
  const footer = isProtocol
    ? `${doc.payload.disclaimer ?? 'Локальный протокол — не отправлен в MyDoc'}. Врач: ${doc.payload.doctor_name ?? '—'}. Без юридически значимой ЭЦП.`
    : 'DEMO — синтетический документ, сформирован локально. Не является документом MyDoc.';

  return (
    <Modal visible animationType="slide" onRequestClose={onClose} presentationStyle="pageSheet">
      <View style={styles.modalRoot}>
        <View style={styles.modalHeader}>
          <Text style={styles.modalTitle} numberOfLines={2}>
            {doc.title}
          </Text>
          <Pressable onPress={onClose} style={styles.closeBtn} accessibilityLabel="Закрыть">
            <X size={20} color={colors.textPrimary} />
          </Pressable>
        </View>
        <ScrollView contentContainerStyle={{ gap: spacing.md, padding: spacing.md }}>
          <View style={styles.rowWrap}>
            <Badge label={doc.category} tone="neutral" />
            <Badge label={doc.demo ? 'DEMO' : 'Локально'} tone="warning" />
            <Text style={styles.meta}>{formatDateRu(doc.record_date)}</Text>
          </View>
          {isProtocol && protocolQuery.isLoading ? <LoadingSkeleton count={2} height={60} /> : null}
          {isProtocol && protocolQuery.isError ? (
            <ErrorState message={(protocolQuery.error as Error).message} onRetry={() => protocolQuery.refetch()} />
          ) : null}
          <Card>
            <Text style={styles.docBody}>{body || 'Документ пуст.'}</Text>
          </Card>
          <LocalDisclaimerBanner text={footer} />
          <Button
            title="Скачать / сохранить PDF"
            variant="primary"
            disabled={!body}
            onPress={async () => setShareMsg(await sharePdf(doc.title, body, footer))}
            leftIcon={<Download size={16} color={colors.textOnPrimary} />}
          />
          {shareMsg ? <Text style={styles.meta}>{shareMsg}</Text> : null}
        </ScrollView>
      </View>
    </Modal>
  );
}

function LabCard({ item }: { item: LocalRecord }) {
  const st = LAB_STATUS[item.status] ?? { label: item.status, tone: 'info' as const };
  const analytes = item.payload.analytes ?? [];
  return (
    <Card style={{ gap: spacing.xs }}>
      <View style={styles.rowBetween}>
        <Text style={styles.title}>{item.title}</Text>
        <Badge label={st.label} tone={st.tone} />
      </View>
      <Text style={styles.meta}>
        {item.category} · {formatDateRu(item.record_date)}
        {item.demo ? ' · DEMO' : ''}
      </Text>
      {analytes.length === 0 ? (
        <Text style={styles.meta}>Результат ещё не готов.</Text>
      ) : (
        analytes.map((a) => (
          <View key={a.name} style={styles.analyteRow}>
            <Text style={styles.analyteName}>{a.name}</Text>
            <Text style={[styles.analyteValue, a.flag !== 'normal' && { color: colors.danger }]}>
              {a.value} {a.unit}
              {a.flag === 'high' ? ' ↑' : a.flag === 'low' ? ' ↓' : ''}
            </Text>
            <Text style={styles.analyteRef}>норма {a.ref}</Text>
          </View>
        ))
      )}
    </Card>
  );
}

export function LocalRecordsView({
  branchId,
  patientId,
  initialTab = 'labs',
}: {
  branchId: number | null | undefined;
  patientId?: number | null;
  initialTab?: RecordsTab;
}) {
  const [tab, setTab] = useState<RecordsTab>(initialTab);
  const [openDoc, setOpenDoc] = useState<LocalRecord | null>(null);
  const [openImage, setOpenImage] = useState<LocalRecord | null>(null);
  const slug = TABS.find((t) => t.key === tab)!.slug;

  const query = useQuery({
    queryKey: ['local-records', slug, branchId, patientId ?? 'self'],
    queryFn: () => api.getLocalRecords(slug, branchId!, patientId),
    enabled: Boolean(branchId),
  });
  const items = query.data?.data ?? [];

  return (
    <View style={{ gap: spacing.md }}>
      <View style={styles.segment} accessibilityRole="tablist">
        {TABS.map((t) => (
          <Pressable
            key={t.key}
            onPress={() => setTab(t.key)}
            style={[styles.segmentItem, tab === t.key && styles.segmentActive]}
            accessibilityRole="tab"
            accessibilityState={{ selected: tab === t.key }}
          >
            <Text style={[styles.segmentText, tab === t.key && styles.segmentTextActive]}>{t.label}</Text>
          </Pressable>
        ))}
      </View>

      <LocalDisclaimerBanner
        text={
          tab === 'documents'
            ? 'Документы: локальные протоколы врача и DEMO-документы. Методов документов нет в MyDoc API v1.1.'
            : 'DEMO — синтетические данные. Метода в MyDoc API v1.1 нет; раздел реализован локально.'
        }
      />

      {!branchId ? (
        <EmptyState title="Выберите филиал" description="Данные разделов показываются отдельно для каждого филиала." />
      ) : query.isLoading ? (
        <LoadingSkeleton count={3} height={90} />
      ) : query.isError ? (
        <ErrorState message={(query.error as Error).message} onRetry={() => query.refetch()} />
      ) : items.length === 0 ? (
        <EmptyState
          title={tab === 'labs' ? 'Анализов пока нет' : tab === 'documents' ? 'Документов пока нет' : 'Материалов пока нет'}
          description="Когда врач добавит материалы в этом филиале, они появятся здесь."
        />
      ) : tab === 'labs' ? (
        <View style={{ gap: spacing.sm }}>
          {items.map((i) => (
            <LabCard key={i.id} item={i} />
          ))}
        </View>
      ) : tab === 'documents' ? (
        <View style={{ gap: spacing.sm }}>
          {items.map((d) => (
            <Card key={d.id} onPress={() => setOpenDoc(d)} style={styles.docRow}>
              <View style={styles.docIcon}>
                {d.protocol_id ? (
                  <FileText size={20} color={colors.mint} />
                ) : (
                  <FileText size={20} color={colors.primary} />
                )}
              </View>
              <View style={{ flex: 1, gap: 2 }}>
                <Text style={styles.title} numberOfLines={2}>
                  {d.title}
                </Text>
                <Text style={styles.meta}>
                  {d.category} · {formatDateRu(d.record_date)} · {d.demo ? 'DEMO' : 'Не отправлен в MyDoc'}
                </Text>
              </View>
            </Card>
          ))}
        </View>
      ) : (
        <View style={styles.grid}>
          {items.map((m) => (
            <Pressable
              key={m.id}
              style={styles.mediaTile}
              onPress={() => setOpenImage(m)}
              accessibilityLabel={`Открыть ${m.title}`}
            >
              {m.payload.media_type === 'image' && m.payload.file_url ? (
                <AuthImage fileUrl={m.payload.file_url} style={styles.mediaImg} />
              ) : (
                <View style={[styles.mediaImg, styles.mediaPlaceholder]}>
                  <ImageIcon size={28} color={colors.textMuted} />
                </View>
              )}
              <Text style={styles.mediaTitle} numberOfLines={2}>
                {m.title}
              </Text>
              <Text style={styles.meta}>
                {formatDateRu(m.record_date)} · {m.demo ? 'DEMO' : 'Локально'}
              </Text>
            </Pressable>
          ))}
        </View>
      )}

      <DocumentModal doc={openDoc} onClose={() => setOpenDoc(null)} />

      <Modal visible={Boolean(openImage)} transparent animationType="fade" onRequestClose={() => setOpenImage(null)}>
        <Pressable style={styles.lightbox} onPress={() => setOpenImage(null)} accessibilityLabel="Закрыть просмотр">
          {openImage?.payload.file_url ? (
            <AuthImage fileUrl={openImage.payload.file_url} style={styles.lightboxImg} resizeMode="contain" />
          ) : null}
          <Text style={styles.lightboxText}>
            {openImage?.title} · DEMO (синтетическое изображение)
          </Text>
        </Pressable>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  segment: {
    flexDirection: 'row',
    backgroundColor: colors.surfaceMuted,
    borderRadius: radii.full,
    padding: 4,
  },
  segmentItem: { flex: 1, alignItems: 'center', paddingVertical: 10, borderRadius: radii.full, minHeight: 40 },
  segmentActive: { backgroundColor: colors.surface },
  segmentText: { ...typography.captionMedium, color: colors.textSecondary },
  segmentTextActive: { color: colors.primary },
  rowBetween: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: spacing.xs },
  rowWrap: { flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap', gap: spacing.xs },
  title: { ...typography.bodyMedium, color: colors.textPrimary, flex: 1 },
  meta: { ...typography.caption, color: colors.textSecondary },
  analyteRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
    paddingVertical: 6,
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  analyteName: { ...typography.caption, color: colors.textPrimary, flex: 1.3 },
  analyteValue: { ...typography.captionMedium, color: colors.textPrimary, flex: 1, textAlign: 'right' },
  analyteRef: { ...typography.micro, color: colors.textMuted, flex: 1, textAlign: 'right' },
  docRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  docIcon: {
    width: 40,
    height: 40,
    borderRadius: 12,
    backgroundColor: colors.surfaceMuted,
    alignItems: 'center',
    justifyContent: 'center',
  },
  docBody: { ...typography.body, color: colors.textPrimary, lineHeight: 22 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  mediaTile: {
    width: '48%',
    backgroundColor: colors.surface,
    borderRadius: radii.md,
    padding: spacing.xs,
    gap: 4,
    borderWidth: 1,
    borderColor: colors.border,
  },
  mediaImg: { width: '100%', aspectRatio: 4 / 3, borderRadius: radii.sm, backgroundColor: '#000' },
  mediaPlaceholder: { alignItems: 'center', justifyContent: 'center', backgroundColor: colors.surfaceMuted },
  mediaTitle: { ...typography.captionMedium, color: colors.textPrimary },
  modalRoot: { flex: 1, backgroundColor: colors.background, paddingTop: spacing.lg },
  modalHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    paddingHorizontal: spacing.md,
    paddingBottom: spacing.sm,
  },
  modalTitle: { ...typography.h2, color: colors.textPrimary, flex: 1 },
  closeBtn: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
  },
  lightbox: { flex: 1, backgroundColor: 'rgba(0,0,0,0.92)', alignItems: 'center', justifyContent: 'center', padding: spacing.md },
  lightboxImg: { width: '100%', height: '70%' },
  lightboxText: { ...typography.caption, color: '#fff', marginTop: spacing.md, textAlign: 'center' },
});
