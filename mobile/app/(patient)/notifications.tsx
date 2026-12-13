import React, { useEffect } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Bell, CalendarCheck, CalendarX, FileCheck2, ChevronLeft } from 'lucide-react-native';
import { LocalDisclaimerBanner } from '../../src/components/ui/Badge';
import { Card } from '../../src/components/ui/Card';
import { EmptyState, ErrorState, LoadingSkeleton, ScreenContainer } from '../../src/components/ui/Feedback';
import { api } from '../../src/services/api';
import { colors, shadows, spacing, typography } from '../../src/theme/tokens';
import type { AppNotification } from '../../src/types/api';

function iconFor(kind: AppNotification['kind']) {
  switch (kind) {
    case 'booking_created':
    case 'booking_rescheduled':
      return <CalendarCheck size={20} color={colors.mint} />;
    case 'booking_cancelled':
      return <CalendarX size={20} color={colors.danger} />;
    case 'protocol_ready':
    case 'document_new':
      return <FileCheck2 size={20} color={colors.lavender} />;
    default:
      return <Bell size={20} color={colors.primary} />;
  }
}

export default function NotificationsScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const query = useQuery({ queryKey: ['notifications'], queryFn: api.getNotifications });
  const markRead = useMutation({
    mutationFn: () => api.markNotificationsRead(),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  });

  const unread = query.data?.unread ?? 0;
  useEffect(() => {
    if (unread > 0 && !markRead.isPending) {
      const t = setTimeout(() => markRead.mutate(), 1500);
      return () => clearTimeout(t);
    }
    return undefined;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [unread]);

  const items = query.data?.data ?? [];

  return (
    <ScreenContainer>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={styles.backCircle} accessibilityLabel="Назад">
          <ChevronLeft size={22} color={colors.textPrimary} />
        </Pressable>
        <Text style={styles.title}>Уведомления</Text>
      </View>

      <LocalDisclaimerBanner
        text={
          query.data?.whatsapp_notice ??
          'Уведомления в приложении. WhatsApp (Green API) из приложения не отправляется.'
        }
      />

      {query.isLoading ? (
        <LoadingSkeleton count={3} height={70} />
      ) : query.isError ? (
        <ErrorState message={(query.error as Error).message} onRetry={() => query.refetch()} />
      ) : items.length === 0 ? (
        <EmptyState
          title="Уведомлений пока нет"
          description="Здесь появятся подтверждения записи, отмены и готовые протоколы."
        />
      ) : (
        <View style={{ gap: spacing.sm }}>
          {items.map((n) => (
            <Card key={n.id} style={[styles.row, !n.is_read && styles.unread]}>
              {iconFor(n.kind)}
              <View style={{ flex: 1, gap: 2 }}>
                <Text style={styles.itemTitle}>{n.title}</Text>
                <Text style={styles.body}>{n.body}</Text>
                <Text style={styles.meta}>
                  {n.created_at} · в приложении{n.channel_whatsapp === 'sent' ? ' · WhatsApp' : ''}
                </Text>
              </View>
            </Card>
          ))}
        </View>
      )}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  topBar: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  backCircle: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
    ...shadows.subtle,
  },
  title: { ...typography.h2, color: colors.textPrimary, flex: 1 },
  row: { flexDirection: 'row', alignItems: 'flex-start', gap: spacing.md },
  unread: { borderWidth: 1, borderColor: colors.primaryLight },
  itemTitle: { ...typography.bodyMedium, color: colors.textPrimary },
  body: { ...typography.caption, color: colors.textPrimary },
  meta: { ...typography.micro, color: colors.textMuted },
});
