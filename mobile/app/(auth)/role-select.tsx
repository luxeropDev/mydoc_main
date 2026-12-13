import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { ArrowRight, HeartPulse, ShieldCheck, Stethoscope, User } from 'lucide-react-native';
import { Badge } from '../../src/components/ui/Badge';
import { Card } from '../../src/components/ui/Card';
import { ScreenContainer } from '../../src/components/ui/Feedback';
import { useSessionStore } from '../../src/store/useSessionStore';
import { colors, radii, spacing, typography } from '../../src/theme/tokens';
import type { UserRole } from '../../src/types/api';

export default function RoleSelectScreen() {
  const router = useRouter();
  const setRole = useSessionStore((s) => s.setRole);

  const handleChoose = (role: UserRole) => {
    setRole(role);
    router.push({ pathname: '/(auth)/login', params: { role } });
  };

  return (
    <ScreenContainer edges={['top', 'bottom']}>
      <View style={styles.header}>
        <View style={styles.brandRow}>
          <View style={styles.logoBadge}>
            <HeartPulse size={22} color={colors.textOnPrimary} />
          </View>
          <View>
            <Text style={styles.brandTitle}>MyDoc</Text>
            <Text style={styles.brandSub}>Connected Care</Text>
          </View>
        </View>
        <Badge label="MedTech 2026" tone="primary" />
      </View>

      <View style={styles.hero}>
        <Text style={styles.title}>Единая экосистема клиники в вашем телефоне</Text>
        <Text style={styles.subtitle}>
          Выберите режим работы. Пациент и врач используют одно приложение с подключением к реальным филиалам MyDoc.
        </Text>
      </View>

      <View style={styles.cards}>
        <Card onPress={() => handleChoose('patient')} style={styles.roleCard}>
          <View style={styles.roleTop}>
            <View style={styles.roleIcon}>
              <User size={24} color={colors.primary} />
            </View>
            <ArrowRight size={20} color={colors.primary} />
          </View>
          <Text style={styles.roleTitle}>Я — пациент</Text>
          <Text style={styles.roleDesc}>
            Выбор филиала, онлайн-запись к врачу по реальным слотам, подготовка к визиту Smart Visit, история записей и осмотров.
          </Text>
        </Card>

        <Card onPress={() => handleChoose('doctor')} style={styles.roleCard}>
          <View style={styles.roleTop}>
            <View style={[styles.roleIcon, { backgroundColor: colors.mintLight }]}>
              <Stethoscope size={24} color={colors.mint} />
            </View>
            <ArrowRight size={20} color={colors.mint} />
          </View>
          <Text style={styles.roleTitle}>Я — врач</Text>
          <Text style={styles.roleDesc}>
            Расписание приёмов, карточки пациентов, структурированный Smart Visit Brief до начала приёма и локальный редактор протоколов.
          </Text>
        </Card>
      </View>

      <View style={styles.footerNote}>
        <ShieldCheck size={16} color={colors.textSecondary} />
        <Text style={styles.footerText}>
          Вход без обязательной первичной регистрации. Токен MyDoc защищён на серверном шлюзе.
        </Text>
      </View>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginTop: spacing.xs,
  },
  brandRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
  },
  logoBadge: {
    width: 44,
    height: 44,
    borderRadius: radii.md,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  brandTitle: {
    ...typography.h2,
    color: colors.textPrimary,
  },
  brandSub: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  hero: {
    marginTop: spacing.md,
    gap: spacing.xs,
  },
  title: {
    ...typography.hero,
    color: colors.textPrimary,
  },
  subtitle: {
    ...typography.body,
    color: colors.textSecondary,
  },
  cards: {
    gap: spacing.md,
    marginTop: spacing.sm,
  },
  roleCard: {
    padding: spacing.lg,
    gap: spacing.xs,
  },
  roleTop: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: spacing.xs,
  },
  roleIcon: {
    width: 48,
    height: 48,
    borderRadius: radii.md,
    backgroundColor: colors.primaryLight,
    alignItems: 'center',
    justifyContent: 'center',
  },
  roleTitle: {
    ...typography.h2,
    color: colors.textPrimary,
  },
  roleDesc: {
    ...typography.caption,
    color: colors.textSecondary,
    lineHeight: 20,
  },
  footerNote: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
    paddingHorizontal: spacing.xs,
    marginTop: spacing.sm,
  },
  footerText: {
    ...typography.caption,
    color: colors.textSecondary,
    flex: 1,
  },
});
