import React, { useEffect } from 'react';
import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { HeartPulse } from 'lucide-react-native';
import { useSessionStore } from '../src/store/useSessionStore';
import { colors, radii, spacing, typography } from '../src/theme/tokens';

export default function SplashScreen() {
  const router = useRouter();
  const session = useSessionStore((s) => s.session);

  useEffect(() => {
    const timer = setTimeout(() => {
      if (session?.role === 'patient') {
        router.replace('/(patient)/(tabs)/home');
      } else if (session?.role === 'doctor') {
        router.replace('/(doctor)/(tabs)/schedule');
      } else {
        router.replace('/(auth)/role-select');
      }
    }, 450);
    return () => clearTimeout(timer);
  }, [router, session]);

  return (
    <View style={styles.container}>
      <View style={styles.logoMark}>
        <HeartPulse size={38} color={colors.textOnPrimary} />
      </View>
      <Text style={styles.brand}>MyDoc</Text>
      <Text style={styles.tagline}>Connected Care</Text>
      <ActivityIndicator size="small" color={colors.primaryLight} style={{ marginTop: spacing.xl }} />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing.xl,
  },
  logoMark: {
    width: 76,
    height: 76,
    borderRadius: radii.xl,
    backgroundColor: colors.primaryDark,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: spacing.md,
  },
  brand: {
    ...typography.hero,
    fontSize: 32,
    color: colors.textOnPrimary,
  },
  tagline: {
    ...typography.body,
    color: colors.primaryLight,
    marginTop: 4,
  },
});
