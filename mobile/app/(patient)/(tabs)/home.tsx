import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import {
  Bell,
  CalendarPlus,
  CreditCard,
  FileText,
  FlaskConical,
  PlaySquare,
  Sparkles,
} from 'lucide-react-native';
import { BranchSelector } from '../../../src/components/domain/BranchSelector';
import { Badge, StatusPill } from '../../../src/components/ui/Badge';
import { Button } from '../../../src/components/ui/Button';
import { Card } from '../../../src/components/ui/Card';
import {
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  ScreenContainer,
  SectionHeader,
} from '../../../src/components/ui/Feedback';
import { api } from '../../../src/services/api';
import { useBranchStore } from '../../../src/store/useBranchStore';
import { useSessionStore } from '../../../src/store/useSessionStore';
import { colors, radii, shadows, spacing, typography } from '../../../src/theme/tokens';
import {
  formatKzt,
  formatShortDateParts,
  getNowAlmatyMinute,
  statusColorKey,
} from '../../../src/utils/formatters';

function getGreeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return 'Доброе утро,';
  if (hour < 18) return 'Добрый день,';
  return 'Добрый вечер,';
}

export default function PatientHomeScreen() {
  const router = useRouter();
  const session = useSessionStore((s) => s.session);
  const selectedBranch = useBranchStore((s) => s.selectedBranch);

  const journalQuery = useQuery({
    queryKey: ['journal', 'patient-home', selectedBranch?.id, session?.patient_id],
    queryFn: () =>
      api.getJournal({
        branch_id: selectedBranch?.id,
        patient_id: session?.patient_id ?? undefined,
        rec_status: 1,
      }),
    enabled: Boolean(selectedBranch?.id),
  });

  const smartVisitsQuery = useQuery({
    queryKey: ['smart-visits', 'patient', selectedBranch?.id],
    queryFn: () => api.listSmartVisits({ branch_id: selectedBranch?.id }),
    enabled: Boolean(selectedBranch?.id),
  });

  const notificationsQuery = useQuery({
    queryKey: ['notifications'],
    queryFn: api.getNotifications,
    enabled: Boolean(session?.patient_id),
    staleTime: 30_000,
  });
  const unreadCount = notificationsQuery.data?.unread ?? 0;

  // Nearest = earliest appointment that has not started yet (journal is ordered by last update, not by date).
  const nowMinute = getNowAlmatyMinute();
  const nearest =
    (journalQuery.data ?? [])
      .filter((a) => Boolean(a.day) && `${a.day} ${a.time_from ?? '23:59'}` >= nowMinute)
      .sort((a, b) => `${a.day} ${a.time_from ?? ''}`.localeCompare(`${b.day} ${b.time_from ?? ''}`))[0] ?? null;
  const latestSmartVisit = (smartVisitsQuery.data ?? [])[0] ?? null;

  const firstName = (session?.display_name || 'Пациент').split(' ')[0];
  const nearestParts = nearest?.day ? formatShortDateParts(nearest.day) : null;
  const nearestService =
    nearest?.details?.[0]?.service_name ||
    (nearest?.details?.[0] ? `Услуга #${nearest.details[0].service_id}` : 'Консультация');
  const nearestCost = (nearest?.details ?? []).reduce((sum, d) => sum + Number(d.cost || 0), 0);

  return (
    <ScreenContainer>
      {/* Decorative warm clinic pastel circles */}
      <View pointerEvents="none" style={styles.decorBlush} />
      <View pointerEvents="none" style={styles.decorLavender} />

      <View style={styles.topBar}>
        <BranchSelector />
        <Pressable
          onPress={() => router.push('/(patient)/notifications')}
          style={styles.bellBtn}
          accessibilityLabel={unreadCount ? `Уведомления, непрочитанных: ${unreadCount}` : 'Уведомления'}
        >
          <Bell size={20} color={colors.textPrimary} />
          {unreadCount > 0 ? <View style={styles.bellDot} /> : null}
        </Pressable>
      </View>

      <View style={styles.greetingBlock}>
        <Text style={styles.greeting}>{getGreeting()}</Text>
        <View style={styles.nameRow}>
          <Text style={styles.userName} numberOfLines={1}>
            {firstName}
          </Text>
          {session?.demo_mode ? <Badge label="Demo" tone="warning" /> : null}
        </View>
      </View>

      {/* Crimson Hero Card (PDF Page 1) */}
      <View style={styles.heroCard}>
        <View pointerEvents="none" style={styles.heroRing} />
        <Text style={styles.heroKicker}>ОНЛАЙН-ЗАПИСЬ 24/7</Text>
        <Text style={styles.heroTitle}>Запишитесь к врачу за{'\n'}одну минуту</Text>
        <Pressable
          onPress={() => router.push('/(patient)/(tabs)/booking')}
          style={({ pressed }) => [styles.heroCta, pressed && { opacity: 0.9 }]}
        >
          <CalendarPlus size={18} color={colors.primary} />
          <Text style={styles.heroCtaText}>Записаться на приём</Text>
        </Pressable>
      </View>

      <SectionHeader
        title="Ближайший приём"
        actionLabel="Все записи"
        onAction={() => router.push('/(patient)/(tabs)/history')}
      />

      {journalQuery.isLoading ? (
        <LoadingSkeleton count={1} height={156} />
      ) : journalQuery.isError ? (
        <ErrorState
          message={(journalQuery.error as Error).message}
          onRetry={() => journalQuery.refetch()}
        />
      ) : nearest ? (
        <Card
          style={styles.nearestCard}
          onPress={() =>
            router.push({
              pathname: '/(patient)/appointment-detail',
              params: { id: String(nearest.id), branchId: String(nearest.branch_id) },
            })
          }
        >
          <View style={styles.nearestTop}>
            <View style={styles.dateBadge}>
              <Text style={styles.dateBadgeDay}>{nearestParts?.day || '--'}</Text>
              <Text style={styles.dateBadgeMeta}>
                {nearestParts ? `${nearestParts.month}, ${nearestParts.weekday}` : ''}
              </Text>
            </View>
            <View style={{ flex: 1, gap: 4 }}>
              <Text style={styles.nearestTitle} numberOfLines={2}>
                {nearestService}
              </Text>
              <Text style={styles.nearestSub} numberOfLines={1}>
                {nearest.time_from || '--:--'} · {nearest.doctor_name || `Врач #${nearest.master_id}`}
              </Text>
            </View>
          </View>

          <View style={styles.nearestMid}>
            <StatusPill label={nearest.status_label} tone={statusColorKey(nearest.status)} />
            {nearestCost > 0 ? <Text style={styles.nearestPrice}>{formatKzt(nearestCost)}</Text> : null}
          </View>

          <View style={styles.nearestActions}>
            <Button
              title="Подготовиться"
              variant="lavender"
              onPress={() =>
                router.push({
                  pathname: '/(patient)/smart-visit-form',
                  params: {
                    appointmentId: String(nearest.id),
                    doctorId: String(nearest.master_id),
                    doctorName: nearest.doctor_name ?? '',
                    visitDate: nearest.day ?? '',
                  },
                })
              }
              style={styles.nearestBtn}
            />
            <Button
              title="Подробнее"
              variant="outline"
              onPress={() =>
                router.push({
                  pathname: '/(patient)/appointment-detail',
                  params: { id: String(nearest.id), branchId: String(nearest.branch_id) },
                })
              }
              style={styles.nearestBtn}
            />
          </View>
        </Card>
      ) : (
        <EmptyState
          title="Нет предстоящих записей"
          description="Выберите услугу, врача и свободное время в выбранном филиале MyDoc."
          actionLabel="Записаться"
          onAction={() => router.push('/(patient)/(tabs)/booking')}
        />
      )}

      {/* 4 Quick Action Tiles (PDF Page 1 exact palette) */}
      <View style={styles.quickRow}>
        <QuickTile
          label="Документы"
          bg={colors.primaryLight}
          icon={<FileText size={22} color={colors.primary} />}
          onPress={() => router.push({ pathname: '/(patient)/records', params: { tab: 'documents' } })}
        />
        <QuickTile
          label="Анализы"
          bg={colors.mintLight}
          icon={<FlaskConical size={22} color={colors.mint} />}
          onPress={() => router.push({ pathname: '/(patient)/records', params: { tab: 'labs' } })}
        />
        <QuickTile
          label="Фото, УЗИ"
          bg={colors.lavenderLight}
          icon={<PlaySquare size={22} color={colors.lavender} />}
          onPress={() => router.push({ pathname: '/(patient)/records', params: { tab: 'media' } })}
        />
        <QuickTile
          label="Оплата"
          bg={colors.peach}
          icon={<CreditCard size={22} color={colors.peachText} />}
          onPress={() => router.push('/(patient)/wallet')}
        />
      </View>

      {/* Lavender Smart Visit Banner */}
      <Pressable
        onPress={() =>
          latestSmartVisit
            ? router.push({
                pathname: '/(patient)/smart-visit-result',
                params: { id: latestSmartVisit.id },
              })
            : router.push('/(patient)/smart-visit-form')
        }
        style={({ pressed }) => [styles.svBanner, pressed && { opacity: 0.92 }]}
      >
        <View style={styles.svIconBox}>
          <Sparkles size={20} color={colors.lavender} />
        </View>
        <View style={{ flex: 1, gap: 2 }}>
          <Text style={styles.svTitle}>
            {latestSmartVisit ? 'Smart Visit анкета готова' : 'Подготовьтесь к приёму'}
          </Text>
          <Text style={styles.svSub}>
            {latestSmartVisit
              ? 'Откройте структурированное резюме для врача'
              : '2 минуты — и врач заранее увидит ваши жалобы'}
          </Text>
        </View>
      </Pressable>
    </ScreenContainer>
  );
}

function QuickTile({
  label,
  bg,
  icon,
  onPress,
}: {
  label: string;
  bg: string;
  icon: React.ReactNode;
  onPress: () => void;
}) {
  return (
    <Pressable
      onPress={onPress}
      style={({ pressed }) => [styles.quickTile, pressed && { opacity: 0.85 }]}
    >
      <View style={[styles.quickIconWrap, { backgroundColor: bg }]}>{icon}</View>
      <Text style={styles.quickLabel} numberOfLines={1}>
        {label}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  decorBlush: {
    position: 'absolute',
    top: -40,
    right: -30,
    width: 190,
    height: 190,
    borderRadius: 95,
    backgroundColor: '#FBE3EC',
    opacity: 0.7,
  },
  decorLavender: {
    position: 'absolute',
    top: 32,
    right: 68,
    width: 110,
    height: 110,
    borderRadius: 55,
    backgroundColor: '#EDE6F7',
    opacity: 0.65,
  },
  topBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.sm,
  },
  bellBtn: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
    ...shadows.subtle,
  },
  bellDot: {
    position: 'absolute',
    top: 11,
    right: 12,
    width: 7,
    height: 7,
    borderRadius: 4,
    backgroundColor: colors.primary,
  },
  greetingBlock: {
    marginTop: spacing.xxs,
  },
  greeting: {
    ...typography.body,
    color: colors.textSecondary,
  },
  nameRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
  },
  userName: {
    ...typography.displayHero,
    color: colors.textPrimary,
  },
  heroCard: {
    backgroundColor: colors.primary,
    borderRadius: radii.xl,
    padding: spacing.lg,
    gap: spacing.sm,
    overflow: 'hidden',
    ...shadows.floating,
  },
  heroRing: {
    position: 'absolute',
    right: -46,
    bottom: -54,
    width: 180,
    height: 180,
    borderRadius: 90,
    borderWidth: 26,
    borderColor: 'rgba(255, 255, 255, 0.08)',
  },
  heroKicker: {
    ...typography.micro,
    color: 'rgba(255, 255, 255, 0.82)',
    letterSpacing: 0.8,
  },
  heroTitle: {
    ...typography.h1,
    fontSize: 22,
    lineHeight: 28,
    color: colors.textOnPrimary,
  },
  heroCta: {
    alignSelf: 'flex-start',
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
    backgroundColor: colors.surface,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.sm + 2,
    borderRadius: radii.full,
    marginTop: spacing.xxs,
  },
  heroCtaText: {
    ...typography.bodyMedium,
    color: colors.primary,
  },
  nearestCard: {
    gap: spacing.md,
  },
  nearestTop: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  dateBadge: {
    width: 60,
    height: 60,
    borderRadius: radii.md,
    backgroundColor: colors.primaryLight,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 4,
  },
  dateBadgeDay: {
    ...typography.h1,
    color: colors.primary,
    lineHeight: 24,
  },
  dateBadgeMeta: {
    ...typography.micro,
    fontSize: 10,
    color: colors.primary,
  },
  nearestTitle: {
    ...typography.h3,
    color: colors.textPrimary,
  },
  nearestSub: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  nearestMid: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  nearestPrice: {
    ...typography.h3,
    color: colors.textPrimary,
  },
  nearestActions: {
    flexDirection: 'row',
    gap: spacing.sm,
  },
  nearestBtn: {
    flex: 1,
    minHeight: 44,
    borderRadius: radii.md,
  },
  quickRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: spacing.xs,
    marginTop: spacing.xxs,
  },
  quickTile: {
    flex: 1,
    alignItems: 'center',
    gap: spacing.xs,
  },
  quickIconWrap: {
    width: 58,
    height: 58,
    borderRadius: radii.lg,
    alignItems: 'center',
    justifyContent: 'center',
  },
  quickLabel: {
    ...typography.captionMedium,
    fontSize: 12,
    color: colors.textPrimary,
    textAlign: 'center',
  },
  svBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    backgroundColor: colors.lavenderLight,
    borderRadius: radii.xl,
    padding: spacing.md,
  },
  svIconBox: {
    width: 44,
    height: 44,
    borderRadius: radii.md,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
  },
  svTitle: {
    ...typography.h3,
    color: colors.lavenderDark,
  },
  svSub: {
    ...typography.caption,
    color: colors.lavender,
  },
});
