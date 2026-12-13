import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { Check, RefreshCw, Sparkles } from 'lucide-react-native';
import { Button } from '../../src/components/ui/Button';
import { Card } from '../../src/components/ui/Card';
import { ScreenContainer } from '../../src/components/ui/Feedback';
import { useBookingStore } from '../../src/store/useBookingStore';
import { useBranchStore } from '../../src/store/useBranchStore';
import { colors, radii, shadows, spacing, typography } from '../../src/theme/tokens';
import { formatDateRu, formatKzt } from '../../src/utils/formatters';

export default function BookingSuccessScreen() {
  const router = useRouter();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const { lastCreatedAppointment, selectedDoctor, selectedService, reset } = useBookingStore();

  const handleGoSmartVisit = () => {
    router.replace({
      pathname: '/(patient)/smart-visit-form',
      params: {
        appointmentId: lastCreatedAppointment ? String(lastCreatedAppointment.id) : '',
        doctorId: lastCreatedAppointment ? String(lastCreatedAppointment.master_id) : '',
        doctorName: selectedDoctor?.fullname ?? '',
        visitDate: lastCreatedAppointment?.day ?? '',
      },
    });
  };

  const handleGoHome = () => {
    reset();
    router.replace('/(patient)/(tabs)/home');
  };

  return (
    <ScreenContainer edges={['top', 'bottom']}>
      <View pointerEvents="none" style={styles.decorBlush} />
      <View pointerEvents="none" style={styles.decorMint} />

      <View style={styles.hero}>
        <View style={styles.checkOuter}>
          <View style={styles.checkInner}>
            <Check size={32} color={colors.textOnPrimary} strokeWidth={2.8} />
          </View>
        </View>
        <Text style={styles.title}>Вы записаны!</Text>
        <Text style={styles.subtitle}>
          Запись подтверждена сервером МИС MyDoc и отображается в расписании клиники.
        </Text>
      </View>

      {lastCreatedAppointment ? (
        <Card style={styles.receiptCard}>
          <View style={styles.receiptTop}>
            <Text style={styles.clinicLabel}>
              {(selectedBranch?.short_name || selectedBranch?.name || 'MYDOC').toUpperCase()}
            </Text>
            <View style={styles.syncBadge}>
              <RefreshCw size={12} color={colors.mint} />
              <Text style={styles.syncBadgeText}>В МИС MyDoc · №{lastCreatedAppointment.id}</Text>
            </View>
          </View>

          <Text style={styles.serviceTitle}>
            {selectedService?.name || 'Консультативный приём'}
          </Text>

          <View style={styles.grid}>
            <InfoTile label="Дата" value={formatDateRu(lastCreatedAppointment.day)} />
            <InfoTile
              label="Время"
              value={`${lastCreatedAppointment.time_from} – ${lastCreatedAppointment.time_to}`}
            />
            <InfoTile
              label="Врач"
              value={selectedDoctor?.fullname || `Врач #${lastCreatedAppointment.master_id}`}
            />
            <InfoTile
              label="Стоимость"
              value={formatKzt(lastCreatedAppointment.total_cost)}
              highlight
            />
          </View>
        </Card>
      ) : null}

      {/* Lavender Smart Visit CTA Card (PDF Page 3) */}
      <Pressable
        onPress={handleGoSmartVisit}
        style={({ pressed }) => [styles.svPromo, pressed && { opacity: 0.92 }]}
      >
        <View style={styles.svIconBox}>
          <Sparkles size={20} color={colors.lavender} />
        </View>
        <View style={{ flex: 1, gap: 2 }}>
          <Text style={styles.svTitle}>Подготовьтесь к приёму</Text>
          <Text style={styles.svDesc}>
            2 минуты — и врач заранее увидит ваши жалобы и вопросы
          </Text>
        </View>
      </Pressable>

      <View style={styles.actions}>
        <Button
          title="Заполнить Smart Visit"
          onPress={handleGoSmartVisit}
          leftIcon={<Sparkles size={18} color={colors.textOnPrimary} />}
        />
        <Button title="На главную" variant="outline" onPress={handleGoHome} />
      </View>
    </ScreenContainer>
  );
}

function InfoTile({
  label,
  value,
  highlight = false,
}: {
  label: string;
  value: string;
  highlight?: boolean;
}) {
  return (
    <View style={styles.infoTile}>
      <Text style={styles.tileLabel}>{label}</Text>
      <Text style={[styles.tileValue, highlight && styles.tileValueHighlight]} numberOfLines={2}>
        {value}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  decorBlush: {
    position: 'absolute',
    top: -60,
    left: -50,
    width: 220,
    height: 220,
    borderRadius: 110,
    backgroundColor: '#FBE3EC',
    opacity: 0.7,
  },
  decorMint: {
    position: 'absolute',
    top: 20,
    right: -40,
    width: 150,
    height: 150,
    borderRadius: 75,
    backgroundColor: colors.mintLight,
    opacity: 0.75,
  },
  hero: {
    alignItems: 'center',
    gap: spacing.xs,
    marginTop: spacing.lg,
  },
  checkOuter: {
    width: 86,
    height: 86,
    borderRadius: 43,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: spacing.xs,
    ...shadows.card,
  },
  checkInner: {
    width: 66,
    height: 66,
    borderRadius: 33,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  title: {
    ...typography.displayHero,
    color: colors.textPrimary,
    textAlign: 'center',
  },
  subtitle: {
    ...typography.body,
    color: colors.textSecondary,
    textAlign: 'center',
    maxWidth: 300,
  },
  receiptCard: {
    gap: spacing.md,
  },
  receiptTop: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.xs,
  },
  clinicLabel: {
    ...typography.micro,
    color: colors.textSecondary,
    letterSpacing: 0.6,
  },
  syncBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    backgroundColor: colors.mintLight,
    paddingHorizontal: spacing.sm,
    paddingVertical: 5,
    borderRadius: radii.full,
  },
  syncBadgeText: {
    ...typography.micro,
    color: colors.mint,
  },
  serviceTitle: {
    ...typography.h2,
    color: colors.textPrimary,
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing.xs + 2,
  },
  infoTile: {
    width: '48%',
    backgroundColor: colors.primarySoft,
    borderRadius: radii.md,
    padding: spacing.sm + 2,
    gap: 4,
  },
  tileLabel: {
    ...typography.micro,
    color: colors.textSecondary,
  },
  tileValue: {
    ...typography.bodyMedium,
    color: colors.textPrimary,
  },
  tileValueHighlight: {
    color: colors.primary,
  },
  svPromo: {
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
  svDesc: {
    ...typography.caption,
    color: colors.lavender,
  },
  actions: {
    gap: spacing.sm,
    marginTop: spacing.xs,
  },
});
