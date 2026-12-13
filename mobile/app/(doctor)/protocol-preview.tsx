import React, { useState } from 'react';
import { Alert, Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import * as Print from 'expo-print';
import * as Sharing from 'expo-sharing';
import Svg, { Circle, Path, Text as SvgText } from 'react-native-svg';
import { ArrowLeft, FileDown, Share2 } from 'lucide-react-native';
import { Badge, LocalDisclaimerBanner } from '../../src/components/ui/Badge';
import { Button } from '../../src/components/ui/Button';
import { Card } from '../../src/components/ui/Card';
import { ErrorState, LoadingSkeleton, ScreenContainer } from '../../src/components/ui/Feedback';
import { api } from '../../src/services/api';
import { useBranchStore } from '../../src/store/useBranchStore';
import { colors, radii, spacing, typography } from '../../src/theme/tokens';
import type { ProtocolRecord } from '../../src/types/api';

function escapeHtml(text: string): string {
  return (text || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function buildProtocolPdfHtml(proto: ProtocolRecord, branchName: string): string {
  const row = (label: string, val: string) => `
    <div class="section">
      <div class="sec-title">${escapeHtml(label)}</div>
      <div class="sec-body">${escapeHtml(val?.trim() ? val : 'Не указано').replace(/\n/g, '<br/>')}</div>
    </div>
  `;

  return `<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif; color: #1f2430; padding: 28px; font-size: 13px; line-height: 1.5; }
    .demo-banner { background: #fff5e6; border: 1px solid #d97706; color: #92400e; padding: 10px 14px; border-radius: 8px; font-size: 11px; margin-bottom: 18px; }
    .header { display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 2px solid #b0174f; padding-bottom: 12px; margin-bottom: 16px; }
    .clinic-name { font-size: 18px; font-weight: 700; color: #b0174f; }
    .clinic-sub { font-size: 11px; color: #5b6475; margin-top: 2px; }
    .doc-id { font-size: 11px; color: #5b6475; text-align: right; }
    .doc-title { font-size: 16px; font-weight: 700; margin: 12px 0; text-transform: uppercase; letter-spacing: 0.4px; }
    .meta-grid { width: 100%; border-collapse: collapse; margin-bottom: 16px; }
    .meta-grid td { padding: 6px 8px; border: 1px solid #e5d8de; font-size: 12px; }
    .meta-label { background: #fff7f9; font-weight: 600; width: 28%; color: #7a1037; }
    .section { margin-bottom: 12px; }
    .sec-title { font-size: 11px; font-weight: 700; text-transform: uppercase; color: #7a1037; margin-bottom: 3px; }
    .sec-body { background: #fafafa; border: 1px solid #ece7ea; border-radius: 6px; padding: 8px 10px; }
    .sign-area { margin-top: 24px; padding-top: 14px; border-top: 1px dashed #c8b8bf; display: flex; justify-content: space-between; align-items: center; }
    .stamp { border: 2px solid #b0174f; border-radius: 50%; width: 116px; height: 116px; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; color: #b0174f; font-size: 9px; font-weight: 700; padding: 8px; box-sizing: border-box; opacity: 0.85; }
    .footer-note { margin-top: 16px; font-size: 10px; color: #6b7280; border-top: 1px solid #e5e7eb; padding-top: 8px; }
  </style>
</head>
<body>
  <div class="demo-banner">
    <strong>ДЕМО-МАКЕТ:</strong> ${escapeHtml(proto.disclaimer)}. Документ сформирован локально для демонстрации, не имеет юридически значимой ЭЦП и не синхронизирован с MyDoc МИС.
  </div>
  <div class="header">
    <div>
      <div class="clinic-name">MyDoc — Connected Care</div>
      <div class="clinic-sub">Филиал: ${escapeHtml(branchName)}</div>
    </div>
    <div class="doc-id">
      Протокол № ${escapeHtml(proto.id)}<br/>
      Статус: ${escapeHtml(proto.status)}
    </div>
  </div>
  <div class="doc-title">${escapeHtml(proto.template_type)}</div>
  <table class="meta-grid">
    <tr><td class="meta-label">Пациент</td><td>${escapeHtml(proto.patient_name)}</td></tr>
    <tr><td class="meta-label">Врач</td><td>${escapeHtml(proto.doctor_name)}</td></tr>
    <tr><td class="meta-label">Дата приёма</td><td>${escapeHtml(proto.visit_date)}</td></tr>
    <tr><td class="meta-label">Филиал</td><td>${escapeHtml(branchName)} (ID #${proto.branch_id})</td></tr>
  </table>
  ${row('Жалобы', proto.fields.complaints)}
  ${row('Анамнез', proto.fields.anamnesis)}
  ${row('Объективные данные', proto.fields.objective_exam)}
  ${row('Результаты обследований', proto.fields.results)}
  ${row('Предварительное заключение', proto.fields.conclusion)}
  ${row('Рекомендации', proto.fields.recommendations)}
  ${row('Назначенные действия / Follow-up', proto.fields.follow_up)}
  <div class="sign-area">
    <div>
      <div style="font-size: 11px; color: #5b6475;">Демонстрационная подпись врача (макет):</div>
      <svg width="160" height="48" viewBox="0 0 160 48">
        <path d="M10 34 C 26 8, 42 42, 58 20 C 70 6, 86 38, 106 24 C 122 14, 134 30, 150 22" stroke="#1e3a8a" stroke-width="2.2" fill="none" stroke-linecap="round" />
      </svg>
      <div style="font-size: 11px; font-weight: 600;">${escapeHtml(proto.doctor_name)}</div>
    </div>
    <div class="stamp">
      <div>ДЕМО-МАКЕТ</div>
      <div style="font-size: 11px; margin: 3px 0;">MYDOC</div>
      <div>${escapeHtml(branchName)}</div>
      <div style="font-size: 8px; margin-top: 2px;">БЕЗ ЭЦП</div>
    </div>
  </div>
  <div class="footer-note">
    Сформировано в локальном демонстрационном модуле MyDoc — Connected Care · synced_to_mydoc=false · Не является юридически подписанным медицинским документом.
  </div>
</body>
</html>`;
}

export default function DoctorProtocolPreviewScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id?: string }>();
  const id = params.id ?? '';
  const selectedBranch = useBranchStore((s) => s.selectedBranch);

  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  const query = useQuery({
    queryKey: ['protocol', id],
    queryFn: () => api.getProtocol(id),
    enabled: Boolean(id),
  });

  const proto = query.data;
  const branchLabel = selectedBranch?.name || (proto ? `Филиал #${proto.branch_id}` : 'MyDoc');

  const handleExportPdf = async () => {
    if (!proto || exporting) return;
    setExporting(true);
    setExportError(null);
    try {
      const html = buildProtocolPdfHtml(proto, branchLabel);
      if (Platform.OS === 'web') {
        await Print.printAsync({ html });
        return;
      }
      const { uri } = await Print.printToFileAsync({ html });
      const canShare = await Sharing.isAvailableAsync();
      if (canShare) {
        await Sharing.shareAsync(uri, {
          mimeType: 'application/pdf',
          UTI: 'com.adobe.pdf',
          dialogTitle: `Протокол ${proto.id} (ДЕМО-МАКЕТ)`,
        });
      } else {
        Alert.alert('PDF сформирован', `Файл сохранён: ${uri}`);
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Не удалось сформировать PDF-документ.';
      setExportError(msg);
    } finally {
      setExporting(false);
    }
  };

  return (
    <ScreenContainer edges={['top', 'bottom']}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={styles.backBtn} hitSlop={8}>
          <ArrowLeft size={20} color={colors.textPrimary} />
          <Text style={styles.backText}>Редактор</Text>
        </Pressable>
        <Badge label="Бланк · ДЕМО-МАКЕТ" tone="warning" />
      </View>

      <LocalDisclaimerBanner text={proto?.disclaimer} />

      {query.isLoading ? (
        <LoadingSkeleton count={3} height={90} />
      ) : query.isError ? (
        <ErrorState message={(query.error as Error).message} onRetry={() => query.refetch()} />
      ) : !proto ? (
        <ErrorState title="Протокол не найден" message="Не удалось загрузить документ." />
      ) : (
        <>
          <Card style={styles.blankCard}>
            {/* Clinic letterhead */}
            <View style={styles.letterhead}>
              <View style={{ flex: 1 }}>
                <Text style={styles.clinicBrand}>MyDoc — Connected Care</Text>
                <Text style={styles.clinicBranch}>Филиал: {branchLabel}</Text>
              </View>
              <View style={styles.demoWatermarkTag}>
                <Text style={styles.demoWatermarkText}>ДЕМО-МАКЕТ</Text>
              </View>
            </View>

            <View style={styles.redRule} />

            <Text style={styles.docHeading}>{proto.template_type}</Text>
            <Text style={styles.docId}>Протокол № {proto.id}</Text>

            <View style={styles.metaBox}>
              <MetaRow label="Пациент" value={proto.patient_name} />
              <MetaRow label="Врач" value={proto.doctor_name} />
              <MetaRow label="Дата приёма" value={proto.visit_date} />
              <MetaRow label="Статус" value={proto.status} />
            </View>

            <View style={styles.divider} />

            <DocSection title="Жалобы" value={proto.fields.complaints} />
            <DocSection title="Анамнез" value={proto.fields.anamnesis} />
            <DocSection title="Объективные данные" value={proto.fields.objective_exam} />
            <DocSection title="Результаты обследований" value={proto.fields.results} />
            <DocSection title="Предварительное заключение" value={proto.fields.conclusion} />
            <DocSection title="Рекомендации" value={proto.fields.recommendations} />
            <DocSection title="Назначенные действия / Follow-up" value={proto.fields.follow_up} />

            <View style={styles.divider} />

            {/* Demo Signature & Stamp area */}
            <View style={styles.signRow}>
              <View style={styles.signCol}>
                <Text style={styles.signLabel}>Демо-подпись врача (макет)</Text>
                <Svg width={140} height={44} viewBox="0 0 160 48">
                  <Path
                    d="M10 34 C 26 8, 42 42, 58 20 C 70 6, 86 38, 106 24 C 122 14, 134 30, 150 22"
                    stroke="#1E3A8A"
                    strokeWidth={2.2}
                    fill="none"
                    strokeLinecap="round"
                  />
                </Svg>
                <Text style={styles.signDoctor}>{proto.doctor_name}</Text>
              </View>

              <View style={styles.stampCol}>
                <Svg width={92} height={92} viewBox="0 0 100 100">
                  <Circle
                    cx="50"
                    cy="50"
                    r="44"
                    stroke={colors.primary}
                    strokeWidth="2.5"
                    strokeDasharray="4 2"
                    fill="rgba(176, 23, 79, 0.05)"
                  />
                  <Circle cx="50" cy="50" r="36" stroke={colors.primary} strokeWidth="1" fill="none" />
                  <SvgText
                    x="50"
                    y="38"
                    fontSize="8"
                    fontWeight="bold"
                    fill={colors.primary}
                    textAnchor="middle"
                  >
                    ДЕМО-МАКЕТ
                  </SvgText>
                  <SvgText
                    x="50"
                    y="54"
                    fontSize="12"
                    fontWeight="bold"
                    fill={colors.primaryDark}
                    textAnchor="middle"
                  >
                    MYDOC
                  </SvgText>
                  <SvgText
                    x="50"
                    y="68"
                    fontSize="7.5"
                    fill={colors.primary}
                    textAnchor="middle"
                  >
                    БЕЗ ЭЦП
                  </SvgText>
                </Svg>
              </View>
            </View>

            <View style={styles.legalNoticeBox}>
              <Text style={styles.legalNoticeText}>
                Внимание: подпись и печать являются демонстрационным макетом. Документ не подписан юридически значимой ЭЦП и не отправлен в MyDoc МИС (synced_to_mydoc = false).
              </Text>
            </View>
          </Card>

          {exportError ? <Text style={styles.errorText}>{exportError}</Text> : null}

          <View style={{ gap: spacing.sm }}>
            <Button
              title="Экспорт в PDF и поделиться"
              onPress={() => void handleExportPdf()}
              loading={exporting}
              disabled={exporting}
              leftIcon={<FileDown size={18} color={colors.textOnPrimary} />}
            />
            <Button
              title="Отправить PDF через системное меню"
              variant="outline"
              onPress={() => void handleExportPdf()}
              disabled={exporting}
              leftIcon={<Share2 size={18} color={colors.primary} />}
            />
          </View>
        </>
      )}
    </ScreenContainer>
  );
}

function MetaRow({ label, value }: { label: string; value: string }) {
  return (
    <View style={styles.metaRow}>
      <Text style={styles.metaLabel}>{label}:</Text>
      <Text style={styles.metaVal} numberOfLines={2}>
        {value}
      </Text>
    </View>
  );
}

function DocSection({ title, value }: { title: string; value: string }) {
  return (
    <View style={styles.sectionBox}>
      <Text style={styles.secTitle}>{title}</Text>
      <Text style={styles.secBody}>{value?.trim() ? value : 'Не указано'}</Text>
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
  blankCard: {
    padding: spacing.lg,
    gap: spacing.sm,
    backgroundColor: '#FFFFFF',
    borderColor: colors.borderStrong,
  },
  letterhead: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    gap: spacing.sm,
  },
  clinicBrand: {
    ...typography.h3,
    color: colors.primary,
  },
  clinicBranch: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  demoWatermarkTag: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: radii.sm,
    backgroundColor: colors.warningBg,
    borderWidth: 1,
    borderColor: colors.warning,
  },
  demoWatermarkText: {
    ...typography.micro,
    color: colors.warning,
    fontWeight: '700',
  },
  redRule: {
    height: 2,
    backgroundColor: colors.primary,
    marginVertical: 2,
  },
  docHeading: {
    ...typography.h2,
    color: colors.textPrimary,
  },
  docId: {
    ...typography.micro,
    color: colors.textSecondary,
  },
  metaBox: {
    backgroundColor: colors.primarySoft,
    padding: spacing.sm,
    borderRadius: radii.md,
    gap: 4,
  },
  metaRow: {
    flexDirection: 'row',
    gap: spacing.xs,
  },
  metaLabel: {
    ...typography.captionMedium,
    color: colors.primaryDark,
    width: 96,
  },
  metaVal: {
    ...typography.caption,
    color: colors.textPrimary,
    flex: 1,
  },
  divider: {
    height: 1,
    backgroundColor: colors.border,
    marginVertical: spacing.xs,
  },
  sectionBox: {
    gap: 2,
    paddingVertical: 2,
  },
  secTitle: {
    ...typography.captionMedium,
    color: colors.primaryDark,
    textTransform: 'uppercase',
  },
  secBody: {
    ...typography.body,
    color: colors.textPrimary,
  },
  signRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.md,
    paddingVertical: spacing.xs,
  },
  signCol: {
    flex: 1,
    gap: 2,
  },
  signLabel: {
    ...typography.micro,
    color: colors.textSecondary,
  },
  signDoctor: {
    ...typography.captionMedium,
    color: colors.textPrimary,
  },
  stampCol: {
    alignItems: 'center',
    justifyContent: 'center',
  },
  legalNoticeBox: {
    backgroundColor: colors.warningBg,
    padding: spacing.sm,
    borderRadius: radii.sm,
    borderWidth: 1,
    borderColor: colors.warning,
  },
  legalNoticeText: {
    ...typography.micro,
    color: colors.warning,
    lineHeight: 16,
  },
  errorText: {
    ...typography.caption,
    color: colors.danger,
  },
});
