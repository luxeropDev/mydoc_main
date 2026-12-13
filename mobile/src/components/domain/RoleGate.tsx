import React, { useEffect } from 'react';
import { ActivityIndicator, View } from 'react-native';
import { Redirect } from 'expo-router';
import { api } from '../../services/api';
import { useSessionStore } from '../../store/useSessionStore';
import { colors } from '../../theme/tokens';
import type { UserRole } from '../../types/api';

/**
 * Guards a route group. Deep links (or a process restart) can open a nested screen directly,
 * bypassing the splash screen: the stored session is hydrated and re-validated here first, and a
 * missing session or a different role is redirected to role selection. UI gating is UX only —
 * every endpoint is still authorized on the BFF.
 */
export function RoleGate({ role, children }: { role: UserRole; children: React.ReactNode }) {
  const isHydrated = useSessionStore((s) => s.isHydrated);
  const session = useSessionStore((s) => s.session);
  const hydrateSession = useSessionStore((s) => s.hydrateSession);

  useEffect(() => {
    if (!isHydrated) {
      void hydrateSession((token) => api.validateSessionToken(token));
    }
  }, [isHydrated, hydrateSession]);

  if (!isHydrated) {
    return (
      <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: colors.background }}>
        <ActivityIndicator color={colors.primary} />
      </View>
    );
  }
  if (session?.role !== role) {
    return <Redirect href="/(auth)/role-select" />;
  }
  return <>{children}</>;
}
