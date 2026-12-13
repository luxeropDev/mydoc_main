import React, { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useMutation } from '@tanstack/react-query';
import { ArrowLeft, Info, LogIn, Sparkles } from 'lucide-react-native';
import { Badge } from '../../src/components/ui/Badge';
import { Button } from '../../src/components/ui/Button';
import { Card } from '../../src/components/ui/Card';
import { ScreenContainer } from '../../src/components/ui/Feedback';
import { Input } from '../../src/components/ui/Input';
import { api } from '../../src/services/api';
import { useSessionStore } from '../../src/store/useSessionStore';
import { colors, radii, spacing, typography } from '../../src/theme/tokens';
import type { UserRole } from '../../src/types/api';

export default function LoginScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ role?: UserRole }>();
  const storeRole = useSessionStore((s) => s.selectedRole);
  const setSession = useSessionStore((s) => s.setSession);

  const [role, setRole] = useState<UserRole>(params.role || storeRole || 'patient');
  const [phone, setPhone] = useState(role === 'patient' ? '+7 777 788 88 88' : '+7 701 555 12 34');
  const [password, setPassword] = useState('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loginMutation = useMutation({
    mutationFn: (quickDemo: boolean) =>
      api.demoLogin({
        role,
        phone: phone.trim() || (role === 'patient' ? '+77777888888' : '+77015551234'),
        password: password.trim() || undefined,
        quick_demo: quickDemo,
      }),
    onSuccess: (session) => {
      setErrorMsg(null);
      setSession(session);
      if (session.role === 'patient') {
        router.replace('/(patient)/(tabs)/home');
      } else {
        router.replace('/(doctor)/(tabs)/schedule');
      }
    },
    onError: (err: Error) => {
      setErrorMsg(err.message);
    },
  });

  const handleRoleSwitch = (next: UserRole) => {
    setRole(next);
    setPhone(next === 'patient' ? '+7 777 788 88 88' : '+7 701 555 12 34');
    setErrorMsg(null);
  };

  return (
    <ScreenContainer edges={['top', 'bottom']}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={styles.backBtn} hitSlop={8}>
          <ArrowLeft size={20} color={colors.textPrimary} />
          <Text style={styles.backText}>Назад</Text>
        </Pressable>
        <Badge label="Demo Mode Auth" tone="warning" />
      </View>

      <View style={styles.heading}>
        <Text style={styles.title}>
          {role === 'patient' ? 'Вход в кабинет пациента' : 'Вход в кабинет врача'}
        </Text>
        <Text style={styles.subtitle}>
          {role === 'patient'
            ? 'По номеру телефона WhatsApp и паролю либо быстрый демо-вход.'
            : 'По номеру телефона WhatsApp и паролю / одноразовому коду.'}
        </Text>
      </View>

      <View style={styles.segment}>
        <Pressable
          onPress={() => handleRoleSwitch('patient')}
          style={[styles.segItem, role === 'patient' && styles.segActive]}
        >
          <Text style={[styles.segText, role === 'patient' && styles.segTextActive]}>Пациент</Text>
        </Pressable>
        <Pressable
          onPress={() => handleRoleSwitch('doctor')}
          style={[styles.segItem, role === 'doctor' && styles.segActive]}
        >
          <Text style={[styles.segText, role === 'doctor' && styles.segTextActive]}>Врач</Text>
        </Pressable>
      </View>

      <Card style={styles.formCard}>
        <Input
          label="Телефон WhatsApp"
          value={phone}
          onChangeText={setPhone}
          placeholder="+7 777 000 00 00"
          keyboardType="phone-pad"
        />
        <Input
          label={role === 'patient' ? 'Пароль (опционально для Demo)' : 'Пароль или OTP-код (опционально для Demo)'}
          value={password}
          onChangeText={setPassword}
          placeholder="••••••••"
          secureTextEntry
        />

        {errorMsg ? (
          <View style={styles.errorBanner}>
            <Text style={styles.errorText}>{errorMsg}</Text>
          </View>
        ) : null}

        <Button
          title="Быстрый вход (Demo без регистрации)"
          onPress={() => loginMutation.mutate(true)}
          loading={loginMutation.isPending}
          leftIcon={<Sparkles size={18} color={colors.textOnPrimary} />}
        />

        <Button
          title="Войти по паролю"
          variant="outline"
          onPress={() => loginMutation.mutate(false)}
          disabled={loginMutation.isPending}
          leftIcon={<LogIn size={18} color={colors.primary} />}
        />
      </Card>

      <Card muted style={styles.noticeCard}>
        <View style={styles.noticeRow}>
          <Info size={18} color={colors.primaryDark} />
          <Text style={styles.noticeTitle}>Почему Demo Mode?</Text>
        </View>
        <Text style={styles.noticeText}>
          Официальный API авторизации MyDoc ещё находится в разработке. После входа все филиалы, услуги, врачи, свободные слоты и создание записей работают с реальным MyDoc REST API v1.1.
        </Text>
      </Card>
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
  heading: {
    gap: spacing.xs,
    marginTop: spacing.xs,
  },
  title: {
    ...typography.h1,
    color: colors.textPrimary,
  },
  subtitle: {
    ...typography.body,
    color: colors.textSecondary,
  },
  segment: {
    flexDirection: 'row',
    backgroundColor: colors.surfaceMuted,
    borderRadius: radii.md,
    padding: 4,
  },
  segItem: {
    flex: 1,
    paddingVertical: 10,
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
  formCard: {
    gap: spacing.md,
    padding: spacing.lg,
  },
  errorBanner: {
    backgroundColor: colors.dangerBg,
    padding: spacing.sm,
    borderRadius: radii.sm,
  },
  errorText: {
    ...typography.caption,
    color: colors.danger,
  },
  noticeCard: {
    gap: spacing.xs,
  },
  noticeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
  },
  noticeTitle: {
    ...typography.captionMedium,
    color: colors.primaryDark,
  },
  noticeText: {
    ...typography.caption,
    color: colors.textSecondary,
    lineHeight: 19,
  },
});
