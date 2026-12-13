import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { LogOut, RefreshCw } from 'lucide-react-native';
import { BranchSelector } from '../../../src/components/domain/BranchSelector';
import { Badge } from '../../../src/components/ui/Badge';
import { Button } from '../../../src/components/ui/Button';
import { Card } from '../../../src/components/ui/Card';
import { Avatar, ScreenContainer, SectionHeader } from '../../../src/components/ui/Feedback';
import { useSessionStore } from '../../../src/store/useSessionStore';
import { colors, spacing, typography } from '../../../src/theme/tokens';

export default function DoctorProfileScreen() {
  const router = useRouter();
  const { session, selectedDoctorName, logout } = useSessionStore();

  const handleLogout = () => {
    logout();
    router.replace('/(auth)/role-select');
  };

  return (
    <ScreenContainer>
      <Text style={styles.title}>Профиль врача</Text>

      <Card style={styles.profileCard}>
        <Avatar name={selectedDoctorName || session?.display_name || 'Врач'} size={56} />
        <View style={{ flex: 1, gap: 4 }}>
          <Text style={styles.name}>{selectedDoctorName || session?.display_name || 'Врач'}</Text>
          <Text style={styles.meta}>{session?.phone_masked || 'Телефон не указан'}</Text>
          <Badge label="Demo Mode · Врач" tone="info" />
        </View>
      </Card>

      <SectionHeader title="Активный филиал" />
      <BranchSelector />

      <Card muted style={{ gap: 6 }}>
        <Text style={styles.noticeTitle}>Ограничения доступа и протоколов</Text>
        <Text style={styles.meta}>
          Врач видит записи и пациентов только в рамках выбранного разрешённого филиала. Протоколы сохраняются локально и явно помечаются как не отправленные в MyDoc.
        </Text>
      </Card>

      <View style={styles.actions}>
        <Button
          title="Переключиться в режим пациента"
          variant="secondary"
          onPress={handleLogout}
          leftIcon={<RefreshCw size={18} color={colors.primaryDark} />}
        />
        <Button
          title="Выйти из аккаунта"
          variant="outline"
          onPress={handleLogout}
          leftIcon={<LogOut size={18} color={colors.danger} />}
        />
      </View>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  title: {
    ...typography.h1,
    color: colors.textPrimary,
  },
  profileCard: {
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
    lineHeight: 19,
  },
  noticeTitle: {
    ...typography.captionMedium,
    color: colors.primaryDark,
  },
  actions: {
    gap: spacing.sm,
    marginTop: spacing.xs,
  },
});
