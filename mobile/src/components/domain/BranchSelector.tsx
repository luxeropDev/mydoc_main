import React, { useState } from 'react';
import {
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { Check, ChevronDown, Heart, X } from 'lucide-react-native';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../../services/api';
import { useBranchStore } from '../../store/useBranchStore';
import { colors, radii, shadows, spacing, typography } from '../../theme/tokens';
import type { Branch } from '../../types/api';
import { ErrorState, LoadingSkeleton } from '../ui/Feedback';

export function BranchSelector({
  compact = false,
  variant = 'patient',
}: {
  compact?: boolean;
  variant?: 'patient' | 'doctor';
}) {
  const [open, setOpen] = useState(false);
  const queryClient = useQueryClient();
  const { selectedBranch, setSelectedBranch } = useBranchStore();

  const branchesQuery = useQuery({
    queryKey: ['branches'],
    queryFn: api.getBranches,
    staleTime: 5 * 60 * 1000,
  });

  React.useEffect(() => {
    if (!selectedBranch && branchesQuery.data && branchesQuery.data.length > 0) {
      setSelectedBranch(branchesQuery.data[0]);
    }
  }, [branchesQuery.data, selectedBranch, setSelectedBranch]);

  const handleSelect = (branch: Branch) => {
    if (!selectedBranch || selectedBranch.id !== branch.id) {
      setSelectedBranch(branch);
      // Invalidate branch-dependent queries to avoid stale cross-branch data
      queryClient.invalidateQueries({
        predicate: (q) => q.queryKey[0] !== 'branches',
      });
    }
    setOpen(false);
  };

  const label = selectedBranch
    ? `${selectedBranch.short_name || selectedBranch.name}`
    : branchesQuery.isLoading
    ? 'Загрузка...'
    : 'Выбрать клинику';

  const isDoctor = variant === 'doctor';

  return (
    <>
      <Pressable
        onPress={() => setOpen(true)}
        style={({ pressed }) => [
          styles.trigger,
          isDoctor && styles.triggerDoctor,
          compact && styles.triggerCompact,
          pressed && styles.pressed,
        ]}
      >
        {!isDoctor ? (
          <View style={styles.heartBadge}>
            <Heart size={13} color={colors.textOnPrimary} fill={colors.textOnPrimary} />
          </View>
        ) : null}
        <Text
          style={[styles.triggerText, isDoctor && styles.triggerTextDoctor]}
          numberOfLines={1}
        >
          {isDoctor ? `Режим врача · ${label}` : `MyDoc · ${label}`}
        </Text>
        <ChevronDown
          size={16}
          color={isDoctor ? 'rgba(255,255,255,0.85)' : colors.textSecondary}
        />
      </Pressable>

      <Modal visible={open} transparent animationType="slide" onRequestClose={() => setOpen(false)}>
        <Pressable style={styles.backdrop} onPress={() => setOpen(false)}>
          <Pressable style={styles.sheet} onPress={() => undefined}>
            <View style={styles.sheetHeader}>
              <View>
                <Text style={styles.sheetTitle}>Медицинский центр</Text>
                <Text style={styles.sheetSub}>Данные филиалов изолированы в MyDoc API</Text>
              </View>
              <Pressable onPress={() => setOpen(false)} hitSlop={10} style={styles.closeBtn}>
                <X size={20} color={colors.textSecondary} />
              </Pressable>
            </View>

            <ScrollView style={styles.sheetBody} contentContainerStyle={{ gap: spacing.sm }}>
              {branchesQuery.isLoading ? (
                <LoadingSkeleton count={2} height={68} />
              ) : branchesQuery.isError ? (
                <ErrorState
                  message={(branchesQuery.error as Error).message}
                  onRetry={() => branchesQuery.refetch()}
                />
              ) : (branchesQuery.data ?? []).length === 0 ? (
                <Text style={styles.emptyText}>Филиалы не найдены в MyDoc API.</Text>
              ) : (
                (branchesQuery.data ?? []).map((b) => {
                  const active = selectedBranch?.id === b.id;
                  return (
                    <Pressable
                      key={b.id}
                      onPress={() => handleSelect(b)}
                      style={[
                        styles.branchItem,
                        active && (isDoctor ? styles.branchItemDoctorActive : styles.branchItemActive),
                      ]}
                    >
                      <View style={{ flex: 1 }}>
                        <Text style={styles.branchName}>{b.name}</Text>
                        <Text style={styles.branchMeta}>
                          ID: {b.id}
                          {b.short_name ? ` · ${b.short_name}` : ''}
                          {b.director ? ` · ${b.director}` : ''}
                        </Text>
                      </View>
                      {active ? (
                        <View
                          style={[
                            styles.checkCircle,
                            { backgroundColor: isDoctor ? colors.mint : colors.primary },
                          ]}
                        >
                          <Check size={14} color={colors.textOnPrimary} />
                        </View>
                      ) : null}
                    </Pressable>
                  );
                })
              )}
            </ScrollView>
          </Pressable>
        </Pressable>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  trigger: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
    backgroundColor: colors.surface,
    borderRadius: radii.full,
    paddingLeft: 6,
    paddingRight: spacing.sm + 2,
    paddingVertical: 6,
    alignSelf: 'flex-start',
    maxWidth: '100%',
    ...shadows.subtle,
  },
  triggerDoctor: {
    backgroundColor: 'rgba(255, 255, 255, 0.16)',
    paddingLeft: spacing.sm + 2,
    shadowOpacity: 0,
    elevation: 0,
  },
  triggerCompact: {
    paddingVertical: 5,
  },
  heartBadge: {
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressed: {
    opacity: 0.85,
  },
  triggerText: {
    ...typography.captionMedium,
    color: colors.textPrimary,
    flexShrink: 1,
  },
  triggerTextDoctor: {
    color: colors.textOnPrimary,
  },
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(43, 27, 36, 0.45)',
    justifyContent: 'flex-end',
  },
  sheet: {
    backgroundColor: colors.surface,
    borderTopLeftRadius: radii.xl + 4,
    borderTopRightRadius: radii.xl + 4,
    padding: spacing.lg,
    maxHeight: '75%',
  },
  sheetHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: spacing.md,
  },
  sheetTitle: {
    ...typography.h2,
    color: colors.textPrimary,
  },
  sheetSub: {
    ...typography.caption,
    color: colors.textSecondary,
    marginTop: 2,
  },
  closeBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: colors.surfaceMuted,
    alignItems: 'center',
    justifyContent: 'center',
  },
  sheetBody: {
    maxHeight: 380,
  },
  branchItem: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: spacing.md,
    borderRadius: radii.lg,
    borderWidth: 1.5,
    borderColor: colors.border,
    backgroundColor: colors.background,
    gap: spacing.sm,
  },
  branchItemActive: {
    borderColor: colors.primary,
    backgroundColor: colors.primarySoft,
  },
  branchItemDoctorActive: {
    borderColor: colors.mint,
    backgroundColor: colors.mintLight,
  },
  branchName: {
    ...typography.bodyMedium,
    color: colors.textPrimary,
  },
  branchMeta: {
    ...typography.caption,
    color: colors.textSecondary,
    marginTop: 2,
  },
  checkCircle: {
    width: 26,
    height: 26,
    borderRadius: 13,
    alignItems: 'center',
    justifyContent: 'center',
  },
  emptyText: {
    ...typography.body,
    color: colors.textSecondary,
    textAlign: 'center',
    paddingVertical: spacing.lg,
  },
});
